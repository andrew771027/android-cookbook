import pytest

from android_cookbook.activity_lifecycle import (
    clear_logcat,
    run_adb_command,
)
from android_cookbook.full_display_diagnostics import (
    PACKAGE,
    DisplayMode,
    DisplayStatus,
    launch_full_display_activity,
    wait_for_full_display,
)
from android_cookbook.package_manager import (
    install_apk,
    package_exists,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.requires_android,
    pytest.mark.destructive,
]


@pytest.fixture
def full_display_app(
    android_serial,
    test_apk,
    clean_test_package,
):

    assert android_serial.startswith("emulator-")

    install_apk(
        android_serial,
        test_apk,
        allow_test_packages=True,
    )

    assert package_exists(
        android_serial,
        PACKAGE,
    )

    yield PACKAGE

    run_adb_command(
        android_serial,
        "shell",
        "am",
        "force-stop",
        PACKAGE,
    )


def prepare_experiment(serial):

    run_adb_command(
        serial,
        "shell",
        "am",
        "force-stop",
        PACKAGE,
    )

    clear_logcat(serial)


@pytest.mark.parametrize(
    "mode",
    [
        DisplayMode.ASYNC,
        DisplayMode.BLOCKING,
    ],
)
def test_full_display_measurement(
    android_serial,
    full_display_app,
    mode,
):

    prepare_experiment(android_serial)

    launch_full_display_activity(
        android_serial,
        mode=mode,
        delay_ms=1500,
    )

    observation = wait_for_full_display(
        android_serial,
        timeout_seconds=30,
    )

    timing = observation.timing

    assert timing.status == DisplayStatus.COMPLETE, observation.raw_logcat

    assert timing.ttid_ms is not None

    assert timing.ttfd_ms is not None

    assert timing.ttid_ms >= 0

    assert timing.ttfd_ms >= timing.ttid_ms

    assert timing.display_gap_ms is not None

    assert timing.display_gap_ms >= 0

    assert "event=content_ready" in observation.raw_logcat

    assert "event=report_fully_drawn" in observation.raw_logcat


def test_missing_fully_drawn_report(
    android_serial,
    full_display_app,
):

    prepare_experiment(android_serial)

    launch_full_display_activity(
        android_serial,
        mode=DisplayMode.ASYNC,
        delay_ms=1000,
        report_fully_drawn=False,
    )

    observation = wait_for_full_display(
        android_serial,
        timeout_seconds=10,
    )

    timing = observation.timing

    assert timing.status == DisplayStatus.MISSING_TTFD, observation.raw_logcat

    assert timing.ttid_ms is not None

    assert timing.ttfd_ms is None

    assert timing.display_gap_ms is None

    assert "event=report_disabled" in observation.raw_logcat

    assert "event=report_fully_drawn" not in observation.raw_logcat
