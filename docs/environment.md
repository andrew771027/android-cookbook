# Set up your environment

Install the Python dependencies and Android tools, connect a device, then run the project.
The command examples use Bash or Zsh; run project commands from the repository root.

## Requirements

| Tool | Required | Purpose |
| --- | --- | --- |
| Git | Yes | Source control |
| Python 3.14+ | Yes | Version declared by `pyproject.toml` |
| Poetry 2.x | Yes | Dependencies and virtual environments |
| JDK 17 | For Java formatting and APK builds | Provides Java for pre-commit and Gradle |
| Android SDK Platform Tools | For device commands and tests | Provides `adb` and `fastboot` |
| Android Emulator or physical device | For device commands | Supplies live output. The shared pytest fixture requires an emulator |

Poetry installs `pytest`, `hypothesis`, and `pre-commit` from the project dependencies.

## 1. Install Android Platform Tools

Install Android Studio or standalone Platform Tools, then add the directory containing `adb` to
`PATH`. Typical SDK roots are `$HOME/Library/Android/sdk` on macOS, `$HOME/Android/Sdk` on Linux,
and `%LOCALAPPDATA%\Android\Sdk` on Windows.

For macOS with the default location:

```bash
export ANDROID_HOME="$HOME/Library/Android/sdk"
export PATH="$PATH:$ANDROID_HOME/platform-tools"
export PATH="$PATH:$ANDROID_HOME/emulator"
```

## 2. Verify Android tools

```bash
adb version
adb start-server
adb devices -l
bash scripts/health_check.sh
```

The health check verifies ADB, starts its server, lists devices, and reports the emulator version
when that command is available.

## 3. Prepare a device

Start an Android Virtual Device, or enable Developer options and USB debugging on a physical
device. For hardware, unlock it and accept the RSA authorization prompt.

Look for `device` in the second column:

```text
List of devices attached
emulator-5554 device product:sdk_gphone64_arm64 model:sdk_gphone64_arm64
```

- `unauthorized`: unlock the device and approve USB debugging.
- `offline`: reconnect it or restart ADB.
- No rows: check the cable, USB mode, SDK path, or emulator status.

If the device is offline, restart ADB. This disconnects existing ADB sessions:

```bash
adb kill-server
adb start-server
adb devices -l
```

## 4. Install and run the project

```bash
poetry install
poetry run python --version
poetry run pytest --version
```

The Python package lives under `src/`. Set `PYTHONPATH=src` so the commands can find it,
including when the package has not been installed into the active environment:

```bash
# Android build properties
PYTHONPATH=src poetry run python -m android_cookbook.device_info

# Package installation status and APK paths
PYTHONPATH=src poetry run python -m android_cookbook.package_info --package com.android.settings

# Shell user, kernel, and root entries
PYTHONPATH=src poetry run python -m android_cookbook.shell_info
```

