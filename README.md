# Android Cookbook

Learn to inspect Android devices with Android Debug Bridge (ADB) and Python. This project
covers device discovery, shell commands, system properties, package management,
Activity Manager operations, Activity lifecycle observation, and rotation-driven Activity
recreation, background process death, saved state recovery, and cold, warm, and hot
launch diagnostics. You can repeat startup scenarios, export timing artifacts, and
compare them offline against an approved baseline. You can also
measure how long the app takes to show its first frame and report ready content.

## Before you begin

Install Python 3.14 or later and Poetry 2.x for host tests. Device commands
also require Android SDK Platform Tools and a connected device.
See [Set up your environment](docs/environment.md) for instructions.

The Java formatter and fixture build use JDK 17. The build also uses the
checked-in Gradle 9.3.1 wrapper, Android SDK Platform 36, and Build Tools 36.0.0.
Follow [Build the test APK](docs/recipes/v0.4.2-test-apk-fixture.md#build-the-test-apk)
for Gradle installation, the macOS Homebrew workaround, SDK setup, and build commands.

The shell examples use Bash or Zsh. Run project commands from the repository root.

## Get started

Install dependencies and run the unit tests:

```bash
poetry install
PYTHONPATH=src poetry run pytest tests/unit
```

Check that your device appears with the state `device`:

```bash
adb devices -l
```

Print its model, Android version, SDK level, and build properties as JSON:

```bash
PYTHONPATH=src poetry run python -m android_cookbook.device_info
# Equivalent Makefile target
make exec_device_info
```

This target sets `PYTHONPATH=src` and runs `android_cookbook.device_info` with Poetry's
`python3`. Install dependencies with `poetry install` and connect an online device first.

The command selects the first online device. For the output fields and examples, see
[Read Android properties](docs/recipes/v0.3-properties.md).

To inspect the shell user, kernel, and root directory, run:

```bash
PYTHONPATH=src poetry run python -m android_cookbook.shell_info
```

**Known issue:** The shell command's `cwd` field currently repeats the kernel information.
See [Shell output](docs/recipes/v0.2-adb-shell.md#5-print-shell-information) for details.

Inspect an installed package and its APK paths as JSON:

```bash
PYTHONPATH=src poetry run python -m android_cookbook.package_info --package com.android.settings
# Equivalent Makefile target
make exec_package_info
```

The command requires `--package` and selects the first online device. See
[Package manager](docs/recipes/v0.4-package-manager.md) for example output and app management helpers.

## Measure startup performance

On a dedicated emulator, build and install the fixture APK before running the
benchmark. See the [startup performance recipe](docs/recipes/v0.5.5-startup-performance-analysis.md) for setup and verification.

```bash
make run_startup_benchmark ANDROID_SERIAL=emulator-5554
```

This target runs 3 warm-up launches and 30 measured cold launches, then writes
CSV samples, JSON summaries and environment metadata, and raw output under
`artifacts/startup/`. The recipe shows how to select warm or hot launches.

## Compare startup benchmarks

Use v0.5.6 to compare saved baseline and candidate experiments without an emulator.
From the repository root, substitute your experiment directories and use a new report path.

```bash
PYTHONPATH=src poetry run python examples/startup_regression.py \
  --baseline benchmarks/baselines/reference-v1/cold \
  --candidate artifacts/startup/candidate-cold \
  --output artifacts/regression/candidate-cold.json
```

The CLI reports changes in median and P95 against the default policy.
See [Startup regression analysis](docs/recipes/v0.5.6-startup-regression-analysis.md) for compatibility
checks, thresholds, and exit codes.

## Measure time to full display

With the v0.5.8 fixture installed on a dedicated emulator, compare the first frame
with the point when the app reports ready content. The CLI force-stops the fixture
and clears shared Logcat before each launch.

```bash
PYTHONPATH=src poetry run python examples/full_display_diagnostics.py \
  --serial emulator-5554 --mode async --delay-ms 1500
```

See [Full display diagnostics](docs/recipes/v0.5.7-full-display-diagnostics.md)
for installation, blocking mode, and how to interpret missing timings.

## Run Android Macrobenchmark (v0.5.8)

With one unlocked API 31+ test device online, run the seven startup and
full display cases in dry-run mode.

```bash
ANDROID_SERIAL=emulator-5554 make run_macrobenchmark
```

See [Android Macrobenchmark](docs/recipes/v0.5.8-android-macrobenchmark.md)
for the target manifest check, measured runs, and offline JSON reports.

## Run tests

```bash
# Unit tests: no device required
PYTHONPATH=src poetry run pytest tests/unit

# Integration tests: excludes destructive tests by default
PYTHONPATH=src poetry run pytest tests/integration

# Default suite: excludes destructive tests
PYTHONPATH=src poetry run pytest
```

Run `make test_host` to reproduce the [CI test job](.github/workflows/ci.yml).
It includes unit tests and offline CLI tests for startup regression and
Macrobenchmark reports. The default
`make test` also runs read-only Android checks.

For device tests, keep only a dedicated emulator (API 31 or later) online.
Device discovery accepts any online device. The package lifecycle state machine
uses the first online device. The other device tests use `ANDROID_SERIAL` and
skip if it does not select an online `emulator-*` device.

```bash
export ANDROID_SERIAL=emulator-5554
make test_android
```

To run tests that change device or app state, rebuild the
[fixture APK](docs/recipes/v0.4.2-test-apk-fixture.md), remove any manual
installation of the disposable package, and run sequentially.

```bash
make build_apk
make cleanup_apk
make test_destructive
```

These tests install and uninstall the fixture, change package and rotation
settings, launch Activities, and clear shared Logcat. The shared setup fails
if the package is already installed. The state machine manages its own cleanup.
See the [fixture overview](tests/fixtures/test-app/README.md#activity-overview)
for the two Activities and their test coverage.

### Before committing

The commands above support day-to-day development. Before every commit, follow the
[commit checklist](CommitManual.md#run-the-full-integration-suite): rebuild the APK,
leave only the dedicated test emulator online, and remove any existing fixture
installation. Keep the emulator unlocked and run tests sequentially.

```bash
./scripts/build-test-apk.sh
export ANDROID_SERIAL=emulator-5554
adb devices -l
adb -s "$ANDROID_SERIAL" get-state
# If the fixture is installed, uninstall it before testing.
adb -s "$ANDROID_SERIAL" shell pm list packages com.example.androidcookbook.fixture
make test_all
git diff --check
```

Both suites must pass completely, with no failures, errors, skipped tests, or deselected
tests. Resolve missing prerequisites and rerun if any tests skip. Confirm the fixture
package is absent after teardown.

Activity recreation tests also change system rotation settings, restore their captured
values during teardown, and verify counter restoration in a new Activity instance. See
[Activity recreation](docs/recipes/v0.5.2-activity-recreation.md).

Process recovery tests background the app, request `am kill`, confirm process absence,
and relaunch the saved task to validate its PID, instance UUID, and restored counter.
See [Process death and state recovery](docs/recipes/v0.5.3-process-death-recovery.md).

Launch diagnostics compare process PID, Activity UUID, and callbacks across cold, warm,
and hot launches. Timing fields remain optional. Warm and hot tests can skip when the
process does not survive setup; these skips do not satisfy the commit checklist. See
[Activity launch diagnostics](docs/recipes/v0.5.4-activity-launch-diagnostics.md), including
polling behavior, test coverage, and diagnostic limitations.

The Makefile exports `ANDROID_SERIAL`, defaulting to `emulator-5554`. Override it with
`make <target> ANDROID_SERIAL=emulator-5556` when using another dedicated emulator.

| Target | Behavior |
| --- | --- |
| `make run_startup_benchmark` | Measure 30 cold launches after 3 warm-up runs on the selected emulator |
| `make run_startup_regression` | Prepare a cold baseline, build and install the candidate, then compare benchmark artifacts |
| `make run_macrobenchmark` | Run the AndroidX Macrobenchmark dry run |
| `make build_apk` | Build and copy the fixture APK |
| `make init_android_serial` | Print the selected serial |
| `make cleanup_apk` | Uninstall the fixture if present; leave an absent package alone |
| `make test` | Use the default pytest.ini filter, which excludes destructive tests |
| `make test_unit` | Run unit tests |
| `make test_host` | Run all tests that can run without Android |
| `make test_integration` | Run non-destructive integration tests |
| `make test_host_integration` | Run integration tests that can run without Android |
| `make test_android` | Run read-only Android tests |
| `make test_destructive` | Run tests that modify Android device or app state |
| `make test_all_integration` | Run all integration tests, including destructive tests |
| `make test_all` | Run all tests, including destructive tests |

Build the fixture APK and prepare a dedicated emulator before running any of the last three targets.

## Find your way around

| Path | Contents |
| --- | --- |
| [`scripts/format_java.py`](scripts/format_java.py) | Verify and run Google Java Format for the Java pre-commit hook |
| `examples/startup_benchmark.py` | Benchmark CLI and cold, warm, and hot scenario setup |
| `src/android_cookbook/startup_performance.py` | Repeated runs, sample classification, and summary aggregation |
| `src/android_cookbook/startup_statistics.py` | Descriptive timing statistics |
| `examples/full_display_diagnostics.py` | Run one cold launch and save logs and display timings |
| `src/android_cookbook/full_display_diagnostics.py` | Parse framework events and classify TTID and TTFD |
| `examples/startup_regression.py` | Compare saved benchmark artifacts and write a JSON report |
| `src/android_cookbook/startup_baseline.py` | Load snapshots and check compatibility |
| `src/android_cookbook/startup_regression.py` | Check sample quality, calculate deltas, and apply thresholds |
| `src/android_cookbook/startup_artifacts.py` | Environment metadata and benchmark artifact export |
| `src/android_cookbook/activity_launch_diagnostics.py` | Launch timing parsing, PID lookup, controlled launch assertions, and Displayed event parsing |
| `src/android_cookbook/adb.py` | ADB execution and device discovery |
| `src/android_cookbook/shell.py` | Shell commands and output handling |
| `src/android_cookbook/process_recovery.py` | PID-aware state parsing, process polling, launcher task recovery, and recovery assertions |
| `src/android_cookbook/activity_recreation.py` | State log parsing, state polling, rotation capture and restoration, and fixture actions |
| `src/android_cookbook/activity_lifecycle.py` | Lifecycle log parsing, ordered event polling, Home/Back key events, and graceful finish |
| `src/android_cookbook/activity_manager.py` | Activity launch, force-stop, exact process lookup, and activity diagnostics |
| `src/android_cookbook/package_manager.py` | Package queries, APK paths, and app management |
| `src/android_cookbook/package_lifecycle.py` | Install, inspect, clear, uninstall, and collect lifecycle results |
| `src/android_cookbook/package_info.py` | Package installation status and APK paths as JSON |
| `src/android_cookbook/properties.py` | Property reads, parsing, and collection |
| `src/android_cookbook/device_info.py` | Device properties as JSON |
| `src/android_cookbook/shell_info.py` | Shell information as JSON |
| `tests/unit/` | Tests using sample responses and an in-memory lifecycle state machine |
| `tests/integration/` | Tests that run commands on a device |
| `tests/fixtures/test-app/` | Generated test APK and fixture requirements |
| `fixtures/test-app/` | Android source and Gradle Wrapper scripts for the test APK |
| `scripts/build-test-apk.sh` | Build the fixture and copy its APK to the integration test path |
| `scripts/health_check.sh` | ADB and emulator environment check |

## Learn more

- [Set up your environment](docs/environment.md)
- [Understand the architecture](docs/architecture.md)
- [v0.1: Run ADB from Python](docs/recipes/v0.1-adb-basics.md)
- [v0.2: Inspect the Android shell](docs/recipes/v0.2-adb-shell.md)
- [v0.3: Read Android properties](docs/recipes/v0.3-properties.md)
- [v0.4: Inspect and manage packages](docs/recipes/v0.4-package-manager.md)
- [v0.4.1: Test the package lifecycle](docs/recipes/v0.4.1-package-lifecycle.md)
- [v0.4.2: Build the test APK](docs/recipes/v0.4.2-test-apk-fixture.md)
- [v0.5.0: Start activities and inspect processes](docs/recipes/v0.5.0-activity-manager.md)
- [v0.5.1: Observe Activity lifecycle callbacks](docs/recipes/v0.5.1-activity-lifecycle.md)
- [v0.5.2: Recreate an Activity and restore state](docs/recipes/v0.5.2-activity-recreation.md)
- [v0.5.3: Recover state after process death](docs/recipes/v0.5.3-process-death-recovery.md)
- [v0.5.4: Diagnose cold, warm, and hot launches](docs/recipes/v0.5.4-activity-launch-diagnostics.md)
- [v0.5.5: Measure Android startup performance](docs/recipes/v0.5.5-startup-performance-analysis.md)
- [v0.5.6: Compare Android startup benchmarks](docs/recipes/v0.5.6-startup-regression-analysis.md)
- [v0.5.7: Measure time to full display](docs/recipes/v0.5.7-full-display-diagnostics.md)
- [v0.5.8: Measure startup with Android Macrobenchmark](docs/recipes/v0.5.8-android-macrobenchmark.md)
- [Roadmap](Roadmap.md)
- [Commit checklist](CommitManual.md)

## Limitations

The JSON commands always use the first online device and have no device-selection option.
Activity lifecycle ADB calls have a 20-second timeout. Launch diagnostics use a
30-second launch timeout and a 10-second PID lookup timeout; other ADB wrappers have no timeout.
Property collection requires an SDK value that Python can convert to an integer. See [Architecture](docs/architecture.md) for error handling and parser behavior.
