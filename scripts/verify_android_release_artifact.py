#!/usr/bin/env python3
"""Verify a signed production APK against the configured Android keystore."""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

EXPECTED_APPLICATION_ID = "ai.leo.app"
class AndroidReleaseArtifactError(ValueError):
    """Raised when the signed Android artifact is not release-ready."""


def normalize_fingerprint(value: str) -> str:
    compact = re.sub(r"[^0-9A-Fa-f]", "", value).lower()
    if len(compact) != 64:
        raise AndroidReleaseArtifactError("Signing certificate SHA-256 fingerprint is malformed.")
    return compact


def extract_apksigner_fingerprint(output: str) -> str:
    match = re.search(
        r"Signer\s+#1\s+certificate\s+SHA-256\s+digest:\s*([0-9A-Fa-f: ]+)",
        output,
        re.IGNORECASE,
    )
    if not match:
        raise AndroidReleaseArtifactError(
            "apksigner did not report the SHA-256 fingerprint for signer #1."
        )
    return normalize_fingerprint(match.group(1))


def extract_keytool_fingerprint(output: str) -> str:
    match = re.search(r"(?m)^\s*SHA256:\s*([0-9A-Fa-f: ]+)\s*$", output)
    if not match:
        raise AndroidReleaseArtifactError("keytool did not report the selected alias SHA-256 fingerprint.")
    return normalize_fingerprint(match.group(1))


def run_checked(command: list[str], *, env: dict[str, str], label: str) -> str:
    result = subprocess.run(command, capture_output=True, text=True, env=env, check=False)
    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        raise AndroidReleaseArtifactError(
            f"{label} failed with exit code {result.returncode}: {details[-4000:]}"
        )
    return result.stdout + result.stderr


def verify_build_checksum(apk: Path, checksum_file: Path) -> None:
    if not checksum_file.is_file() or checksum_file.stat().st_size == 0:
        raise AndroidReleaseArtifactError("The Android build SHA-256 manifest is missing or empty.")
    expected: str | None = None
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
        if match and Path(match.group(2)).name == apk.name:
            expected = match.group(1).lower()
            break
    if expected is None:
        raise AndroidReleaseArtifactError(
            f"The Android build checksum manifest does not include {apk.name}."
        )
    digest = hashlib.sha256(apk.read_bytes()).hexdigest()
    if digest != expected:
        raise AndroidReleaseArtifactError("The Android APK does not match its build SHA-256 manifest.")


def verify_and_package(
    apk: Path,
    checksum_file: Path,
    output_dir: Path,
    apkanalyzer: Path,
    apksigner: Path,
    keytool: str,
    *,
    env: dict[str, str] | None = None,
) -> dict[str, str | int]:
    process_env = dict(os.environ if env is None else env)
    required_env = (
        "LEO_ANDROID_KEYSTORE_PATH",
        "LEO_ANDROID_STORE_PASSWORD",
        "LEO_ANDROID_KEY_ALIAS",
        "LEO_ANDROID_KEY_PASSWORD",
    )
    missing = [name for name in required_env if not process_env.get(name)]
    if missing:
        raise AndroidReleaseArtifactError(
            "Missing Android production signing environment variables: " + ", ".join(missing)
        )

    apk = apk.resolve()
    checksum_file = checksum_file.resolve()
    keystore = Path(process_env["LEO_ANDROID_KEYSTORE_PATH"]).resolve()
    if not apk.is_file() or apk.stat().st_size == 0:
        raise AndroidReleaseArtifactError(f"Android APK is missing or empty: {apk}")
    if not keystore.is_file() or keystore.stat().st_size == 0:
        raise AndroidReleaseArtifactError("The configured production keystore is missing or empty.")

    verify_build_checksum(apk, checksum_file)

    app_id_output = run_checked(
        [str(apkanalyzer), "manifest", "application-id", str(apk)],
        env=process_env,
        label="Android application ID inspection",
    ).strip()
    if app_id_output != EXPECTED_APPLICATION_ID:
        raise AndroidReleaseArtifactError(
            f"APK application ID mismatch: expected {EXPECTED_APPLICATION_ID}, found {app_id_output!r}."
        )

    signer_output = run_checked(
        [str(apksigner), "verify", "--verbose", "--print-certs", str(apk)],
        env=process_env,
        label="APK signature verification",
    )
    apk_fingerprint = extract_apksigner_fingerprint(signer_output)

    # Read the certificate attached to the exact private-key alias used by
    # Gradle. Passwords are supplied via keytool's environment-variable form,
    # never embedded in command-line arguments or printed in CI logs.
    keytool_output = run_checked(
        [
            keytool,
            "-J-Duser.language=en",
            "-J-Duser.country=US",
            "-list",
            "-v",
            "-keystore",
            str(keystore),
            "-alias",
            process_env["LEO_ANDROID_KEY_ALIAS"],
            "-storepass:env",
            "LEO_ANDROID_STORE_PASSWORD",
            "-keypass:env",
            "LEO_ANDROID_KEY_PASSWORD",
        ],
        env=process_env,
        label="Production keystore alias inspection",
    )
    if not re.search(r"(?im)^\s*Entry type:\s*PrivateKeyEntry\s*$", keytool_output):
        raise AndroidReleaseArtifactError("The selected keystore alias is not a PrivateKeyEntry.")
    keystore_fingerprint = extract_keytool_fingerprint(keytool_output)
    if apk_fingerprint != keystore_fingerprint:
        raise AndroidReleaseArtifactError(
            "APK signing certificate does not match the configured production keystore alias."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    packaged_apk = output_dir / "Leo-Android-arm64.apk"
    shutil.copy2(apk, packaged_apk)
    shutil.copy2(checksum_file, output_dir / "ANDROID_BUILD_SHA256SUMS.txt")
    (output_dir / "ANDROID_SIGNING_CERTIFICATE_SHA256.txt").write_text(
        apk_fingerprint + "\n", encoding="ascii"
    )
    packaged_digest = hashlib.sha256(packaged_apk.read_bytes()).hexdigest()
    (output_dir / "SHA256SUMS.txt").write_text(
        f"{packaged_digest}  {packaged_apk.name}\n", encoding="ascii"
    )
    return {
        "application_id": app_id_output,
        "certificate_sha256": apk_fingerprint,
        "apk_sha256": packaged_digest,
        "apk_size_bytes": packaged_apk.stat().st_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path, required=True)
    parser.add_argument("--build-checksums", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--apkanalyzer", type=Path, required=True)
    parser.add_argument("--apksigner", type=Path, required=True)
    parser.add_argument("--keytool", default="keytool")
    args = parser.parse_args()

    try:
        result = verify_and_package(
            args.apk,
            args.build_checksums,
            args.output_dir,
            args.apkanalyzer,
            args.apksigner,
            args.keytool,
        )
    except (OSError, AndroidReleaseArtifactError) as error:
        print(f"ANDROID RELEASE ARTIFACT CHECK FAILED: {error}", file=sys.stderr)
        return 1

    print("ANDROID RELEASE ARTIFACT CHECK PASSED:")
    print(f"  Application ID: {result['application_id']}")
    print(f"  APK SHA-256: {result['apk_sha256']}")
    print(f"  Production certificate SHA-256: {result['certificate_sha256']}")
    print(f"  APK size: {result['apk_size_bytes']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
