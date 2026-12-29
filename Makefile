ANDROID_SERIAL ?= emulator-5554
export ANDROID_SERIAL

# 基準快照目錄。第一次建立時會複製 summary.json、environment.json 和 samples.csv。
STARTUP_BASELINE ?= benchmarks/baselines/macos-intel-api36/reference-v1/cold
# 選填。指定參考版 APK，會在第一輪量測前安裝到模擬器。
STARTUP_REFERENCE_APK ?=
# 選填。留空時，以候選量測的產物目錄名稱產生報告檔名。
STARTUP_REGRESSION_OUTPUT ?=

# 參考版與候選版共用同一組冷啟動量測參數。
startup_benchmark = PYTHONPATH=src poetry run python3 examples/startup_benchmark.py \
	--serial "$(ANDROID_SERIAL)" \
	--type cold \
	--iterations 30 \
	--warmup 3 \
	--interval 1

.PHONY: \
	exec_device_info \
	exec_package_info \
	cleanup_apk \
	init_android_serial \
	build_apk \
	test \
	test_unit \
	test_host \
	test_integration \
	test_host_integration \
	test_android \
	test_destructive \
	test_all_integration \
	test_all \
	run_startup_benchmark \
	run_startup_regression \
	run_macrobenchmark

exec_device_info:
	@PYTHONPATH=src poetry run python3 -m android_cookbook.device_info

exec_package_info:
	@PYTHONPATH=src poetry run python3 -m android_cookbook.package_info --package com.android.settings

cleanup_apk:
	@packages=$$(adb -s "$(ANDROID_SERIAL)" shell pm list packages com.example.androidcookbook.fixture) || exit $$?; \
	if printf '%s\n' "$$packages" | tr -d '\r' | grep -qx 'package:com.example.androidcookbook.fixture'; then \
		adb -s "$(ANDROID_SERIAL)" uninstall com.example.androidcookbook.fixture; \
	else \
		echo "Fixture is already absent from $(ANDROID_SERIAL)."; \
	fi

build_apk:
	bash ./scripts/build-test-apk.sh

init_android_serial:
	@echo "ANDROID_SERIAL=$$ANDROID_SERIAL"

pytest_cmd = PYTHONPATH=src poetry run pytest -v -rs

# 預設沿用 pytest.ini 的篩選條件。
test:
	@$(pytest_cmd)

test_unit:
	@$(pytest_cmd) -m "unit"

test_host:
	@$(pytest_cmd) -m "not requires_android"

test_integration:
	@$(pytest_cmd) -m "integration and not destructive"

test_host_integration:
	@$(pytest_cmd) -m "integration and not requires_android"

test_android:
	@$(pytest_cmd) -m "requires_android and not destructive"

# 以下目標會修改 Android 裝置或 App 狀態。
test_destructive:
	@$(pytest_cmd) -m "destructive"

test_all_integration:
	@$(pytest_cmd) -m "integration"

test_all:
	@$(pytest_cmd) -m ""

run_startup_benchmark:
	@$(startup_benchmark)

run_macrobenchmark:
	bash ./scripts/run-macrobenchmark.sh

# 先確認參考 Activity 可啟動，再量測並補齊缺少的基準檔。
# 若參考 Activity 不存在，需有完整的既有基準才能繼續。
# 確定基準後才建置並安裝候選 APK，以免覆蓋模擬器上的參考版。
# run_benchmark 從 CLI 的 Artifacts 輸出取得這次量測的目錄，
# 並把完整摘要寫到 stderr，讓呼叫端只擷取目錄路徑。
run_startup_regression:
	@set -e; \
	run_benchmark() { \
		status=0; \
		output=$$($(startup_benchmark)) || status=$$?; \
		printf '%s\n' "$$output" >&2; \
		[ "$$status" -eq 0 ] || return "$$status"; \
		directory=$$(printf '%s\n' "$$output" | sed -n 's/^Artifacts: //p'); \
		if [ -z "$$directory" ] || [ ! -d "$$directory" ]; then \
			echo "Startup benchmark did not produce an artifact directory." >&2; \
			return 1; \
		fi; \
		printf '%s\n' "$$directory"; \
	}; \
	report="$(STARTUP_REGRESSION_OUTPUT)"; \
	if [ -n "$$report" ] && [ -e "$$report" ]; then \
		echo "Report already exists: $$report. Set STARTUP_REGRESSION_OUTPUT to a new path." >&2; \
		exit 1; \
	fi; \
	case "$(ANDROID_SERIAL)" in \
		emulator-*) ;; \
		*) echo "Use a dedicated Android Emulator." >&2; exit 1 ;; \
	esac; \
	if [ -n "$(STARTUP_REFERENCE_APK)" ]; then \
		adb -s "$(ANDROID_SERIAL)" install -r -t "$(STARTUP_REFERENCE_APK)"; \
	fi; \
	activity=com.example.androidcookbook.fixture/.MainActivity; \
	resolved=$$(adb -s "$(ANDROID_SERIAL)" shell cmd package resolve-activity --brief -n "$$activity"); \
	if printf '%s\n' "$$resolved" | tr -d '\r' | grep -Fxq "$$activity"; then \
		reference=$$(run_benchmark); \
		mkdir -p "$(STARTUP_BASELINE)"; \
		for file in summary.json environment.json samples.csv; do \
			if [ ! -e "$(STARTUP_BASELINE)/$$file" ]; then \
				cp -n "$$reference/$$file" "$(STARTUP_BASELINE)/$$file"; \
			fi; \
		done; \
	elif [ -f "$(STARTUP_BASELINE)/summary.json" ] && \
	     [ -f "$(STARTUP_BASELINE)/environment.json" ] && \
	     [ -f "$(STARTUP_BASELINE)/samples.csv" ]; then \
		echo "Reference activity unavailable. Using existing baseline at $(STARTUP_BASELINE)."; \
	else \
		echo "Reference activity unavailable and baseline incomplete. Set STARTUP_REFERENCE_APK to the reference APK." >&2; \
		exit 1; \
	fi; \
	bash ./scripts/build-test-apk.sh; \
	adb -s "$(ANDROID_SERIAL)" install -r -t tests/fixtures/test-app/cookbook-test-app.apk; \
	candidate=$$(run_benchmark); \
	report=$${report:-artifacts/regression/cold-comparison-$${candidate##*/}.json}; \
	PYTHONPATH=src poetry run python3 examples/startup_regression.py \
		--baseline "$(STARTUP_BASELINE)" \
		--candidate "$$candidate" \
		--policy benchmarks/policies/startup_thresholds.json \
		--output "$$report"
