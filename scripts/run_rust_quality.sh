#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "${ROOT_DIR}"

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

# Keep all Rust checks observable even when an earlier check fails.
run_check "Rust formatting" cargo fmt --all -- --check
run_check "Rust workspace tests" cargo test --workspace --locked
run_check "Android ARM64 Rust type-check" cargo check --package leo-runtime --target aarch64-linux-android --locked
run_check "Windows x64 Rust type-check" cargo check --package leo-runtime --target x86_64-pc-windows-msvc --locked
run_check "Rust Clippy" cargo clippy --workspace --all-targets --locked -- -D warnings

if [[ ${status} -ne 0 ]]; then
  echo "Rust quality checks failed; see each result above." >&2
  exit 1
fi

echo "All Rust quality checks passed."
