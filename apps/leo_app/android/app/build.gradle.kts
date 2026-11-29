plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// BEGIN LEO RELEASE SIGNING CONFIG
// Production signing is supplied only to trusted main-branch CI and the
// production Release workflow. Other qualification builds remain unsigned.
val releaseKeystorePath = System.getenv("LEO_ANDROID_KEYSTORE_PATH")
val releaseStorePassword = System.getenv("LEO_ANDROID_STORE_PASSWORD")
val releaseKeyAlias = System.getenv("LEO_ANDROID_KEY_ALIAS")
val releaseKeyPassword = System.getenv("LEO_ANDROID_KEY_PASSWORD")
val releaseSigningValues = listOf(
    releaseKeystorePath,
    releaseStorePassword,
    releaseKeyAlias,
    releaseKeyPassword,
)
val hasAnyReleaseSigningValue = releaseSigningValues.any { !it.isNullOrBlank() }
val hasCompleteReleaseSigning = releaseSigningValues.all { !it.isNullOrBlank() }
if (hasAnyReleaseSigningValue && !hasCompleteReleaseSigning) {
    throw GradleException("Android release signing is partially configured. Set all LEO_ANDROID_* signing variables.")
}
if (hasCompleteReleaseSigning && !file(releaseKeystorePath!!).isFile) {
    throw GradleException("Android release keystore was not found at LEO_ANDROID_KEYSTORE_PATH.")
}
// END LEO RELEASE SIGNING CONFIG

android {
    packaging {
        jniLibs {
            // Prevent transitive AARs (for example package:jni) from marking
            // this ARM64-only app as compatible with unsupported 32-bit/x86 ABIs.
            excludes += setOf(
                "**/armeabi/**",
                "**/armeabi-v7a/**",
                "**/mips/**",
                "**/mips64/**",
                "**/x86/**",
                "**/x86_64/**",
            )
        }
    }

    namespace = "ai.leo.app"
    compileSdk = 36
    ndkVersion = "30.0.16248370"

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = "ai.leo.app"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = 28
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName

        // This CI artifact is an ARM64-only qualification build. Filter every
        // transitive AAR/JNI dependency as well as Flutter's own engine libs.
        ndk {
            abiFilters += "arm64-v8a"
        }
    }

    signingConfigs {
        if (hasCompleteReleaseSigning) {
            create("release") {
                storeFile = file(releaseKeystorePath!!)
                storePassword = releaseStorePassword!!
                keyAlias = releaseKeyAlias!!
                keyPassword = releaseKeyPassword!!
            }
        }
    }

    buildTypes {
        release {
            // No debug-key fallback. Without trusted production credentials this
            // remains an unsigned Release build for qualification only.
            if (hasCompleteReleaseSigning) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }
}

// BEGIN LEO DISABLE DEBUG VARIANT
// Leo has moved past Debug distribution: do not create Android Debug variants.
// Flutter/Rust tests remain independent; Android qualification and distribution use Release only.
androidComponents {
    beforeVariants(selector().all()) { variant ->
        if (variant.buildType == "debug") {
            variant.enable = false
        }
    }
}
// END LEO DISABLE DEBUG VARIANT

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
