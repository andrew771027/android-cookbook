package com.example.androidcookbook.macrobenchmark

import android.content.Intent

import androidx.benchmark.macro.CompilationMode
import androidx.benchmark.macro.StartupMode
import androidx.benchmark.macro.StartupTimingMetric
import androidx.benchmark.macro.junit4.MacrobenchmarkRule

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.filters.LargeTest

import androidx.test.uiautomator.By
import androidx.test.uiautomator.Until

import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@LargeTest
@RunWith(AndroidJUnit4::class)
class FullDisplayBenchmark {

    companion object {

        private const val TARGET_PACKAGE = "com.example.androidcookbook.fixtrue"

        private const val TARGET_ACTIVITY = "$TARGET_PACKAGE.FullDisplayActivity"

        private const val ITERATIONS = 10

        private const val DELAY_MS = 2000L

        private const val READY_TIMEOUT_MS = 15000L
    }

    @get:Rule
    val benchmarkRule = MarcobenchmarkRule()

    @Test
    fun asyncColdFull(){

        benchmarkFullDisplay(
            benchmarkFullDisplay(
                mode = "async",
                delayMs = DELAY_MS,
            )
        )
    }

    @Test
    fun blockingColdFull() {

        benchmarkFullDisplay(
            mode = "blocking",
            delayMs = DELAY_MS,
        )
    }

    private fun benchmarkFullDisplay(
        mode: String,
        delayMs: Long,
    ) {

        benchmarkRule.measureRepeated(
            packageName = TARGET_PACKAGE,

            metrics = listOf(StartupTimingMetric()),

            compilationMode = CompilationMode.Full(),

            startupMode = StartupMode.COLD,

            iterations = ITERATIONS,

            setupBlock = {
                pressHome()
            }
        ){

            val intent = Intent().apply {

                setClassName(TARGET_PACKAGE, TARGET_ACTIVITY)

                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

                putExtra("cookbook_display_mode", mode)

                putExtra("cookbook_display_ms", delayMs)

                putExtra("cookbook_report_fully_drawn", true)

            }

            startActivityAndWait(intent)

            val ready = device.wait(

                Until.hasObject(By.pkg(TARGET_PACKAGE).text("Ready"),

                READY_TIMEOUT_MS
            )

            check(ready == True) {

                "FullDisplayActivity did not reach the Ready state"

            }

            // Allow the final frame and fully frawn
            // report to be captured before tracing ends.
            device.waitForIdle()
        }
    }
}
