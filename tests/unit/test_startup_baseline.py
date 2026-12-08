import json

import pytest

from android_cookbook.startup_baseline import (
    BaselineError,
    compare_compatibility,
    load_snapshot,
)

def test_load_snapshot(snapshot_factory):
    directory = snapshot_factory("baseline")

    snapshot = load_snapshot(directory)

    assert snapshot.launch_type == "cold"
    assert snapshot.summary["successful_runs"] == 30
    assert snapshot.summary["total_time"]["median"] == 1000

def test_missing_summary(tmp_path):
    with pytest.raises(BaselineError):
        load_snapshot(tmp_path)

def test_invalid_json(snapshot_factory):
    directory = snapshot_factory("baseline")
    path = directory / "summary.json"

    document = json.loads(
        path.read_text(encoding="utf-8")
    )

    document["schema_version"] = 990

    path.write_text(
        json.dumps(document),
        encoding="utf-8",
    )

    with pytest.raises(
        BaselineError,
        match="Unsupported summary schema",
    ):
        load_snapshot(directory)

def test_compatible_snapshots(snapshot_factory):
    baseline = load_snapshot(
        snapshot_factory("baseline")
    )

    candidate = load_snapshot(
        snapshot_factory(
            "candidate",
            median=1100,
        )
    )

    assert compare_compatibility(
        baseline,
        candidate,
    ) == []


@pytest.mark.parametrize(
    "overrides, expected_issue",
    [
        (
            {"api_level": "35"},
            "android.api_level",
        ),
        (
            {"host_os": "Linux"},
            "host.os",
        ),
        (
            {"launch_type": "warm"},
            "launch_type",
        )
    ]
)
def test_incompatible_snapshots(
    snapshot_factory,
    overrides,
    expected_issue,
):
    baseline = load_snapshot(
        snapshot_factory("baseline")
    )

    candidate = load_snapshot(
        snapshot_factory(
            "candidate",
            **overrides,
        )
    )

    issues = compare_compatibility(
        baseline,
        candidate,
    )

    assert any(
        expected_issue in issue
        for issue in issues
    )

def test_missing_environemnt_metadata(
    snapshot_factory,
):
    baseline = load_snapshot(
        snapshot_factory("baseline")
    )

    directory = snapshot_factory("candidate")

    path = directory / "environment.json"

    environment = json.loads(
        path.read_text(encoding="utf-8")
    )

    del environment["android"]["abi"]

    path.write_text(
        json.dumps(environment),
        encoding="utf-8",
    )

    candidate = load_snapshot(directory)

    issues = compare_compatibility(
        baseline,
        candidate,
    )

    assert "android.abi: missing metadata" in issues


def test_inconsistent_run_counts(snapshot_factory):
    directory = snapshot_factory("baseline")

    path = directory / "summary.json"

    document = json.loads(
        path.read_text(encoding="utf-8")
    )

    document["summary"]["failed_runs"] = 5

    path.write_text(
        json.dumps(document),
        encoding="utf-8",
    )

    with pytest.raises(BaselineError, match="Inconsistent run counts",):
        load_snapshot(directory)