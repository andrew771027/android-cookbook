plugins {
    id("com.android.application") version "8.13.2"
}

android {
    namespace = "com.example.androidcookbook.fixture"

    compileSdk = 36

    defaultConfig {
        applicationId = "com.example.androidcookbook.fixture"

        minSdk = 31

        targetSdk = 36

        versionCode = 7

        versionName = "0.5.8"

    }

    buildTypes {

        create("benchmark") {

            initWith(getByName("release"))

            signingConfig =
                signingConfigs.getByName("debug")

            isDebuggable = false

            matchingFallbacks += listOf("release")
        }
    }
}

dependencies {
    implementation(
        "androidx.profileinstaller:profileinstaller:1.4.1"
    )
}
