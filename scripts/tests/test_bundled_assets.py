from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_bundled_assets import BundledAssetError, fetch_bundled_assets  # noqa: E402
from test_android_qualification_contract import create_fake_apk  # noqa: E402
from verify_android_apk import AndroidApkValidationError, validate_android_apk  # noqa: E402

CONFIG = json.loads((ROOT / "config/bundled_assets.json").read_text(encoding="utf-8"))
FLUTTER_ASSET_PREFIX = "assets/flutter_assets/"


def _make_archive(directory: Path, members: dict[str, bytes]) -> Path:
    archive_path = directory / "pack.tar.bz2"
    with tarfile.open(archive_path, "w:bz2") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return archive_path


def _config_for(directory: Path, archive: Path, member_data: bytes, **overrides) -> Path:
    entry = {
        "id": "pack/model.ort",
        "apk_path": "assets/flutter_assets/assets/bundled/pack/model.ort",
        "sha256": hashlib.sha256(member_data).hexdigest(),
        "max_bytes": len(member_data),
        "license": "test",
        "upstream": "test",
        "fetch": {
            "archive_url": archive.as_uri(),
            "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "member": "pack/model.ort",
            "destination": "apps/leo_app/assets/bundled/pack/model.ort",
        },
    }
    entry.update(overrides)
    config = directory / "bundled_assets.json"
    config.write_text(json.dumps({"schema_version": 1, "assets": [entry]}), encoding="utf-8")
    return config


class BundledAssetsConfigTests(unittest.TestCase):
    def test_every_declared_asset_is_complete_and_consistent_with_pubspec(self):
        pubspec = (ROOT / "apps/leo_app/pubspec.yaml").read_text(encoding="utf-8")
        for entry in CONFIG["assets"]:
            for field in CONFIG["required_fields"]:
                self.assertIn(field, entry, entry.get("id"))
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(entry["fetch"]["archive_sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(entry["fetch"]["archive_url"].startswith("https://"))
            self.assertTrue(entry["apk_path"].startswith(FLUTTER_ASSET_PREFIX))
            asset_path = entry["apk_path"][len(FLUTTER_ASSET_PREFIX):]
            self.assertEqual(entry["fetch"]["destination"], f"apps/leo_app/{asset_path}")
            directory = asset_path.rsplit("/", 1)[0] + "/"
            self.assertRegex(pubspec, rf"(?m)^\s+-\s+{re.escape(directory)}\s*$")

    def test_moonshine_licence_and_notice_ship_with_the_model(self):
        ids = {entry["id"] for entry in CONFIG["assets"]}
        self.assertIn("moonshine-base-ar/LICENSE", ids)
        notice = (ROOT / "licenses/moonshine-NOTICE.txt").read_text(encoding="utf-8")
        self.assertIn("Moonshine AI Community License", notice)
        self.assertIn("Powered by Moonshine AI", notice)
        self.assertTrue((ROOT / "licenses/Moonshine-AI-Community-License.txt").is_file())

    def test_downloaded_files_are_not_tracked(self):
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("apps/leo_app/assets/bundled/*/*", ignore)


class FetchBundledAssetsTests(unittest.TestCase):
    def test_fetches_and_verifies_declared_member(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            data = b"weights"
            archive = _make_archive(temp_path, {"pack/model.ort": data})
            config = _config_for(temp_path, archive, data)
            written = fetch_bundled_assets(config, root=temp_path, allow_file_urls=True)
            self.assertEqual([path.read_bytes() for path in written], [data])

    def test_rejects_archive_hash_mismatch_and_member_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            data = b"weights"
            archive = _make_archive(temp_path, {"pack/model.ort": data})
            bad_member = _config_for(temp_path, archive, data, sha256="0" * 64)
            with self.assertRaisesRegex(BundledAssetError, "SHA-256 mismatch"):
                fetch_bundled_assets(bad_member, root=temp_path, allow_file_urls=True)
            self.assertFalse((temp_path / "apps/leo_app/assets/bundled/pack/model.ort").exists())
            good = json.loads(_config_for(temp_path, archive, data).read_text(encoding="utf-8"))
            good["assets"][0]["fetch"]["archive_sha256"] = "1" * 64
            bad_archive = temp_path / "bad_archive.json"
            bad_archive.write_text(json.dumps(good), encoding="utf-8")
            with self.assertRaisesRegex(BundledAssetError, "Archive SHA-256 mismatch"):
                fetch_bundled_assets(bad_archive, root=temp_path, allow_file_urls=True)

    def test_rejects_non_https_urls_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            data = b"weights"
            archive = _make_archive(temp_path, {"pack/model.ort": data})
            config = _config_for(temp_path, archive, data)
            with self.assertRaisesRegex(BundledAssetError, "Only HTTPS"):
                fetch_bundled_assets(config, root=temp_path, allow_file_urls=False)
            document = json.loads(config.read_text(encoding="utf-8"))
            document["assets"][0]["fetch"]["destination"] = "../escape.ort"
            escaped = temp_path / "escape.json"
            escaped.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(BundledAssetError, "Unsafe destination"):
                fetch_bundled_assets(escaped, root=temp_path, allow_file_urls=True)


class ReleaseApkRequiresDeclaredAssetsTests(unittest.TestCase):
    def test_release_check_fails_when_a_declared_asset_is_missing_from_the_apk(self):
        with tempfile.TemporaryDirectory() as temp:
            apk = Path(temp) / "no-model.apk"
            create_fake_apk(apk)
            with self.assertRaisesRegex(AndroidApkValidationError, "Declared bundled assets are missing"):
                validate_android_apk(apk, require_declared_present=True)

    def test_non_model_declared_asset_is_hash_checked_when_present(self):
        with tempfile.TemporaryDirectory() as temp:
            apk = Path(temp) / "tokens.apk"
            create_fake_apk(apk)
            import zipfile
            with zipfile.ZipFile(apk, "a") as archive:
                archive.writestr("assets/flutter_assets/assets/bundled/pack/tokens.txt", b"tampered")
            config = Path(temp) / "bundled_assets.json"
            config.write_text(json.dumps({"schema_version": 1, "assets": [{
                "id": "pack/tokens.txt",
                "apk_path": "assets/flutter_assets/assets/bundled/pack/tokens.txt",
                "sha256": hashlib.sha256(b"original").hexdigest(),
                "max_bytes": 1024, "license": "test", "upstream": "test",
            }]}), encoding="utf-8")
            with self.assertRaisesRegex(AndroidApkValidationError, "declared SHA-256"):
                validate_android_apk(apk, bundled_assets_config=config)


if __name__ == "__main__":
    unittest.main()
