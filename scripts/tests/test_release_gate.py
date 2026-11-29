from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from release_gate import validate_workflow_commit  # noqa: E402


class ReleaseGateRefTests(unittest.TestCase):
    def test_exact_version_tag_is_accepted(self):
        self.assertEqual(
            validate_workflow_commit(
                "refs/tags/v1.2.3", "abc123", "v1.2.3", "abc123"
            ),
            "version tag",
        )

    def test_branch_is_accepted_only_at_the_exact_tagged_commit(self):
        self.assertEqual(
            validate_workflow_commit(
                "refs/heads/main", "abc123", "v1.2.3", "abc123"
            ),
            "branch at canonical tag commit",
        )
        with self.assertRaisesRegex(ValueError, "exact workflow commit"):
            validate_workflow_commit(
                "refs/heads/main", "def456", "v1.2.3", "abc123"
            )

    def test_untagged_or_other_refs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact workflow commit"):
            validate_workflow_commit(
                "refs/heads/main", "abc123", "v1.2.3", "def456"
            )
        with self.assertRaisesRegex(ValueError, "Run this workflow"):
            validate_workflow_commit(
                "refs/pull/10/merge", "abc123", "v1.2.3", "abc123"
            )
        with self.assertRaisesRegex(ValueError, "exact workflow commit"):
            validate_workflow_commit(
                "refs/tags/v1.2.3", "", "v1.2.3", "abc123"
            )


if __name__ == "__main__":
    unittest.main()
