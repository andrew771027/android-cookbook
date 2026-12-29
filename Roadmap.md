# Roadmap

Android Cookbook starts with ADB commands and Python wrappers, then builds toward device
inspection, testing, and automation.

## Available recipes

| Recipe | What you can learn |
| --- | --- |
| [v0.1: ADB basics](docs/recipes/v0.1-adb-basics.md) | Discover devices and read a property |
| [v0.2: ADB shell](docs/recipes/v0.2-adb-shell.md) | Run shell commands and inspect their output |
| [v0.3: Android properties](docs/recipes/v0.3-properties.md) | Parse properties and collect device information |
| [v0.4: Package manager](docs/recipes/v0.4-package-manager.md) | Discover packages, inspect APK paths, and manage test apps |
| [v0.4.1: Package lifecycle](docs/recipes/v0.4.1-package-lifecycle.md) | Combine package operations and use fixtures for device setup and cleanup |
| [v0.4.2: Test APK fixture](docs/recipes/v0.4.2-test-apk-fixture.md) | Set up Android build tools, build a disposable APK, and validate it on an emulator |
| [v0.5.0: Activity Manager](docs/recipes/v0.5.0-activity-manager.md) | Launch an Activity, inspect its process, force-stop, restart, and collect diagnostics |
| [v0.5.1: Activity lifecycle](docs/recipes/v0.5.1-activity-lifecycle.md) | Observe callbacks through Logcat and verify launch, Home, return, and graceful finish for one Activity instance |
| [v0.5.2: Activity recreation](docs/recipes/v0.5.2-activity-recreation.md) | Rotate the emulator, correlate Activity instances, and verify saved counter restoration |
| [v0.5.3: Process death and state recovery](docs/recipes/v0.5.3-process-death-recovery.md) | Correlate PID and Activity identity, restore a saved task after background process death, and fix rotation setup |
| [v0.5.4: Activity launch diagnostics](docs/recipes/v0.5.4-activity-launch-diagnostics.md) | Compare PID, Activity identity, and lifecycle events for cold, warm, and hot launches; parse optional launch timings |
| [v0.5.5: Startup performance analysis](docs/recipes/v0.5.5-startup-performance-analysis.md) | Repeat cold, warm, and hot launches, summarize timings, and export experiment artifacts |
| [v0.5.6: Startup regression analysis](docs/recipes/v0.5.6-startup-regression-analysis.md) | Compare compatible baseline and candidate artifacts offline and report threshold decisions |
| [v0.5.7: Full display diagnostics](docs/recipes/v0.5.7-full-display-diagnostics.md) | Compare initial display with app readiness using framework logs |
| [v0.5.8: Android Macrobenchmark](docs/recipes/v0.5.8-android-macrobenchmark.md) | Compare startup and compilation modes and validate AndroidX timing samples offline |

Recipe numbers describe the learning sequence. The package version in `pyproject.toml`
is currently `0.5.8`.

## Planned topics

| Topic | Commands and concepts |
| --- | --- |
| File system | `/data`, `/sdcard`, and permissions |
| Android services | Inspect service state with `dumpsys` |
| Logcat streaming | Extend the v0.5.1 buffer snapshots with streaming and process filters |
| System configuration | Read and change settings with `settings` and `svc` |
| File transfer | Copy files with `adb push` and `adb pull` |
| Fastboot | Understand the bootloader and fastboot commands |

## Longer-term direction

- **v1.x:** Android system inspection
- **v2.x:** Android test recipes
- **v3.x:** Device validation recipes
- **v4.x:** Automation and continuous integration
