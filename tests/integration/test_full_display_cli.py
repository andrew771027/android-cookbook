import json
import subprocess
import sys
from pathlib import Path

import pytest

from android_cookbook.package_manager import install_apk

pytestmark = [
    pytest.mark.integration,
    pytest.mark.requires_android,
    pytest.mark.destructive,
]

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "extra_args, expected_code, expected_status",
    [
        ([], 0, "complete"),
        (["--no-report"], 2, "missing_ttfd"),
    ],
)
def test_full_display_cli(
    android_serial,
    test_apk,
    clean_test_package,
    tmp_path,
    extra_args,
    expected_code,
    expected_status,
):

    install_apk(
        android_serial,
        test_apk,
        allow_test_packages=True,
    )

    output = tmp_path / "full-display"

    completed = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "examples" / "full_display_diagnostics.py"),
            "--serial",
            android_serial,
            "--mode",
            "async",
            "--delay-ms",
            "1000",
            "--timeout",
            "15",
            "--output",
            str(output),
            *extra_args,
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    assert completed.returncode == expected_code, completed.stdout + "\n" + completed.stderr

    directories = list(output.iterdir())

    assert len(directories) == 1

    directory = directories[0]

    assert (directory / "launch.txt").is_file()

    assert (directory / "logcat.txt").is_file()

    report = json.loads((directory / "display_timing.json").read_text(encoding="utf-8"))

    assert report["schema_version"] == 1

    assert report["timing_unit"] == "ms"

    assert report["timing"]["status"] == expected_status

    assert report["timing"]["ttid_ms"] is not None

    if expected_status == "complete":

        assert report["timing"]["ttfd_ms"] is not None
        assert report["timing"]["display_gap_ms"] == (
            report["timing"]["ttfd_ms"] - report["timing"]["ttid_ms"]
        )

    else:

        assert report["timing"]["ttfd_ms"] is None

        assert report["timing"]["display_gap_ms"] is None
