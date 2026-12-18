from unittest.mock import Mock

import pytest

from android_cookbook import full_display_diagnostics as fd

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("+0ms", 0),
        ("+500ms", 500),
        ("+1s", 1000),
        ("+1s250ms", 1250),
        ("+2s450ms", 2450),
        ("+1m2s300ms", 62300),
        ("+1h2m3s4ms", 3723004),
        ("+1d", 86400000),
        ("500ms", 500),
    ],
)
def test_parse_duration_ms(raw, expected):

    assert fd.parse_duration_ms(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "+",
        "-500ms",
        "invalid",
        "100",
        "1.5s",
        "+2ms1s",
    ],
)
def test_invalid_duration(raw):

    with pytest.raises(ValueError):
        fd.parse_duration_ms(raw)


def test_normalize_component():

    assert fd.normalize_component(fd.COMPONENT) == f"{fd.PACKAGE}/{fd.PACKAGE}.FullDisplayActivity"


def make_log(
    event,
    duration,
    component=fd.COMPONENT,
):

    return f"I/ActivityTaskManager( 1234): {event} {component}: {duration}"


def test_parse_display_events():

    output = "\n".join(
        [
            make_log("Displayed", "+500ms"),
            make_log("Fully drawn", "+2s450ms"),
        ],
    )

    events = fd.parse_display_events(output)

    assert len(events) == 2

    assert events[0].event_type == fd.DisplayEventType.DISPLAYED
    assert events[0].duration_ms == 500

    assert events[1].event_type == fd.DisplayEventType.FULLY_DRAWN
    assert events[1].duration_ms == 2450


def test_ignore_unrelated_logs():

    output = "\n".join(
        [
            "I/CookbookDisplay: content_ready",
            "I/SomeApp: Displayed fake/.Activity: +1ms",
            make_log("Displayed", "+500ms"),
        ],
    )

    events = fd.parse_display_events(output)

    assert len(events) == 1


def test_filter_other_activity():

    output = "\n".join(
        [
            make_log("Displayed", "+100ms", "com.android.settings/.Settings"),
            make_log("Displayed", "+500ms"),
            make_log("Fully drawn", "+2s"),
        ],
    )

    timing = fd.extract_display_timing(fd.parse_display_events(output))

    assert timing.ttid_ms == 500
    assert timing.ttfd_ms == 2000


def test_complete_display_timing():

    output = "\n".join(
        [
            make_log("Displayed", "+500ms"),
            make_log("Fully drawn", "+2s"),
        ],
    )

    timing = fd.extract_display_timing(fd.parse_display_events(output))

    assert timing.status == fd.DisplayStatus.COMPLETE
    assert timing.ttid_ms == 500
    assert timing.ttfd_ms == 2000
    assert timing.display_gap_ms == 1500


def test_missing_ttfd():

    events = fd.parse_display_events(make_log("Displayed", "+500ms"))

    timing = fd.extract_display_timing(events)

    assert timing.status == fd.DisplayStatus.MISSING_TTFD
    assert timing.ttid_ms == 500
    assert timing.ttfd_ms is None
    assert timing.display_gap_ms is None


def test_missing_ttid():

    events = fd.parse_display_events(make_log("Fully drawn", "+2s"))

    timing = fd.extract_display_timing(events)

    assert timing.status == fd.DisplayStatus.MISSING_TTID
    assert timing.ttid_ms is None
    assert timing.ttfd_ms == 2000


def test_empty_log():

    timing = fd.extract_display_timing([])

    assert timing.status == fd.DisplayStatus.MISSING_TTID
    assert timing.ttid_ms is None
    assert timing.ttfd_ms is None


def test_invalid_timing_order():

    output = "\n".join(
        [
            make_log("Displayed", "+1000ms"),
            make_log("Fully drawn", "+500ms"),
        ],
    )

    timing = fd.extract_display_timing(fd.parse_display_events(output))

    assert timing.status == fd.DisplayStatus.INVALID
    assert timing.display_gap_ms is None


def test_equal_display_times():

    output = "\n".join(
        [
            make_log("Displayed", "+500ms"),
            make_log("Fully drawn", "+500ms"),
        ],
    )

    timing = fd.extract_display_timing(fd.parse_display_events(output))

    assert timing.status == fd.DisplayStatus.COMPLETE
    assert timing.display_gap_ms == 0


def test_multiple_launches_are_invalid():

    output = "\n".join(
        [
            make_log("Displayed", "+500ms"),
            make_log("Fully drawn", "+2s"),
            make_log("Displayed", "+400ms"),
        ],
    )

    timing = fd.extract_display_timing(fd.parse_display_events(output))

    assert timing.status == fd.DisplayStatus.INVALID


def test_short_and_full_component_names():

    full_component = f"{fd.PACKAGE}/{fd.PACKAGE}.FullDisplayActivity"

    output = "\n".join(
        [
            make_log("Displayed", "+500ms", fd.COMPONENT),
            make_log("Fully drawn", "+2s", full_component),
        ],
    )

    timing = fd.extract_display_timing(fd.parse_display_events(output))

    assert timing.status == fd.DisplayStatus.COMPLETE


@pytest.mark.parametrize(
    "delay",
    [
        -1,
        10001,
        1.5,
        True,
    ],
)
def test_invalid_delay(delay):

    with pytest.raises(ValueError):
        fd.validate_delay(delay)


