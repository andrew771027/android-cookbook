import argparse
import json
import sys

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from android_cookbook.startup_baseline import (
    BaselineError,
    load_snapshot,
    read_json,
)

from android_cookbook.startup_regression import (
    MetricPolicy,
    RegressionPolicy,
    RegressionStatus,
    Threshold,
    ThresholdMode,
    analyze_regression,
)

EXIT_CODES = {
    RegressionStatus.PASS: 0,
    RegressionStatus.IMPROVED: 0,
    RegressionStatus.REGRESSION: 1,
    RegressionStatus.INCONCLUSIVE: 2,
}

def load_policy(
    path: Path,
    launch_type: str,
) -> RegressionPolicy:

    data = read_json(path)

    try:

        scenario = data["scenario"][launch_type]

        mode = ThresholdMode(
            data.get("mode", "and")
        )

        metrics = tuple(
            MetricPolicy(
                metric=scenario["metric"],
                statistic=statistic,
                threshold=Threshold(
                    absolute_ms=rule["absolute_ms"],
                    relative_percent=rule["relative_percent"],
                    mode=mode,
                ),
            )
            for statistic, rule in scenario.items()
            if statistic != "metric"
        )

        return RegressionPolicy(
            metrics=metrics,
            min_samples=data["min_samples"],
            min_success_rate=data["min_success_rate"],
        )

    except (KeyError, TypeError, ValueError) as exc:
        raise BaselineError(
            f"Invalid regression policy: {path}"
        ) from exc


def write_report(
    output: Path,
    payload: dict,
) -> None:

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Refuse to overwrite an existing report.
    with output.open("x", encoding="utf-8",) as file:
        json.dump(payload,
                  file,
                  indent=2,
                  ensure_ascii=False,
                  allow_nan=False,
                  )
        file.write("\n")

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Startup regression analysis" \
    )

    parser.add_argument(
        "--baseline",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--candidate",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--policy",
        type=Path,
        default=Path("benchmarks/policies/startup_thresholds.json"),
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
    )

    args = parser.parse_args()

    try:

        baseline = load_snapshot(args.baseline)
        candidate = load_snapshot(args.candidate)

        policy = load_policy(
            args.policy,
            baseline.launch_type,
        )

        report = analyze_regression(
            baseline,
            candidate,
            policy,
        )

        payload = {
            "schema_version": 1,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            **asdict(report),
        }

        write_report(
            args.output,
            payload,
        )

    except (BaselineError, OSError, ValueError) as exc:
        print(
            f"Analysis error: {exc}",
            file=sys.stderr
        )

        return 3

    print(f"Scenario: {report.launch_type}")
    print(f"Overall: {report.status.value.upper()}")

    for issue in report.issues:
        print(f"Issue: {issue}")

    for item in report.comparisons:
        print(
            f"{item.metric}.{item.statistic}"
            f"{item.status.value.upper()}"
        )

        if item.delta_ms is not None:
            print(
                f" Baseline: {item.baseline_value:.2f} ms"
            )

            print(
                f"  Candidate: {item.candidate_value:.2f} ms"
            )
            print(
                f"  Delta: {item.delta_ms:+.2f} ms"
                f"({item.delta_present:+.2f}%)"
            )

        if item.reason:
            print(f" Reason: {item.reason}")

    print(f"Report: {args.output}")

    return EXIT_CODES[report.status]

if __name__ == "__main__":
    raise SystemExit(main())