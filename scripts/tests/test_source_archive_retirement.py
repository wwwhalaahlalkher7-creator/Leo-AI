from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "leo_verify_sources", ROOT / "scripts/verify_sources.py"
)
assert SPEC is not None and SPEC.loader is not None
VERIFY_SOURCES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY_SOURCES)


class SourceArchiveRetirementTests(unittest.TestCase):
    def test_retired_archives_are_absent_from_current_repository(self):
        self.assertEqual(VERIFY_SOURCES.find_retired_archives(ROOT), [])
        self.assertFalse((ROOT / "source_refs").exists())

    def test_guard_detects_a_retired_archive_reintroduced_in_any_folder(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            nested = temporary_root / "downloaded" / "references"
            nested.mkdir(parents=True)
            retired_archive = nested / "J.A.R.V.I.R.zip"
            retired_archive.write_bytes(b"not a real archive; guard only checks path")

            self.assertEqual(
                VERIFY_SOURCES.find_retired_archives(temporary_root),
                [retired_archive],
            )

    def test_guard_ignores_generated_build_and_cache_folders(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            generated = temporary_root / "build" / "test-fixture"
            generated.mkdir(parents=True)
            (generated / "J.A.R.V.I.R.zip").write_bytes(b"generated fixture")

            self.assertEqual(VERIFY_SOURCES.find_retired_archives(temporary_root), [])


if __name__ == "__main__":
    unittest.main()
