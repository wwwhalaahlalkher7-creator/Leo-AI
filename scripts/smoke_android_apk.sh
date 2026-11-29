#!/usr/bin/env bash
set -euo pipefail

APK_PATH="${1:-}"
if [[ -z "${APK_PATH}" || ! -s "${APK_PATH}" ]]; then
  echo "ERROR: Pass the non-empty Android ARM64 APK path as the first argument." >&2
  exit 2
fi
command -v adb >/dev/null 2>&1 || { echo "ERROR: adb is required for Android runtime smoke testing." >&2; exit 2; }

adb wait-for-device
boot_completed=""
for _ in $(seq 1 120); do
  boot_completed="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  [[ "${boot_completed}" == "1" ]] && break
  sleep 2
done
if [[ "${boot_completed}" != "1" ]]; then
  echo "ERROR: Android emulator did not finish booting within 240 seconds." >&2
  exit 1
fi

sdk_level="$(adb shell getprop ro.build.version.sdk | tr -d '\r')"
if [[ ! "${sdk_level}" =~ ^[0-9]+$ ]] || (( sdk_level < 35 )); then
  echo "ERROR: ARM64 translation smoke test requires Android API 35 or newer; found ${sdk_level:-unknown}." >&2
  exit 1
fi

# This is a clean install on an API 35 x86_64 Google APIs emulator. Android 15
# provides the ARM64 native-bridge path used to launch the production ARM64 APK.
# PR qualification APKs are intentionally unsigned; sign only a temporary copy
# with an ephemeral test key so it can be installed. Never repackage that copy.
APKSIGNER="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}/build-tools/36.0.0/apksigner"
if [[ ! -x "${APKSIGNER}" ]]; then
  echo "ERROR: Android Build Tools 36.0.0 apksigner is required for the emulator smoke test." >&2
  exit 2
fi
TEMP_KEYSTORE=""
TEMP_SIGNED_APK=""
LOG_FILE=""
cleanup() {
  [[ -z "${TEMP_KEYSTORE}" ]] || rm -f -- "${TEMP_KEYSTORE}"
  [[ -z "${TEMP_SIGNED_APK}" ]] || rm -f -- "${TEMP_SIGNED_APK}"
  [[ -z "${LOG_FILE}" ]] || rm -f -- "${LOG_FILE}"
}
trap cleanup EXIT
if [[ "$(basename "${APK_PATH}")" == *unsigned-qualification* ]]; then
  command -v keytool >/dev/null 2>&1 || { echo "ERROR: keytool is required to create the temporary emulator-only signing key." >&2; exit 2; }
  TEMP_KEYSTORE="$(mktemp --suffix=.jks)"
  rm -f -- "${TEMP_KEYSTORE}"
  TEMP_SIGNED_APK="$(mktemp --suffix=.apk)"
  rm -f -- "${TEMP_SIGNED_APK}"
  smoke_password="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  keytool -genkeypair -noprompt -alias leo-ci-smoke -keyalg RSA -keysize 2048 \
    -validity 2 -dname 'CN=Leo CI Smoke,O=Leo' -storetype JKS \
    -keystore "${TEMP_KEYSTORE}" -storepass "${smoke_password}" -keypass "${smoke_password}" >/dev/null 2>&1
  "${APKSIGNER}" sign --ks "${TEMP_KEYSTORE}" --ks-key-alias leo-ci-smoke \
    --ks-pass "pass:${smoke_password}" --key-pass "pass:${smoke_password}" \
    --out "${TEMP_SIGNED_APK}" "${APK_PATH}"
  APK_PATH="${TEMP_SIGNED_APK}"
else
  "${APKSIGNER}" verify "${APK_PATH}"
fi

adb uninstall ai.leo.app >/dev/null 2>&1 || true
adb logcat -c
adb install "${APK_PATH}"

launch_output="$(adb shell am start -W -n ai.leo.app/.MainActivity 2>&1)"
printf '%s\n' "${launch_output}"
if ! grep -q 'Status: ok' <<<"${launch_output}"; then
  echo "ERROR: Android returned an unsuccessful Activity launch status." >&2
  exit 1
fi

# Give Flutter and its JNI/native-assets initialization time to complete.
sleep 15
pid="$(adb shell pidof ai.leo.app 2>/dev/null | tr -d '\r' || true)"
if [[ -z "${pid}" ]]; then
  echo "ERROR: ai.leo.app did not remain running after launch." >&2
  exit 1
fi

activity_state="$(adb shell dumpsys activity activities 2>/dev/null | grep -E 'mResumedActivity|topResumedActivity' || true)"
if ! grep -q 'ai.leo.app' <<<"${activity_state}"; then
  echo "ERROR: Leo is not the resumed Android activity after startup." >&2
  printf '%s\n' "${activity_state}" >&2
  exit 1
fi

LOG_FILE="$(mktemp)"
adb logcat --pid="${pid}" -d -t 3000 > "${LOG_FILE}"
if grep -Ein 'FATAL EXCEPTION|Fatal signal|UnsatisfiedLinkError|dlopen failed|JNI DETECTED ERROR' "${LOG_FILE}"; then
  echo "ERROR: Android startup log contains a fatal app/native-runtime failure." >&2
  exit 1
fi

printf 'ANDROID RUNTIME SMOKE PASSED: clean install and launch succeeded on API %s; pid=%s.\n' "${sdk_level}" "${pid}"
