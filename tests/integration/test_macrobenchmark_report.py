import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLI = PROJECT_ROOT / "examples" / "macrobenchmark_report.py"


def write_benchmark(
    path,
    *,
    runs,
    class_name="example.StartupBenchmark",
    ttfd_runs=None,
):

    metrics = {"timeToInitialDisplayMs": {"runs": runs}}

    if ttfd_runs is not None:

        metrics["timeToFullDisplayMs"] = {
            "runs": ttfd_runs,
        }

    payload = {
        "benchmarks": [
            {
                "className": class_name,
                "name": "coldFull",
                "metrics": metrics,
            }
        ]
    }

    path.write_text(
        json.dumps(payload),
        encoding="utf-8",
    )


def run_cli(source, output, *, environment="emulator"):

    return subprocess.run(
        [
            sys.executable,
            str(CLI),
            str(source),
            "--output",
            str(output),
            "--iterations",
            "3",
            "--environment",
            environment,
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


@pytest.mark.parametrize("environment", ["emulator", "physical"])
def test_report_pipeline(tmp_path, environment):

    source = tmp_path / "benchmarkData.json"

    output = tmp_path / "summary.json"

    write_benchmark(
        source,
        runs=[100, 200, 300],
    )

    completed = run_cli(source, output, environment=environment)

    assert completed.returncode == 0, completed.stderr

    report = json.loads(output.read_text(encoding="utf-8"))

    assert report["schema_version"] == 1

    assert report["source"] == "androidx_macrobenchmark"

    assert report["environment"] == environment

    result = report["benchmarks"][0]

    assert result["ttid"]["count"] == 3

    assert result["ttid"]["median_ms"] == 200

    assert result["ttfd"] is None


def test_reject_incomplete_benchmark(tmp_path):

    source = tmp_path / "benchmarkData.json"

    output = tmp_path / "summary.json"

    write_benchmark(
        source,
        runs=[100, 200],
    )

    completed = run_cli(source, output)

    assert completed.returncode == 2

    assert not output.exists()


def test_full_display_requires_ttfd(tmp_path):

    source = tmp_path / "benchmarkData.json"

    output = tmp_path / "summary.json"

    write_benchmark(
        source,
        runs=[100, 200, 300],
        class_name="example.FullDisplayBenchmark",
    )

    completed = run_cli(source, output)

    assert completed.returncode == 2

    assert "missing TTFD" in completed.stderr

    assert not output.exists()


def test_full_display_report(tmp_path):

    source = tmp_path / "benchmarkData.json"

    output = tmp_path / "summary.json"

    write_benchmark(
        source,
        runs=[100, 200, 300],
        ttfd_runs=[500, 600, 700],
        class_name="example.FullDisplayBenchmark",
    )

    completed = run_cli(source, output)

    assert completed.returncode == 0

    report = json.loads(output.read_text(encoding="utf-8"))

    result = report["benchmarks"][0]

    assert result["ttfd"]["count"] == 3

    assert result["ttfd"]["median_ms"] == 600
