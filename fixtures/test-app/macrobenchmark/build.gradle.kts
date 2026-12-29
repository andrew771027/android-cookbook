
plugins {
    id("com.android.test")
    id("org.jetbrains.kotlin.android")
}

android {

    namespace =
        "com.example.androidcookbook.macrobenchmark"

    compileSdk = 36

    defaultConfig {

        minSdk = 31
        targetSdk = 36

        testInstrumentationRunner =
            "androidx.test.runner.AndroidJUnitRunner"

        // Explicit opt-in for emulator experiments.
        if (
            project.findProperty("cookbookEmulator")
                ?.toString() == "true"
        ) {
            testInstrumentationRunnerArguments[
                "androidx.benchmark.suppressErrors"
            ] = "EMULATOR"
        }
    }

    buildTypes {

        create("benchmark") {

            isDebuggable = true

            signingConfig =
                signingConfigs.getByName("debug")

            matchingFallbacks += listOf("release")
        }
    }

    targetProjectPath = ":app"

    experimentalProperties[
        "android.experimental.self-instrumenting"
    ] = true

    compileOptions {

        sourceCompatibility = JavaVersion.VERSION_17

        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}

androidComponents {

    beforeVariants(selector().all()) { variant ->

        variant.enable =
            variant.buildType == "benchmark"
    }
}

dependencies {

    implementation(
        "androidx.benchmark:benchmark-macro-junit4:1.4.1"
    )

    implementation(
        "androidx.test.ext:junit:1.2.1"
    )

    implementation(
        "androidx.test:runner:1.6.2"
    )

    implementation(
        "androidx.test.uiautomator:uiautomator:2.3.0"
    )
}
