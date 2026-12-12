plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Standard-Adresse von FINDUS, wenn in der App (⚙) noch nichts eingetragen ist.
// Kommt NICHT aus dem Code: GitHub-Variable FINDUS_URL (Repo → Settings → Secrets and variables → Actions → Variables)
// oder lokal in ~/.gradle/gradle.properties: findusUrl=http://…  – sonst der Prototyp auf claude.ai.
val findusUrl: String = (providers.environmentVariable("FINDUS_URL").orNull?.takeIf { it.isNotBlank() }
    ?: providers.gradleProperty("findusUrl").orNull?.takeIf { it.isNotBlank() }
    ?: "https://claude.ai/artifact/QFz1Ng3e8D8jchWt4YhKWe").trim().replace("\\", "").replace("\"", "")

android {
    namespace = "de.findus.scan"
    compileSdk = 35
    defaultConfig {
        applicationId = "de.findus.scan"
        minSdk = 26
        targetSdk = 35
        versionCode = 2
        versionName = "0.2"
        buildConfigField("String", "STANDARD_URL", "\"$findusUrl\"")
    }
    buildFeatures { buildConfig = true }
    buildTypes {
        release { isMinifyEnabled = false }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}
