#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="${ROOT_DIR}/apps/leo_app"

command -v flutter >/dev/null 2>&1 || { echo "ERROR: Flutter SDK is required." >&2; exit 2; }
cd "${APP_DIR}"
SCAFFOLD_READY=1
for required_file in \
  android/app/build.gradle.kts \
  android/settings.gradle.kts \
  android/gradle.properties \
  android/gradlew \
  android/gradlew.bat \
  android/gradle/wrapper/gradle-wrapper.jar \
  android/gradle/wrapper/gradle-wrapper.properties; do
  if [[ ! -f "${required_file}" ]]; then
    SCAFFOLD_READY=0
    break
  fi
done
if [[ "${SCAFFOLD_READY}" != "1" ]]; then
  # `flutter create` may replace pubspec.lock while adding a missing platform.
  # Preserve the committed dependency resolution across scaffold generation.
  LOCKFILE_BACKUP=""
  LOCKFILE_WAS_PRESENT=0
  if [[ -f "pubspec.lock" ]]; then
    LOCKFILE_WAS_PRESENT=1
    LOCKFILE_BACKUP="$(mktemp)"
    cp -- "pubspec.lock" "${LOCKFILE_BACKUP}"
  fi

  restore_pubspec_lock() {
    local status=$?
    trap - EXIT
    if [[ "${LOCKFILE_WAS_PRESENT}" == "1" ]]; then
      cp -- "${LOCKFILE_BACKUP}" "pubspec.lock"
      if ! cmp -s -- "${LOCKFILE_BACKUP}" "pubspec.lock"; then
        echo "ERROR: Failed to restore the committed pubspec.lock after Android scaffold generation." >&2
        status=1
      fi
    else
      # Do not let a generated placeholder lock masquerade as a resolved lockfile.
      rm -f -- "pubspec.lock"
    fi
    if [[ -n "${LOCKFILE_BACKUP}" ]]; then
      rm -f -- "${LOCKFILE_BACKUP}"
    fi
    return "${status}"
  }

  trap restore_pubspec_lock EXIT
  flutter create --platforms=android --org ai.leo --project-name app --no-pub .
  restore_pubspec_lock
fi
python3 - <<'PY_ANDROID'
from pathlib import Path
import re
path = Path("android/app/build.gradle.kts")
text = path.read_text(encoding="utf-8")
text = text.replace("compileSdk = flutter.compileSdkVersion", "compileSdk = 36")
text = text.replace("minSdk = flutter.minSdkVersion", "minSdk = 28")
text = text.replace('ndkVersion = flutter.ndkVersion', 'ndkVersion = "30.0.16248370"')
path.write_text(text, encoding="utf-8")
if "compileSdk = 36" not in text:
    raise SystemExit("Unable to pin the Android compile SDK to API 36.")
text = re.sub(r'(?m)^\s*namespace\s*=\s*"[^"]+"\s*$', '    namespace = "ai.leo.app"', text)
text = re.sub(r'(?m)^\s*applicationId\s*=\s*"[^"]+"\s*$', '        applicationId = "ai.leo.app"', text)
path.write_text(text, encoding="utf-8")
if 'namespace = "ai.leo.app"' not in text or 'applicationId = "ai.leo.app"' not in text:
    raise SystemExit("Android runner must use the public application ID ai.leo.app.")
if "minSdk = 28" not in text:
    raise SystemExit("Unable to set the Android minimum SDK to API 28.")
if 'ndkVersion = "30.0.16248370"' not in text:
    raise SystemExit("Unable to pin the Android Gradle runner to NDK 30.0.16248370.")

# Reapply signing and Debug-variant policy after any Flutter scaffold generation.
# This removes Flutter template defaults that can sign Release with the debug key.
PY_ANDROID
python3 "${ROOT_DIR}/scripts/configure_android_release_gradle.py" "${APP_DIR}/android/app/build.gradle.kts"
# The Android Debug variant is disabled; discard Flutter template-only Debug manifest files too.
rm -f "${APP_DIR}/android/app/src/debug/AndroidManifest.xml"
rmdir "${APP_DIR}/android/app/src/debug" 2>/dev/null || true
python3 - <<'PY_ANDROID'
from pathlib import Path
import re
gradle_file = Path("android/app/build.gradle.kts")
text = gradle_file.read_text(encoding="utf-8")

# The qualification APK must not inherit 32-bit or emulator ABIs from a
# transitive AAR. Restrict Android packaging explicitly, not only Flutter's
# --target-platform flag.
if 'abiFilters += "arm64-v8a"' not in text:
    default_config = re.search(r"(?m)^(?P<indent>\s*)defaultConfig\s*\{\s*$", text)
    if default_config is None:
        raise SystemExit("Unable to locate defaultConfig to pin the Android ABI filter.")
    indent = default_config.group("indent") + "    "
    abi_block = (
        f"\n{indent}ndk {{\n"
        f"{indent}    abiFilters += \"arm64-v8a\"\n"
        f"{indent}}}\n"
    )
    text = text[:default_config.end()] + abi_block + text[default_config.end():]