def test_launch_command(monkeypatch):

    adb = Mock(return_value="Status: ok\nComplete")

    monkeypatch.setattr(
        fd,
        "run_adb_command",
        adb,
    )

    fd.launch_full_display_activity(
        "emulator-5554",
        mode=fd.DisplayMode.ASYNC,
        delay_ms=2000,
        report_fully_drawn=True,
    )

    adb.assert_called_once_with(
        "emulator-5554",
        "shell",
        "am",
        "start",
        "-W",
        "-n",
        fd.COMPONENT,
        "--es",
        "cookbook_display_mode",
        "async",
        "--el",
        "cookbook_delay_ms",
        "2000",
        "--ez",
        "cookbook_report_fully_drawn",
        "true",
        timeout=30.0,
    )


def test_launch_failure(monkeypatch):

    monkeypatch.setattr(
        fd,
        "run_adb_command",
        Mock(
            return_value="Error: Activity not foun",
        ),
    )

    with pytest.raises(fd.DisplayDiagnosticsError):

        fd.launch_full_display_activity("emulator-5554")


class FakeClock:

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


@pytest.fixture
def fake_clock(monkeypatch):

    clock = FakeClock()

    monkeypatch.setattr(
        fd.time,
        "monotonic",
        clock.monotonic,
    )

    monkeypatch.setattr(
        fd.time,
        "sleep",
        clock.sleep,
    )

    return clock


def test_wait_for_full_display(
    monkeypatch,
    fake_clock,
):
    displayed = make_log(
        "Displayed",
        "+500ms",
    )

    fully_drawn = make_log(
        "Fully drawn",
        "+2s",
    )

    read_logcat = Mock(
        side_effect=[
            displayed,
            displayed + "\n" + fully_drawn,
        ]
    )

    monkeypatch.setattr(
        fd,
        "read_display_logcat",
        read_logcat,
    )

    observation = fd.wait_for_full_display(
        "emulator-5554",
        timeout_seconds=5,
        poll_interval=0.5,
    )

    assert observation.timing.status == fd.DisplayStatus.COMPLETE

    assert observation.timing.ttfd_ms == 2000

    assert read_logcat.call_count == 2

    assert fake_clock.now == 0.5


def test_wait_timeout_preserves_ttid(monkeypatch, fake_clock):

    read_logcat = Mock(
        return_value=make_log(
            "Displayed",
            "+500ms",
        )
    )

    monkeypatch.setattr(
        fd,
        "read_display_logcat",
        read_logcat,
    )

    observation = fd.wait_for_full_display(
        "emulator-5554",
        timeout_seconds=2,
        poll_interval=0.5,
    )

    assert observation.timing.status == fd.DisplayStatus.MISSING_TTFD

    assert observation.timing.ttid_ms == 500

    assert observation.timing.ttfd_ms is None

    assert fake_clock.now == 2.0

    assert read_logcat.call_count == 4


@pytest.mark.parametrize(
    "timeout, interval",
    [
        (0, 0.2),
        (-1, 0.2),
        (5, 0),
        (5, -1),
        (float("nan"), 0.2),
        (5, float("inf")),
    ],
)
def test_invalid_polling_config(timeout, interval):

    with pytest.raises(ValueError):

        fd.wait_for_full_display(
            "emulator-5554",
            timeout_seconds=timeout,
            poll_interval=interval,
        )


def test_parse_real_api36_display_logs():

    output = (
        "\nI/ActivityTaskManager(  686): Displayed "
        "com.example.androidcookbook.fixture/.FullDisplayActivity for user 0: +1s650ms\n"
        "I/ActivityTaskManager(  686): Fully drawn "
        "com.example.androidcookbook.fixture/.FullDisplayActivity:+3s219ms\n"
    )

    events = fd.parse_display_events(output)

    assert len(events) == 2

    timing = fd.extract_display_timing(events)

    assert timing.status == fd.DisplayStatus.COMPLETE

    assert timing.ttid_ms == 1650
    assert timing.ttfd_ms == 3219
    assert timing.display_gap_ms == 1569


def test_final_read_timeout_preserves_sample(monkeypatch, fake_clock):
    sample = make_log("Displayed", "+500ms")

    def read(serial, *, timeout):
        if fake_clock.now == 0:
            return sample
        fake_clock.sleep(timeout)
        raise fd.AdbTimeoutError("timed out")

    monkeypatch.setattr(fd, "read_display_logcat", read)
    result = fd.wait_for_full_display("emulator-5554", timeout_seconds=0.25)
    assert result.raw_logcat == sample
    assert result.timing.status == fd.DisplayStatus.MISSING_TTFD
    assert result.timing.ttid_ms == 500


@pytest.mark.parametrize("timeout", [0.1, 15])
def test_adb_timeout_without_sample_or_before_deadline(monkeypatch, fake_clock, timeout):
    def read(serial, *, timeout):
        if timeout == 10 and fake_clock.now == 0:
            return ""
        fake_clock.sleep(timeout)
        raise fd.AdbTimeoutError("timed out")

    monkeypatch.setattr(fd, "read_display_logcat", read)
    with pytest.raises(fd.AdbTimeoutError):
        fd.wait_for_full_display("emulator-5554", timeout_seconds=timeout)
