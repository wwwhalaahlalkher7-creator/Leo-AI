#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
APP_DIR="${ROOT_DIR}/apps/leo_app"

if [[ ! -d "${APP_DIR}" ]]; then
  echo "ERROR: Flutter application directory is missing: ${APP_DIR}" >&2
  exit 2
fi

status=0
run_check() {
  local label="$1"
  shift
  echo "::group::${label}"
  "$@"
  local result=$?
  echo "::endgroup::"
  if [[ ${result} -ne 0 ]]; then
    echo "::error::${label} failed with exit code ${result}"
    status=1
  else
    echo "PASS: ${label}"
  fi
}

cd "${APP_DIR}"
# These checks are intentionally independent: a formatting or analyzer failure
# must not hide the Flutter test result from the same CI run.
run_check "Dart format" dart format --output=none --set-exit-if-changed .
run_check "Flutter analyze" flutter analyze --fatal-infos
run_check "Flutter tests" flutter test --reporter compact

if [[ ${status} -ne 0 ]]; then
  echo "Flutter quality checks failed; see each result above." >&2
  exit 1
fi

echo "All Flutter/Dart quality checks passed."
