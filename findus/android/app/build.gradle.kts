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

// Versionsnummer: auf GitHub die Laufnummer (+100), damit jede neue App die alte ersetzen darf.
val versionNr: Int = providers.environmentVariable("FINDUS_VERSION_CODE").orNull?.toIntOrNull()?.plus(100) ?: 2

// Fester Signierschlüssel (PKCS12, Alias "findus"). Auf GitHub aus den Secrets FINDUS_KEYSTORE_B64 und
// FINDUS_KEYSTORE_PASSWORT (siehe .github/workflows/pruefen.yml), lokal über ~/.gradle/gradle.properties:
// findusKeystore=C:/…/findus-app.p12 und findusKeystorePasswort=… – der Schlüssel liegt NIE im Repo.
val keystore: String? = (providers.environmentVariable("FINDUS_KEYSTORE").orNull
    ?: providers.gradleProperty("findusKeystore").orNull)?.takeIf { it.isNotBlank() && file(it).exists() }
val keystorePasswort: String = providers.environmentVariable("FINDUS_KEYSTORE_PASSWORT").orNull
    ?: providers.gradleProperty("findusKeystorePasswort").orNull ?: ""

android {
    namespace = "de.findus.scan"
    compileSdk = 35
    defaultConfig {
        applicationId = "de.findus.scan"
        minSdk = 26
        targetSdk = 35
        versionCode = versionNr
        versionName = "0.3.$versionNr"
        buildConfigField("String", "STANDARD_URL", "\"$findusUrl\"")
    }
    buildFeatures { buildConfig = true }
    signingConfigs {
        if (keystore != null) create("findus") {
            storeFile = file(keystore)
            storeType = "pkcs12"
            storePassword = keystorePasswort
            keyAlias = "findus"
            keyPassword = keystorePasswort
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            // Ohne festen Schlüssel: Testschlüssel – dann ist kein Update über die alte App möglich.
            signingConfig = signingConfigs.findByName("findus") ?: signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    // QR-Scanner mit Kamera, ohne Internet und ohne Google-Dienste (Rüstkisten, Fächer, Maschinen, Vorrichtungen)
    implementation("com.journeyapps:zxing-android-embedded:4.3.0")
    // FileProvider: Kamera-App schreibt das Rüstfoto in den Cache dieser App (nicht in die Galerie)
    implementation("androidx.core:core:1.13.1")
}
