#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="${ROOT_DIR}/apps/leo_app"
NATIVE_DIR="${ROOT_DIR}/build/android-native/arm64-v8a"

# Single Release-only build path. Public publication separately requires a
# production keystore; this script never asks Gradle to use debug signing.
bash "${ROOT_DIR}/scripts/prepare_android_runner.sh"
if [[ "${LEO_SKIP_BRIDGE_GENERATION:-0}" == "1" ]]; then
  for generated_file in \
    "${ROOT_DIR}/core/bridge/src/frb_generated.rs" \
    "${ROOT_DIR}/apps/leo_app/lib/src/rust/frb_generated.dart" \
    "${ROOT_DIR}/apps/leo_app/lib/src/rust/frb_generated.io.dart" \
    "${ROOT_DIR}/apps/leo_app/lib/src/rust/frb_generated.web.dart"; do
    if [[ ! -s "${generated_file}" ]]; then
      echo "ERROR: Generated Flutter Rust Bridge file is missing: ${generated_file}" >&2
      exit 2
    fi
  done
else
  bash "${ROOT_DIR}/scripts/generate_bridge.sh"
fi
bash "${ROOT_DIR}/scripts/build_android_native.sh"

mkdir -p "${APP_DIR}/android/app/src/main/jniLibs/arm64-v8a"
cp "${NATIVE_DIR}/libleo_llama_backend.so" "${APP_DIR}/android/app/src/main/jniLibs/arm64-v8a/"
cp "${NATIVE_DIR}/libc++_shared.so" "${APP_DIR}/android/app/src/main/jniLibs/arm64-v8a/"

# Declared bundled assets are fetched from their pinned upstream and verified (ADR-0031).
python3 "${ROOT_DIR}/scripts/fetch_bundled_assets.py"

cd "${APP_DIR}"
APK_OUTPUT_DIR="${APP_DIR}/build/app/outputs/flutter-apk"
ANDROID_SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
ZIPALIGN="${ANDROID_SDK}/build-tools/36.0.0/zipalign"
if [[ ! -x "${ZIPALIGN}" ]]; then
  ZIPALIGN="$(command -v zipalign || true)"
fi
if [[ -z "${ZIPALIGN}" || ! -x "${ZIPALIGN}" ]]; then
  echo "ERROR: Android build-tools 36.0.0 zipalign is required for 16 KB APK alignment verification." >&2
  exit 2
fi

flutter build apk --release --target-platform=android-arm64
apk_path="build/app/outputs/flutter-apk/app-release.apk"
python3 "${ROOT_DIR}/scripts/verify_android_apk.py" "${apk_path}"
"${ZIPALIGN}" -c -P 16 -v 4 "${apk_path}"
(
  cd "${APK_OUTPUT_DIR}"
  sha256sum app-release.apk > SHA256SUMS.txt
)
echo "Android ARM64 Release APK and SHA-256 manifest are ready in ${APK_OUTPUT_DIR}"
