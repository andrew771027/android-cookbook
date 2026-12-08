import math

from dataclasses import dataclass
from enum import enum

from android_cookbook.startip_baseline import (
    BenchmarkSnapshot,
    compare_compatibility,
)


class RegressionStatus(str, Enum):
    IMPROVED = "improved"
    PASS = "pass"
    REGRESSION = "regression"
    INCONCLUSIVE = "inconclusive"


class ThresholdMode(str, Enum):
    AND = "and"
    OR = "or"

@dataclass(frozen=True)
class Threshold:
    absolute_ms: float
    relative_percent: float
    mode: ThresholdMode = ThresholdMode.AND

    def __post_init__(self):
        for value in (
            self.absolute_ms,
            self.relative_percent,
        ):

            if not math.isfinite(value) or value < 0:
                raise ValueError(
                    "Threshold must be finite and non-negative"
                )
            
        if not isinstance(self.mode, ThresholdMode):
            raise ValueError(
                "Invalid threshold mode"
            )

@dataclass(frozen=True)
class MetricPolicy:
    metric: str
    statistic: str
    threshold: Threshold

    def __post_init__(self):
        if self.metric not in {
            "total_time",
            "wait_time",
            "host_elapsed",
        }:
            raise ValueError(
                "Unsupporeted timing metric"
            )
        
        if self.statistic not in {
            "mean", "median", "pr90", "pr95"
        }:
            raise ValueError(
                "Unsupported statistic"
            )


@dataclass(frozen=True)
class RegressionPolicy:
    metric: tuple[MetricPolicy, ...]
    min_samples: int = 30
    min_success_rate: float = 1.0

    def __post_init__(self):
        if not self.metric:
            raise ValueError(
                "At least one metric is required"
            )
        
        if (type(self.min_samples) is not int or self.min_samples <= 0):
            raise ValueError(
                "min_samples must be positive"
            )
        
        if not 0 <= self.min_success_rate <= 1:
            raise ValueError(
                "Invalid minimum success rate"
            )
        
        keys = [
            (rule.metric, rule.statistic) for rule in self.metric
        ]

        if len(keys) != len(set(keys)):
            raise ValueError(
                "Duplicate metric policies"
            )
    

@dataclass(frozen=True)
class MetricComparsion:
    metric: str
    statistic: str

    baseline_value: float | None
    candidate_value: float | None

    baseline_count: int | None
    candidate_count: int | None

    delta_ms: float | None
    delta_percent: float | None

    threshold: Threshold
    status: RegressionStatus

    reason: str | None = None


@dataclass(frozen=True)
class RegressionReport:
    launch_type: str
    status: RegressionStatus

    baseline_directory: str
    candidate_directory: str

    policy: RegressionPolicy

    comparisons: tuple[MetricComparsion, ...]
    issues: tuple[str, ...]

def calculate_delta(
    baseline: float, 
    candidate: float,
) -> tuple[float, float]:

    if not math.isfinite(baseline) or baseline <= 0:
        raise ValueError(
            "Baseline must be finite and positive"
        )
    
    if not math.isfinite(candidate) or candidate < 0:
        raise ValueError(
            "Candidate must be finite and non-negative"
        )
    
    delta_ms = candidate - baseline
    delta_percent = delta_ms / baseline * 100

    return delta_ms, delta_percent

def exceeds(
    value: float,
    limit: float,
) -> bool:
    # Avoid floating-point boundary errors.
    return (
        value > limit
        and not math.isclose(
            value,
            limit,
            rel_tol=1e-12,
            abs_tol=1e-12,
        )
    )


def classify_delta(
    delta_ms: float,
    delta_percent: float,
    threshold: Threshold,
) -> RegressionStatus:

    absolute_exceeded = exceeds(
        abs(delta_ms),
        threshold.absolute_ms,
    )

    relative_exceede = exceeds(
        abs(delta_percent),
        threshold.relative_percent,
    )

    if threshold.mode == ThresholdMode.AND:
        significant_change = absolute_exceeded and relative_exceede

    else:
        significant_change = absolute_exceeded or relative_exceede

    if not significant_change:
        return RegressionStatus.PASS

    if delta_ms > 0:
        return RegressionStatus.REGRESSION

    if delta_ms < 0:
        return RegressionStatus.IMPROVED

    return RegressionStatus.PASS

