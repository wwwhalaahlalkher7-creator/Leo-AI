from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from verify_android_release_artifact import (  # noqa: E402
    AndroidReleaseArtifactError,
    extract_apksigner_fingerprint,
    extract_keytool_fingerprint,
    verify_and_package,
)


class AndroidReleaseArtifactTests(unittest.TestCase):
    def test_fingerprint_parsers_normalize_apksigner_and_keytool_output(self):
        fingerprint = "ab" * 32
        self.assertEqual(
            extract_apksigner_fingerprint(
                f"Signer #1 certificate SHA-256 digest: {fingerprint}"
            ),
            fingerprint,
        )
        colonized = ":".join(fingerprint[index:index + 2] for index in range(0, 64, 2))
        self.assertEqual(
            extract_keytool_fingerprint(f"SHA256: {colonized}"),
            fingerprint,
        )

    def test_rejects_missing_or_malformed_fingerprints(self):
        with self.assertRaises(AndroidReleaseArtifactError):
            extract_apksigner_fingerprint("Verified using v2 scheme (APK Signature Scheme v2): true")
        with self.assertRaises(AndroidReleaseArtifactError):
            extract_keytool_fingerprint("SHA256: 00:11:22")

    def test_packages_only_when_apk_matches_configured_production_alias(self):
        fingerprint = "cd" * 32
        colonized = ":".join(fingerprint[index:index + 2] for index in range(0, 64, 2)).upper()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            apk = root / "app-release.apk"
            apk.write_bytes(b"signed-test-apk")
            digest = hashlib.sha256(apk.read_bytes()).hexdigest()
            checksum = root / "SHA256SUMS.txt"
            checksum.write_text(f"{digest}  {apk.name}\n", encoding="ascii")
            keystore = root / "production.jks"
            keystore.write_bytes(b"test-keystore-placeholder")
            output = root / "dist"
            env = {
                "LEO_ANDROID_KEYSTORE_PATH": str(keystore),
                "LEO_ANDROID_STORE_PASSWORD": "not-logged",
                "LEO_ANDROID_KEY_ALIAS": "leo-release",
                "LEO_ANDROID_KEY_PASSWORD": "not-logged-either",
            }
            with patch(
                "verify_android_release_artifact.run_checked",
                side_effect=[
                    "ai.leo.app\n",
                    f"Signer #1 certificate SHA-256 digest: {fingerprint}\n",
                    f"Alias name: leo-release\nEntry type: PrivateKeyEntry\nSHA256: {colonized}\n",
                ],
            ):
                result = verify_and_package(
                    apk,
                    checksum,
                    output,
                    root / "apkanalyzer",
                    root / "apksigner",
                    "keytool",
                    env=env,
                )
            self.assertEqual(result["certificate_sha256"], fingerprint)
            self.assertTrue((output / "Leo-Android-arm64.apk").is_file())
            self.assertTrue((output / "ANDROID_SIGNING_CERTIFICATE_SHA256.txt").is_file())
            self.assertTrue((output / "ANDROID_BUILD_SHA256SUMS.txt").is_file())
            self.assertTrue((output / "SHA256SUMS.txt").is_file())

    def test_rejects_certificate_that_does_not_match_production_keystore(self):
        apk_fingerprint = "12" * 32
        keystore_fingerprint = "34" * 32
        colonized = ":".join(
            keystore_fingerprint[index:index + 2]
            for index in range(0, 64, 2)
        ).upper()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            apk = root / "app-release.apk"
            apk.write_bytes(b"signed-test-apk")
            checksum = root / "SHA256SUMS.txt"
            checksum.write_text(
                f"{hashlib.sha256(apk.read_bytes()).hexdigest()}  {apk.name}\n",
                encoding="ascii",
            )
            keystore = root / "production.jks"
            keystore.write_bytes(b"test-keystore-placeholder")
            env = {
                "LEO_ANDROID_KEYSTORE_PATH": str(keystore),
                "LEO_ANDROID_STORE_PASSWORD": "secret",
                "LEO_ANDROID_KEY_ALIAS": "leo-release",
                "LEO_ANDROID_KEY_PASSWORD": "secret",
            }
            with patch(
                "verify_android_release_artifact.run_checked",
                side_effect=[
                    "ai.leo.app\n",
                    f"Signer #1 certificate SHA-256 digest: {apk_fingerprint}\n",
                    f"Entry type: PrivateKeyEntry\nSHA256: {colonized}\n",
                ],
            ):
                with self.assertRaisesRegex(AndroidReleaseArtifactError, "does not match"):
                    verify_and_package(
                        apk,
                        checksum,
                        root / "dist",
                        root / "apkanalyzer",
                        root / "apksigner",
                        "keytool",
                        env=env,
                    )

    def test_rejects_checksum_mismatch_before_signing_inspection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            apk = root / "app-release.apk"
            apk.write_bytes(b"apk")
            checksum = root / "SHA256SUMS.txt"
            checksum.write_text(f"{'0' * 64}  {apk.name}\n", encoding="ascii")
            keystore = root / "production.jks"
            keystore.write_bytes(b"test-keystore-placeholder")
            env = {
                "LEO_ANDROID_KEYSTORE_PATH": str(keystore),
                "LEO_ANDROID_STORE_PASSWORD": "secret",
                "LEO_ANDROID_KEY_ALIAS": "leo-release",
                "LEO_ANDROID_KEY_PASSWORD": "secret",
            }
            with patch("verify_android_release_artifact.run_checked") as run_checked:
                with self.assertRaisesRegex(AndroidReleaseArtifactError, "does not match"):
                    verify_and_package(
                        apk,
                        checksum,
                        root / "dist",
                        root / "apkanalyzer",
                        root / "apksigner",
                        "keytool",
                        env=env,
                    )
                run_checked.assert_not_called()


if __name__ == "__main__":
    unittest.main()
