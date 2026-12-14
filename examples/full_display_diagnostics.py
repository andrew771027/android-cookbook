import argparse
import json
import sys

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from android_cookbook.activity_lifecycle import (
    LifecycleError,
    clear_logcat,
    run_adb_command,
)

from android_cookbook.full_display_diagnostics import (
    PACKAGE,
    DisplayDiagnosticsError,
    DisplayMode,
    DisplayStatus,
    launch_full_display_activity,
    validate_delay,
    wait_for_full_display,
)

def force_stop(serial: str) -> None:

    run_adb_command(
        serial,
        "shell",
        "am",
        "force-stop",
        PACKAGE,
    )

def create_output_directory(root: Path) -> Path:

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%SZ")

    directory = root / f"{timestamp}-{uuid4().hex[:8]}"

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )

    return directory

def main() -> int:

    parser = argparse.ArgumentParser(
        description="Android Full Display Diagnostics"
    )

    parser.add_argument(
        "--serial",
        required=True,
    )

    parser.add_argument(
        "--mode",
        choices=["blocking", "async"],
        default="async",
    )

    parser.add_argument(
        "--delay-ms",
        type=int,
        default=1500,
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0
    )

    parser.add_argument(
        "--no-report",
        action="store_true",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/full-displays"),
    )

    args = parser.parse_args()

    if not args.serial.startswith("emulator-"):
        parser.error(
            "Use a dedicated Android Emulator"
        )
    
    try:
        validate_delay(args.delay_ms)
    except ValueError as exc:
        parser.error(str(exc))
    
    directory = create_output_directory(
        args.output
    )

    exit_code = 3

    try:

        force_stop(args.serial)

        clear_logcat(args.serial)

        launch_output = launch_full_display_activity(
            args.serial,
            mode=DisplayMode(args.mode),
            delay_ms=args.delay_ms,
            report_fully_drawn=not args.no_report,
        )

        (directory / "launch.txt").write_text(launch_output, 
                                            encoding="utf-8",
                                            )

        observation = wait_for_full_display(args.serial, timeout_seconds=args.timeout,)

        timeing = observation.timing

        (directory / "logcat.txt").write_text(
            observation.raw_logcat,
            encoding="utf-8",
        )

        payload = {
            "schema_version": 1,
            "timing_unit": "ms",
            "timing_source": "framework_logcat",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "config": {
                "serial": args.serial,
                "mode": args.mode,
                "delay_ms": args.delay_ms,
                "report_full_drawn": not args.no_report,
                "timeout_seconds": args.timeout,
            },
            "timing": {
                **asdict(timing),
                "delay_gap_ms": timing.display_gap_ms,
            },
        }

        (directory / "display_timing.json").write_text(
            json.dumps(
                paylaod,
                intent=2,
                allow_nan=False,
            ) + "\n",
            encoding="utf-8",
        )

        print(f"Status: {timing.status.value}")
        print(f"TTID: {timing.ttid_ms}")
        print(f"TTFDL {timing.ttfd_ms}")
        print(f"Display Gap: {timing.display_gap_ms} ms")
        print(f"Artifacts: {directory}")

        exit_code = 0 if timing.status == DisplayStatus.COMPLETE else 2
    
    except (LifecycleError, DisplayDiagnosticsError, OSError, ValueError) as exc:
        print (f"Diagnostics failed: {exc}", file=sys.stderr,)

        exit_code = 3
    
    finally:

        try:

            force_stop(args.serial)

        except LifecycleError as exc:

            print(
                f"Cleanup failed: {exc}",
                file=sys.stderr,
            )

            if exit_code == 0:
                exit_code = 3

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())