All three commands select the first online device. For output examples and known issues, see
[Android properties](recipes/v0.3-properties.md#4-print-json),
[ADB shell](recipes/v0.2-adb-shell.md#5-print-shell-information), and
[Package manager](recipes/v0.4-package-manager.md#3-print-a-package-report).

Package inspection requires no extra dependencies. To try installation, supply a local test
APK; use a disposable test app for uninstalling, clearing data, or changing enabled state.
`make exec_package_info` runs the package report for `com.android.settings`.

## 5. Run tests

Unit tests use sample responses in place of ADB calls. They do not require a device:

```bash
PYTHONPATH=src poetry run pytest tests/unit
PYTHONPATH=src poetry run pytest tests/unit/test_shell.py -v
```

Device integration tests invoke local ADB. Most use the shared fixture and
require `ANDROID_SERIAL` to select an online `emulator-*` device.

```bash
export ANDROID_SERIAL=emulator-5554
PYTHONPATH=src poetry run pytest tests/integration -m "integration and not destructive"
PYTHONPATH=src poetry run pytest tests/integration/test_shell.py -m integration -v
```

The startup regression CLI and its offline integration tests work with saved
artifacts and require only the project Python environment. Run the offline check
from the repository root, where the CLI can find the shipped policy.

```bash
PYTHONPATH=src poetry run pytest tests/integration/test_startup_regression.py -v
```

See [Startup regression analysis](recipes/v0.5.6-startup-regression-analysis.md) for inputs and report options.

Package lifecycle integration tests also require a valid APK with package name
`com.example.androidcookbook.fixture` at `tests/fixtures/test-app/cookbook-test-app.apk`.
Build it with `./scripts/build-test-apk.sh` before running the device tests. Building
requires JDK 17, the checked-in Gradle 9.3.1 Wrapper, Android SDK Platform 36, and
Build Tools 36.0.0.
Follow [Build the test APK](recipes/v0.4.2-test-apk-fixture.md#build-the-test-apk)
for Java and SDK configuration.
Use an emulator or device running API 31 or later.

The destructive suite includes package lifecycle, Activity, startup benchmark,
and full display tests. Use only one dedicated emulator and run sequentially.
The state machine selects the first online device even when you set `ANDROID_SERIAL`.

Shared fixtures skip for an unset, non-emulator, or unavailable serial. They fail if the
fixture package is already installed. Remove any manual installation of the disposable fixture before running the suite.

```bash
make cleanup_apk
make test_destructive
```

Activity tests require the current v0.5.8 fixture APK. Its lifecycle marker remains
`android-cookbook-v0.5.1`; state logs retain `android-cookbook-v0.5.2` and now include `pid`.
After changing the Java source,
run `./scripts/build-test-apk.sh` to refresh the APK that pytest installs; `installDebug`
alone does not update that artifact. Run lifecycle tests sequentially, with the emulator
unlocked and no other automation changing the foreground Activity or clearing Logcat.
These tests clear the shared Logcat buffer during setup. See the
[Activity lifecycle recipe](recipes/v0.5.1-activity-lifecycle.md) for log format and timeout diagnostics.

Activity recreation tests also need an emulator where rotation 0 produces portrait and
rotation 1 produces landscape. They capture both system rotation settings and attempt
to restore them during teardown. After launch, tests lock the running Activity to portrait
with `wm user-rotation lock 0` and wait for its portrait event before modifying state.
Setting rotation before launch alone did not reliably establish that baseline. See
[rotation root cause and solution](recipes/v0.5.2-activity-recreation.md#v053-rotation-fix-root-cause-and-solution).

Process recovery tests require state logs ending in `pid=<number>`. A stale APK without
that field produces events the process parser cannot accept. Rebuild the APK rather than
increasing the wait timeout. Tests skip if `am kill` does not terminate the background
process within 10 seconds; such a skip does not satisfy the commit checklist. See
[Process death and state recovery](recipes/v0.5.3-process-death-recovery.md).

Launch diagnostics reuse the lifecycle UUID, state events, graceful finish extra, and
`report` action. No new log marker is required for v0.5.4. They force-stop for cold
setup, finish the Activity for warm setup, and press Home for hot setup. Warm and hot
tests skip if their process-survival preconditions are unavailable; a skip is incomplete
commit verification. See [Activity launch diagnostics](recipes/v0.5.4-activity-launch-diagnostics.md)
for commands and current validation limitations.

To run the startup benchmark, install the v0.5.8 fixture APK on
an unlocked, dedicated emulator. The benchmark uses the existing Python and
ADB setup. It clears shared Logcat and leaves the fixture installed after the
run. Use `make cleanup_apk` with the same `ANDROID_SERIAL` before running the
integration suite. See the [startup performance recipe](recipes/v0.5.5-startup-performance-analysis.md#run-the-benchmark)
for the installation command and CLI options.

Test teardown attempts force-stop and uninstallation, reporting cleanup failures. See the
[lifecycle recipe](recipes/v0.4.1-package-lifecycle.md) for commands and cleanup behavior.

The state machine unit test uses Hypothesis with an in-memory fake (`100` examples,
up to `30` steps) and needs no APK or device. Hypothesis is installed by `poetry install`.
The integration state machine uses `3` examples with up to `5` steps and conditionally
skips if the APK is missing or empty, before checking for an online device. Supply a
valid APK and device to enable it; no skip decorator needs to be removed for that test.
See the [state machine recipe](recipes/v0.4.1-package-lifecycle.md#6-test-the-package-lifecycle-as-a-state-machine)
for commands and cleanup behavior.

To exclude tests marked destructive:

```bash
PYTHONPATH=src poetry run pytest tests/integration -m "integration and not destructive"
```

Use the markers in `pytest.ini` to select tests by scope and device access.

| Marker | What it selects |
| --- | --- |
| `unit` | Python tests that run on the host |
| `integration` | Tests across components, including offline regression CLI tests |
| `requires_android` | Tests that need a live Android connection |
| `destructive` | Tests that modify device or app state |

`make test_host` excludes `requires_android`. The default `make test` excludes
`destructive` and still runs read-only Android tests. An explicit pytest `-m`
replaces the default filter. For example, `-m integration` includes destructive
tests. See the [Make targets](../README.md#before-committing) for other selections.

For [full display diagnostics](recipes/v0.5.7-full-display-diagnostics.md),
use a dedicated, unlocked emulator with hardware acceleration. Build the v0.5.8
APK and install it for manual CLI runs. Integration tests install it themselves.
The CLI clears shared Logcat, so run one experiment at a time.

### Android Macrobenchmark

Use the fixture build tools above and one unlocked API 31+ device. The Gradle
wrapper resolves Kotlin, AndroidX Macrobenchmark 1.4.1, and UI Automator.
Set `ANDROID_SERIAL` to the only online serial. Make defaults to `emulator-5554`.
Run `make run_macrobenchmark` for a dry run. See the
[Macrobenchmark recipe](recipes/v0.5.8-android-macrobenchmark.md) for the
manifest check and measured runs. The Python report needs only a saved
AndroidX JSON file and the host environment.

## 6. Verify before committing

Before every commit, rebuild the APK and run the complete unit and integration suites.
Leave only the dedicated test emulator online because the lifecycle state machine
selects the first online device. Keep it unlocked, remove any existing
fixture installation as described above, and run sequentially without other automation.

```bash
./scripts/build-test-apk.sh
export ANDROID_SERIAL=emulator-5554
adb devices -l
adb -s "$ANDROID_SERIAL" get-state
make test_all
git diff --check
```

Require all tests to pass with no failures, errors, skips, or deselected tests. A missing
APK or device that causes skips must be fixed before committing. Confirm cleanup
removes the fixture package. See the
[commit checklist](../CommitManual.md#run-the-full-integration-suite) for the complete procedure.

## Optional development checks

```bash
poetry run pre-commit install
poetry run pre-commit run --all-files
```

The Java hook requires JDK 17 on `PATH`. The hook runs
[`scripts/format_java.py`](../scripts/format_java.py). On first use it downloads
`google-java-format` 1.22.0 from Maven Central and verifies its SHA-256
checksum. It caches the JAR under `$XDG_CACHE_HOME/android-cookbook`
(default `~/.cache/android-cookbook`). Run
`poetry run pre-commit run google-java-format --all-files` to apply AOSP
formatting without reflowing long strings. Review and stage any changes before
retrying the commit. The script verifies the cached JAR on each run. If the
checksum fails, remove the file identified in the error and rerun the hook.
