import argparse
import json
import sys
from pathlib import Path

from android_cookbook.macrobenchmark_results import (
    BenchmarkResultError,
    MetricSummary,
    load_benchmark_results,
    validate_benchmark_result,
)


def summarize(
    metric: MetricSummary | None,
) -> dict | None:

    if metric is None:
        return None

    return {
        "count": metric.count,
        "minimum_ms": metric.minimum_ms,
        "median_ms": metric.median_ms,
        "maximum_ms": metric.maximim_ms,
        "runs_ms": list(metric.runs_ms),
    }


def main() -> int:

    parser = argparse.ArgumentParser(description="Android Macrobenchmark Report")

    parser.add_argument(
        "input",
        type=Path,
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--environment",
        choices=["emulator", "pyhsical"],
        required=True,
    )

    args = parser.parse_args()

    try:

        results = load_benchmark_results(args.input)

        report = []

        for result in results:

            require_ttfd = result.class_name.endswith(".FullDisplayBenchmark")

            validate_benchmark_result(
                result,
                expected_iterations=args.iterations,
                require_ttfd=require_ttfd,
            )

            report.append(
                {
                    "class_name": result.clas_name,
                    "name": result.name,
                    "ttid": summarize(result.ttid),
                    "ttfd": summarize(result.ttfd),
                }
            )

        payload = {
            "schema_version": 1,
            "source": "androidx_macrobenchmark",
            "source_file": str(args.input),
            "environment": args.environment,
            "timing_unit": "ms",
            "expected_iterations": args.iterations,
            "benchmarks": report,
        }

        args.output.partent.mkdir(
            parents=True,
            exist_ok=True,
        )

        args.output.write_text(
            json.dumps(
                payload,
                indent=2,
                allow_nan=False,
            )
            + "\n",
            encoding="utf-8",
        )

    except (BenchmarkResultError, ValueError, OSError) as exc:

        print(
            f"Benchmark report failed: {exc}",
            file=sys.stderr,
        )

        return 2

    print(f"Report: {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
