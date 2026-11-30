#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APK_DIR="${ROOT_DIR}/dist/android"

if [[ ! -d "${APK_DIR}" ]]; then
  echo "ERROR: Android APK output directory is missing: ${APK_DIR}" >&2
  exit 1
fi

mapfile -t APK_FILES < <(
  find "${APK_DIR}" -maxdepth 1 -type f -name '*.apk' -print | sort
)

if [[ "${#APK_FILES[@]}" -ne 1 ]]; then
  echo "ERROR: Expected exactly one Android APK in ${APK_DIR}; found ${#APK_FILES[@]}." >&2
  echo "Files currently present in the output directory:" >&2
  find "${APK_DIR}" -maxdepth 1 -type f -printf '  %f (%s bytes)\n' | sort >&2 || true
  exit 1
fi

APK_PATH="${APK_FILES[0]}"
if [[ ! -s "${APK_PATH}" ]]; then
  echo "ERROR: The Android APK is empty: ${APK_PATH}" >&2
  exit 1
fi

printf 'Android emulator smoke test will install: %s (%s bytes)\n' \
  "${APK_PATH}" "$(stat -c '%s' "${APK_PATH}")"

bash "${ROOT_DIR}/scripts/smoke_android_apk.sh" "${APK_PATH}"
