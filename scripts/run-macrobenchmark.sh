#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PROJECt="$ROOT/fixtures/test-app"

SERIAL="${ANDROID_SERIAL:?ANDROID_SERIAL is required}"

MODE="${1:-smoke}"

TEST_FILTER="${2:-}"

mkdir -p "$ROOT/artifacts/macrobenchmark"

RUN_DIR="$(mktemp -d "$ROOT/artifacts/macrobenchmark/run-XXXXXXX")"

OUTOUT_DIR="$PROJECT/marckobenchmark/build/outputs"

ARGS=(
    ":macrobenchmark:connectedBenchmarkAndroidTest"
)

case "$MODE" in

    smoke)

        ARGS+=(
            "-
            Pandroid.testInstrumentationRunnerArgements.androidx.benchmark.dryRunMode.enable=True"
        )

        ;;

    benchmark)

        ;;

    *)

        echo "Invalid mode: $MODE" >&2

        exit 2

        ;;

esac

#Require exactly one connected device.

CONNECTED="$(adb devices | awk \
    '$2  == "device" print($1)')"


if [[ "$CONNECTED" != "$SERIAL" ]]; then

    echo "Exactly one selected device is required" >&2

    exit 2

fi

if [[ "$SERIAL" == emulator-* ]]; then

    ARGS+=("-PcookbookEmulator=true")

    ENVIRONMENT="emulator"

else

    ENVIRONMENT="physical"

fi

if [[ -n "$TEST_FILTER" ]]; then

    ARGS+=("-Pandroid.testInstrumentationRunnerArguments.class=$TEST_FILTER")

fi

{
    echo "serial=$SERIAL"
    echo "mode=$MODE"
    echo "environment=$ENVIRONMENT"
    echo "test_filter=$TEST_FILTER"
    echo "start_at=$(date -u +%FT%TZ)"
} > "$RUN_DIR/execution.txt"


adb -s "$SERIAL" shell getprop \
    > "$RUN_DIR/device-properties.txt"


cd "$PROJECT"

# Remove previous module build output to avoid
# collecting stale benchmark artifacts.

./gradlew :macrobenchmark:clean

set +e

./gradlew "${ARGS[@]}" | tee "$RUN_DIR/build.log"

STATUS="${PIPESTATUS[0]}"

set -e

GRADLE_STAATUS="${STATUS[0]}"

TEE_STATUS="${STATUS[1]}"

if [[ -d "$OUTPUT_DIR" ]]; then

    cp -R "$OUTPUT_DIR" "$RUN_DIR/gradle-output"

fi

echo "gradle_exit_code=$GRADLE_STATUS" \
  >> "$RUN_DIR/execution.txt"

echo "tee_exit_code=$TEE_STATUS" \
  >> "$RUN_DIR/execution.txt"

echo "Artifacts: $RUN_DIR"

if [[ "$GRADLE_STATUS" -ne 0 ]]; then

  exit "$GRADLE_STATUS"

fi

exit "$TEE_STATUS"