def compare_metric(
    baseline: BenchmarkSnapshot,
    candidate: BenchmarkSnapshot,
    rule: MetricPolicy,
    *,
    min_samples: int,
) -> MetricComparsion:

    old = baseline.summary.get(rule.metric, {})
    new = candidate.summary.get(rule.metric, {})

    if not isinstance(old, dict):
        old = {}

    if not isinstance(new, dict):
        new = {}

    old_value = old.get(rule.statistic)
    new_value = new.get(rule.statistic)

    old_count = old.get("count")
    new_count = new.get("count")

    def result(
        status: RegressionStatus,
        *,
        delta_ms: float | None = None,
        delta_percent: float | None = None,
        reason: str | None = None,
    ) -> MetricComparsion:

        return MetricComparsion(
            metric=rule.metric,
            statistic=rule.statistic,
            baseline_value=old_value,
            candidate_value=new_value,
            baseline_count=old_count,
            candidate_count=new_count,
            delta_ms=delta_ms,
            delta_percent=delta_percent,
            threshold=rule.threshold,
            status=status,
            reason=reason,
        )

    for snapshot, count in (
        (baseline, old_count),
        (candidate, new_count),
    ):
        if (type(count) is not int
            or count < min_samples
            or count > snapshot.summary["successful_runs"]
        ):
            return result(
                RegressionStatus.INCONCLUSIVE,
                reason="Insufficient or invalid sample count",
            )

    if old_value is None or new_value is None:
        return result(
            RegressionStatus.INCONCLUSIVE,
            reason="Timing metric unavailable",
        )

    if any(
        type(value) not in (int, float)
        for value in (old_value, new_value)
    ):
        return result(
            RegressionStatus.INCONCLUSIVE,
            reason="Invalid timing value type",
        )

    try:
    
        delta_ms, delta_percent = calculate_delta(old_value, new_value,)

    except ValueError as exc:
        return result(
            RegressionStatus.INCONCLUSIVE,
            reason=str(exc),
        )

    status = classify_delta(
        delta_ms,
        delta_percent,
        rule.threshold,
    )

    return result(
        status,
        delta_ms=delta_ms,
        delta_percent=delta_percent,
    )


def aggregate_status(
    comparsions: tuple[MetricComparsion, ...],
) -> RegressionStatus:

    statuses = {
        item.status
        for item in comparsions
    }

    if RegressionStatus.REGRESSION in statuses:
        return RegressionStatus.REGRESSION

    if not statuses or RegressionStatus.INCONCLUSIVE in statuses:
        return RegressionStatus.INCONCLUSIVE

    if RegressionStatus.IMPROVED in statuses:
        return RegressionStatus.IMPROVED

    return RegressionStatus.PASS

def analyze_regression(
    baseline: BenchmarkSnapshot,
    candidate: BenchmarkSnapshot,
    policy: RegressionPolicy,
) -> RegressionReport:

    issues = compare_compatibility(baseline, candidate,)

    for name, snapshot in (
        ("baseline", baseline),
        ("candidate", candidate),
    ):
        success_rate = snapshot.summary[
            "success_rate"
        ]

        if success_rate < policy.min_success_rate:
            issues.append(
                f"{name}: success rate "
                f"{success_rate:.2%} below "
                f"{policy.min_success_rate:.2%}"
            )

    if issues:
        comparsions = ()
        status = RegressionStatus.INCONCLUSIVE

    else:
        comparsions = tuple(
            compare_metric(
                baseline,
                candidate,
                rule,
                min_samples=policy.min_samples,
            ) 
            for rule in policy.metric
        )

        status = aggregate_status(comparsions)

    return RegressionReport(
        launch_type=baseline.launch_type,
        status=status,
        baseline_directory=str(
            baseline.directory
        ),
        candidate_directory=str(
            candidate.directory
        ),
        policy=policy,
        comparisons=comparsions,
        issues=tuple(issues),
    )
    