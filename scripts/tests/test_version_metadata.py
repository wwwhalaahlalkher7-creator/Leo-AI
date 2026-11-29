from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from version_metadata import parse_version_document, read_version_metadata  # noqa: E402


class VersionMetadataTests(unittest.TestCase):
    def test_unified_file_provides_public_version_build_and_notes(self):
        metadata = parse_version_document(
            "v2.4.1+18\n\n# Release heading\n# - Feature A\n# - Fix B\n"
        )
        self.assertEqual(metadata.public_version, "v2.4.1")
        self.assertEqual(metadata.version_name, "2.4.1")
        self.assertEqual(metadata.build_number, 18)
        self.assertEqual(metadata.tag, "v2.4.1")
        self.assertEqual(metadata.flutter_version, "2.4.1+18")
        self.assertEqual(metadata.release_notes, "Release heading\n- Feature A\n- Fix B")

    def test_rejects_multiple_non_comment_values(self):
        with self.assertRaisesRegex(ValueError, "exactly one"):
            parse_version_document("v1.0.0+1\nv1.0.1+2\n")

    def test_rejects_uncommented_release_note_lines(self):
        with self.assertRaisesRegex(ValueError, "exactly one non-comment value"):
            parse_version_document("v1.0.0+1\nRelease note without a comment\n")


    def test_sync_updates_every_version_mirror_and_retires_legacy_build_file(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import sync_version
        import version_metadata

        with tempfile.TemporaryDirectory() as temporary:
            temp_root = Path(temporary)
            (temp_root / "config").mkdir()
            (temp_root / "apps/leo_app").mkdir(parents=True)
            (temp_root / "config/VERSION").write_text(
                "v2.3.4+20\n\n# Updated release\n# - New feature\n",
                encoding="utf-8",
            )
            (temp_root / "config/RELEASE_CHANNEL").write_text("RELEASE\n", encoding="utf-8")
            (temp_root / "apps/leo_app/pubspec.yaml").write_text(
                "name: leo_app\nversion: 1.0.0+6\n", encoding="utf-8"
            )
            (temp_root / "Cargo.toml").write_text(
                '[workspace.package]\nversion = "1.0.0"\n', encoding="utf-8"
            )
            (temp_root / "config/version_policy.json").write_text(
                json.dumps({"current_version": "v1.0.0", "current_build": 6, "current_channel": "ALPHA"}),
                encoding="utf-8",
            )
            (temp_root / "config/voice_eval_template.json").write_text(
                json.dumps({"schema_version": 1, "metadata": {"app_version": "v1.0.0"}, "samples": []}),
                encoding="utf-8",
            )
            (temp_root / "config/BUILD_NUMBER").write_text("6\n", encoding="utf-8")

            with patch.object(sync_version, "ROOT", temp_root), patch.object(version_metadata, "ROOT", temp_root):
                self.assertEqual(sync_version.main(), 0)

            self.assertIn("version: 2.3.4+20", (temp_root / "apps/leo_app/pubspec.yaml").read_text(encoding="utf-8"))
            self.assertIn('version = "2.3.4"', (temp_root / "Cargo.toml").read_text(encoding="utf-8"))
            policy = json.loads((temp_root / "config/version_policy.json").read_text(encoding="utf-8"))
            self.assertEqual(policy["current_version"], "v2.3.4")
            self.assertEqual(policy["current_build"], 20)
            voice_template = json.loads((temp_root / "config/voice_eval_template.json").read_text(encoding="utf-8"))
            self.assertEqual(voice_template["metadata"]["app_version"], "v2.3.4")
            self.assertFalse((temp_root / "config/BUILD_NUMBER").exists())

    def test_repository_version_document_is_canonical(self):
        metadata = read_version_metadata(ROOT / "config/VERSION")
        self.assertEqual(metadata.public_version, "v1.0.0")
        self.assertEqual(metadata.build_number, 6)
        self.assertTrue(metadata.release_notes)
        self.assertFalse((ROOT / "config/BUILD_NUMBER").exists())


if __name__ == "__main__":
    unittest.main()
