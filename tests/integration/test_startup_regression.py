import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "candidate_values, expected_status, expected_code",
    [
        (
            {
                "median": 1050,
                "p95": 1250,
            },
            "pass",
            0,
        ),
        (
            {
                "median": 800,
                "p95": 900,
            },
            "improved",
            0,
        ),
        (
            {
                "median": 1300,
                "p95": 1600,
            },
            "regression",
            1,
        ),
        (
            {"api_level": "35"},
            "inconclusive",
            2,
        ),
    ],
)
def test_regression_cli(
    snapshot_factory,
    tmp_path,
    candidate_values,
    expected_status,
    expected_code,
):
    baseline = snapshot_factory("baseline")

    candidate = snapshot_factory(
        "candidate",
        **candidate_values,
    )

    output = tmp_path / "regressionn" / "report.json"

    completed = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "examples" / "startup_regression.py"),
            "--baseline",
            str(baseline),
            "--candidate",
            str(candidate),
            "--policy",
            str(PROJECT_ROOT / "benchmarks" / "policies" / "startup_thresholds.json"),
            "--output",
            str(output),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert completed.returncode == expected_code, completed.stdout + "\n" + completed.stderr

    assert output.is_file()

    report = json.loads(output.read_text(encoding="utf-8"))

    assert report["status"] == expected_status
    assert report["schema_version"] == 1
    assert report["launch_type"] == "cold"

    assert "policy" in report
    assert "comparisons" in report
    assert "issues" in report

    if expected_status == "inconclusive":
        assert report["issues"]
        assert report["comparisons"] == []


def test_cli_missing_baseline(tmp_path):
    completed = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "examples" / "startup_regression.py"),
            "--baseline",
            str(tmp_path / "missing"),
            "--candidate",
            str(tmp_path / "candidate"),
            "--output",
            str(tmp_path / "report.json"),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert completed.returncode == 3
    assert "Analysis error" in completed.stderr
    assert not (tmp_path / "report.json").exists()
