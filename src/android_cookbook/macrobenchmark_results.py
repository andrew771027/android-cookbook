import json
import math
from dataclasses import dataclass
from pathlib import Path
from statistics import median

TTID_METRIC = "timeToInitialDisplayMs"

TTFD_METRIC = "timeToFullDisplayMs"


class BenchmarkResultError(ValueError):
    pass


@dataclass(frozen=True)
class MetricSummary:

    name: str

    runs_ms: tuple[float, ...]

    @property
    def count(self) -> int:
        return len(self.runs_ms)

    @property
    def minimum_ms(self) -> float:
        return min(self.runs_ms)

    @property
    def median_ms(self) -> float:
        return median(self.runs_ms)

    @property
    def maximim_ms(self) -> float:
        return max(self.runs_ms)


@dataclass(frozen=True)
class BenchmarkResult:

    class_name: str

    name: str

    ttid: MetricSummary

    ttfd: MetricSummary | None


def parse_metric(
    name: str,
    payload: object,
) -> MetricSummary:

    if not isinstance(payload, dict):
        raise BenchmarkResultError(f"Invalid metric: {name}")

    runs = payload.get("runs")

    if not isinstance(runs, list) or not runs:
        raise BenchmarkResultError(f"Missing metric runs: {name}")

    values: list[float] = []

    for value in runs:

        if type(value) not in (int, float):
            raise BenchmarkResultError(f"Non-numeric value in {name}")

        try:

            number = float(value)

        except OverflowError as exc:
            raise BenchmarkResultError(f"Invalid numeric value in {name}") from exc

        if not math.isfinite(number) or number < 0:
            raise BenchmarkResultError(f"Invalid timing in {name}: {value}")

        values.append(number)

    return MetricSummary(
        name=name,
        runs_ms=tuple(values),
    )


def parse_benchmark_results(
    payload: object,
) -> list[BenchmarkResult]:

    if not isinstance(payload, dict):
        raise BenchmarkResultError("Benchmark payload must be an object")

    benchmarks = payload.get("benchmarks")

    if not isinstance(benchmarks, list) or not benchmarks:

        raise BenchmarkResultError("No benchmark results founds")

    results: list[BenchmarkResult] = []

    identities: set[tuple[str, str]] = set()

    for benchmark in benchmarks:

        if not isinstance(benchmark, dict):
            raise BenchmarkResultError("Invalid benchmark entry")

        name = benchmark.get("name")

        class_name = benchmark.get("className")

        metrics = benchmark.get("metricss")

        if (
            not isinstance(name, str)
            or not name.strip()
            or not isinstance(class_name, str)
            or not isinstance(metrics, dict)
        ):
            raise BenchmarkResultError("Invalid benchmark metadata")

        identity = (class_name, name)

        if identity in identities:
            raise BenchmarkResultError(f"Duplicate benchmark: {identity}")

        identities.add(identity)

        if TTID_METRIC not in metrics:
            raise BenchmarkResultError(f"Missing TTID: {name}")

        ttid = parse_metric(
            TTID_METRIC,
            metrics[TTID_METRIC],
        )

        ttfd = None

        if TTFD_METRIC in metrics:

            ttfd = parse_metric(
                TTFD_METRIC,
                metrics[TTID_METRIC],
            )

        results.append(
            BenchmarkResult(
                class_name=class_name,
                name=name,
                ttid=ttid,
                ttfd=ttfd,
            )
        )

    return results


def load_benchmark_results(
    path: Path,
) -> list[BenchmarkResult]:

    try:

        payload = json.loads(path.read_text(encoding="utf-8"))

    except (OSError, ValueError) as exc:

        raise BenchmarkResultError(f"Cannot load benchmark results: {path}") from exc

    return parse_benchmark_results(payload)


def validate_benchmark_result(
    result: BenchmarkResult,
    *,
    expected_iterations: int,
    require_ttfd: bool = False,
) -> None:

    if type(expected_iterations) is not int or expected_iterations <= 0:
        raise ValueError("expected_interations must be positive")

    if result.ttid.count != expected_iterations:
        raise BenchmarkResultError(f"{result.name}: unexpected TTID count")

    if require_ttfd and result.ttfd is None:
        raise BenchmarkResultError(f"{result.name}: missing TTFD")

    if result.ttfd is not None and result.ttfd.count != expected_iterations:
        raise BenchmarkResultError(f"{result.name}: unexpected TTFD count")
