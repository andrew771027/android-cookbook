import pytest

from android_cookbook.startup_baseline import load_snapshot

from android_cookbook.startup_regression import (
    MetricPolicy,
    RegressionPolicy,
    RegressionStatus,
    Threshold,
    ThresholdMode,
    analyze_regression,
    calculate_delta,
    classify_delta,
)

def make_policy(
    min_samples=30,
    min_success_rate=1.0,
):
    return RegressionPolicy(
        metric=(
            MetricPolicy(
                metric="total_time",
                statistic="median",
                threshold=Threshold(
                    absolute_ms=100,
                    relative_percent=10,
                ),
            ),
            MetricPolicy(
                metric="total_time",
                statistic="p95",
                threshold=Threshold(
                    absolute_ms=200,
                    relative_percent=15,
                ),
            ),
        ),
        min_samples=min_samples,
        min_success_rate=min_success_rate,
    )

def test_calculate_delta():
    absolute, relative = calculate_delta(baseline=1000, candidate=1150)

    assert absolute == 150
    assert relative == pytest.approx(15)

def test_calculate_delta():
    absolute, relative = calculate_delta(baseline=1000, candidate=800)

    assert absolute == -200
    assert relative == pytest.approx(-20)

@pytest.mark.parametrize(
    "baseline, candidate",
    [
        (0, 100),
        (-1, 100),
        (100, -1),
        (float("nan"), 100),
        (100, float("inf")),
    ],
)
def test_invalud_delta_inputs(
    baseline,
    candidate,
):
    with pytest.raises(ValueError):
        calculate_delta(baseline, candidate)

@pytest.mark.parametrize(
    "candidate, expected",
    [
        (1000, RegressionStatus.PASS),
        (1050, RegressionStatus.PASS),
        (1100, RegressionStatus.PASS),
        (1150, RegressionStatus.REGRESSION),
        (950, RegressionStatus.PASS),
        (800, RegressionStatus.IMPROVED),
    ],
)
def test_threshold_classification(
    candidate,
    expected,
):
    threshold = Threshold(
        absolute_ms=100,
        relative_percent=10,
    )

    absolute, relative = calculate_delta(
        1000,
        candidate,
    )

    assert classify_delta(absolute, relative, threshold) == expected

@pytest.mark.parametrize(
    "mode, expected",
    [
        (ThresholdMode.AND, RegressionStatus.PASS),
        (ThresholdMode.OR, RegressionStatus.REGRESSION),
    ]
)
def test_threshold_mode(mode, expected):
    threshold = Threshold(
        absolute_ms=100,
        relative_percent=10,
        mode=mode,
    )

    # 60 ms is below absolute threshold,
    # but 30% exceeds relative threshold.
    absolute, relative = calculate_delta(200, 260)

    assert classify_delta(absolute, relative, threshold) == expected

def test_full_regression(snapshot_factory):
    baseline = load_snapshot(
        snapshot_factory("baseline")
    )

    candidate = load_snapshot(
        snapshot_factory(
            "candidate",
            median=1300,
            p95=1600,
        )
    )

    report = analyze_regression(
        baseline,
        candidate,
        make_policy(),
    )

    assert report.status == RegressionStatus.REGRESSION
    assert report.comparisons[0].delta_ms == 300
    assert report.comparisons[0].delta_percent == pytest.approx(30)

def test_full_improvement(snapshot_factory):
    baseline = load_snapshot(
        snapshot_factory("baseline")
    )

    candidate = load_snapshot(
        snapshot_factory(
            "candidate",
            median=800,
            p95=900,
        )
    )

    report = analyze_regression(baseline=baseline, candidate=candidate, policy=make_policy(),)

    assert report.status == RegressionStatus.IMPROVED