# Fail closed if a future Flutter template or plugin setup adds another ABI.
abi_filter_values = re.findall(r"(?m)^\s*abiFilters\s*\+=\s*\"([^\"]+)\"\s*$", text)
if abi_filter_values != ["arm64-v8a"]:
    raise SystemExit("Android runner must package exactly the arm64-v8a ABI.")

# Some transitive AARs package JNI libraries for every ABI even when Flutter
# targets only ARM64. Exclude those directories at the AGP packaging layer.
non_arm64_abis = ("armeabi", "armeabi-v7a", "mips", "mips64", "x86", "x86_64")
required_excludes = tuple(f"**/{abi}/**" for abi in non_arm64_abis)
if "packaging {" not in text:
    android_open = re.search(r"(?m)^android\s*\{\s*$", text)
    if android_open is None:
        raise SystemExit("Unable to locate android block for JNI ABI packaging exclusions.")
    block = (
        "\n    packaging {\n"
        "        jniLibs {\n"
        "            excludes += setOf(\n"
        + "".join(f'                "{pattern}",\n' for pattern in required_excludes)
        + "            )\n        }\n    }\n"
    )
    text = text[:android_open.end()] + block + text[android_open.end():]
else:
    missing = [pattern for pattern in required_excludes if f'"{pattern}"' not in text]
    if missing:
        raise SystemExit("Existing Android packaging block is missing required JNI ABI exclusions: " + ", ".join(missing))
gradle_file.write_text(text, encoding="utf-8")

# This project still has Android modules that apply the Kotlin Gradle Plugin
# and use the legacy AGP DSL. AGP 9 defaults to built-in Kotlin; explicitly
# retain Flutter's temporary compatibility mode until every plugin migrates.
gradle_properties = Path("android/gradle.properties")
if not gradle_properties.is_file():
    raise SystemExit("android/gradle.properties is missing after Flutter runner generation.")
properties_text = gradle_properties.read_text(encoding="utf-8")
for key in ("android.builtInKotlin", "android.newDsl"):
    properties_text = re.sub(rf"(?m)^\s*{re.escape(key)}\s*=.*(?:\n|$)", "", properties_text)
properties_text = properties_text.rstrip() + "\nandroid.builtInKotlin=false\nandroid.newDsl=false\n"
gradle_properties.write_text(properties_text, encoding="utf-8")

# flutter_secure_storage keeps its encryption key in Android Keystore and its
# encrypted payload in app preferences. Restoring those preferences without
# the corresponding Keystore key can make task checkpoints unreadable.
manifest = Path("android/app/src/main/AndroidManifest.xml")
if not manifest.is_file():
    raise SystemExit("AndroidManifest.xml is missing after runner generation.")
manifest_text = manifest.read_text(encoding="utf-8")
import re
# ADR-0031: network is allowed for explicit user-initiated downloads only.
for network_permission in ("android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE"):
    if network_permission not in manifest_text:
        manifest_text = re.sub(
            r"(<manifest\b[^>]*>)",
            lambda match: match.group(1) + f'\n    <uses-permission android:name="{network_permission}"/>',
            manifest_text,
            count=1,
        )
application = re.search(r"<application\b[^>]*>", manifest_text, flags=re.DOTALL)
if application is None:
    raise SystemExit("Android manifest has no application element.")
opening = application.group(0)
if re.search(r"\bandroid:allowBackup\s*=", opening):
    opening = re.sub(r"\bandroid:allowBackup\s*=\s*(['\"])[^'\"]*\1", 'android:allowBackup="false"', opening)
else:
    opening = opening[:-1] + ' android:allowBackup="false">'
# Exclude SharedPreferences from both cloud backup and device-to-device transfer.
opening = re.sub(r"\bandroid:fullBackupContent\s*=\s*(['\"])[^'\"]*\1", 'android:fullBackupContent="@xml/leo_backup_rules"', opening)
if "android:fullBackupContent=" not in opening:
    opening = opening[:-1] + ' android:fullBackupContent="@xml/leo_backup_rules">'
opening = re.sub(r"\bandroid:dataExtractionRules\s*=\s*(['\"])[^'\"]*\1", 'android:dataExtractionRules="@xml/leo_data_extraction_rules"', opening)
if "android:dataExtractionRules=" not in opening:
    opening = opening[:-1] + ' android:dataExtractionRules="@xml/leo_data_extraction_rules">'
manifest_text = manifest_text[:application.start()] + opening + manifest_text[application.end():]
manifest.write_text(manifest_text, encoding="utf-8")
if not re.search(r"<application\b[^>]*\bandroid:allowBackup=\"false\"", manifest_text):
    raise SystemExit("Unable to disable Android backup for secure task storage.")

rules = Path("android/app/src/main/res/xml")
rules.mkdir(parents=True, exist_ok=True)
(rules / "leo_backup_rules.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<full-backup-content>
    <exclude domain="sharedpref" path="." />
</full-backup-content>
""", encoding="utf-8")
(rules / "leo_data_extraction_rules.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="sharedpref" path="." />
    </cloud-backup>
    <device-transfer>
        <exclude domain="sharedpref" path="." />
    </device-transfer>
</data-extraction-rules>
""", encoding="utf-8")
PY_ANDROID
mkdir -p android/app/src/main/jniLibs/arm64-v8a
python3 "${ROOT_DIR}/scripts/verify_android_runner.py" "${APP_DIR}"
