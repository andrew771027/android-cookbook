import pytest

from android_cookbook.macrobenchmark_results import (
    TTFD_METRIC,
    TTID_METRIC,
    BenchmarkResultError,
    parse_benchmark_results,
    parse_metric,
    validate_benchmark_result,
)


def make_payload(
    ttid_runs=None,
    ttfd_runs=None,
):

    if ttid_runs is None:
        ttid_runs = [100, 200, 300]

    metrics = {
        TTID_METRIC: {
            "runs": ttid_runs,
        }
    }

    if ttfd_runs is not None:

        metrics[TTFD_METRIC] = {
            "runs": ttfd_runs,
        }

    return {
        "benchmarks": [
            {
                "className": "example.StartupBenchmark",
                "name": "coldFull",
                "metrics": metrics,
            }
        ]
    }


def test_parse_metric():

    metric = parse_metric(
        TTID_METRIC,
        {"runs": [300, 100, 200]},
    )

    assert metric.count == 3

    assert metric.minimum_ms == 100

    assert metric.median_ms == 200

    assert metric.maximim_ms == 300

    assert metric.runs_ms == (300.0, 100.0, 200.0)


def test_parse_even_sample_median():

    metric = parse_metric(
        TTID_METRIC,
        {"runs": [100, 200, 300, 400]},
    )

    assert metric.median_ms == 250


@pytest.mark.parametrize(
    "runs",
    [
        [],
        [-100],
        [float("nan")],
        [float("inf")],
        [True],
        ["100"],
        [None],
        [100**1000],
    ],
)
def test_invalid_metric_runs(runs):

    with pytest.raises(BenchmarkResultError):

        parse_metric(
            TTID_METRIC,
            {"runs": runs},
        )


def test_parse_complete_result():

    payload = make_payload(
        ttid_runs=[100, 200, 300],
        ttfd_runs=[500, 600, 700],
    )

    results = parse_benchmark_results(payload)

    assert len(results) == 1

    result = results[0]

    assert result.name == "coldFull"

    assert result.ttid.median_ms == 200

    assert result.ttfd is not None

    assert result.ttfd.median_ms == 600


def test_missing_optional_ttfd():

    result = parse_benchmark_results(make_payload())[0]

    assert result.ttfd is None

    validate_benchmark_result(
        result,
        expected_iterations=3,
    )


def test_missing_required_ttfd():

    result = parse_benchmark_results(make_payload())[0]

    with pytest.raises(
        BenchmarkResultError,
        match="missing TTFD",
    ):

        validate_benchmark_result(
            result,
            expected_iterations=3,
            require_ttfd=True,
        )


def test_incomplete_ttid_samples():

    result = parse_benchmark_results(make_payload())[0]

    with pytest.raises(BenchmarkResultError, match="unexpected TTID count"):

        validate_benchmark_result(
            result,
            expected_iterations=10,
        )


def test_incomplete_ttfd_samples():

    result = parse_benchmark_results(
        make_payload(
            ttid_runs=[100, 200, 300],
            ttfd_runs=[500, 600],
        )
    )[0]

    with pytest.raises(BenchmarkResultError, match="unexpected TTFD count"):

        validate_benchmark_result(
            result,
            expected_iterations=3,
            require_ttfd=True,
        )


def test_missing_ttid():

    payload = make_payload()

    payload["benchmarks"][0]["metrics"] = {}

    with pytest.raises(BenchmarkResultError, match="Missing TTID"):

        parse_benchmark_results(payload)


def test_duplicate_benchmark_identity():

    payload = make_payload()

    payload["benchmarks"].append(payload["benchmarks"][0])

    with pytest.raises(
        BenchmarkResultError,
        match="Duplicate benchmark",
    ):

        parse_benchmark_results(payload)


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"benchmarks": []},
        {"benchmarks": "invalid"},
        {"benchmarks": [None]},
    ],
)
def test_invalid_benchmark_payload(payload):

    with pytest.raises(BenchmarkResultError):

        parse_benchmark_results(payload)
