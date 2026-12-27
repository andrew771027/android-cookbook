package com.example.androidcookbook.macrobenchmark

import androidx.benchmark.macro.BaselineProfileMode
import androidx.benchmark.macro.CompilationMode
import androidx.benchmark.macro.StartupMode
import androidx.benchmark.macro.StartupTimingMetric
import androidx.benchmark.macro.junit4.MacrobenchmarkRule

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.filters.LargeTest

import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith


@LargetTest
@RuleWith(AndroidJUnit4::class)
class StartupBenchmark {

    companion object {

        private const val TARGET_PACKAGE = "com.example.androidcookbook.fixture"

        private const val ITERATIONS = 10
    }

    @get:Rule
    val benchmarkRule = MacrobenchmarkRule()

    // Expreiment A: Startup State

    @Test
    fun coldFull() = startup(
        StartupMode.COLD,
        CompilationMode.Full(),
    )

    @Test
    fun warmFull() = startup(
        StartupMode.WARM,
        CompilationMode.Full(),
    )

    @Test
    fun hotFull() = startup(
        StartupMode.HOT,
        CompilationMode.Full(),
    )

    // Experiment B: Compilation State

    @Test
    fun coldNone() = startup(
        StartupMode.COLD,
        CompilationMode.None(),
    )

    @Test
    fun coldPartial() = startup(
        StartupMode.COLD,
        CompilationMode.Partial(
            baselineProfileMode = BaselineProfileMode.Disable,
            warmupIterations = 3,
        )
    )

    private fun startup(
        startupMode: StartupMode,
        compilationMode: CompilationMode
    ){

        benchmarkRule.measureRepeated(

            packageName = TARGET_PACKAGE,

            metrics = listOf(StartupTimingMetric()),

            compilationMode = compilationMode,

            startupMode = startupMode,

            iterations = ITERATIONS,

            setupBlock = {
                pressHome()
            }
        ) {

            startActivityAndWait()

        }
    }
}
