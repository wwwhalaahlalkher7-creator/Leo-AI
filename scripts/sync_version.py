#!/usr/bin/env python3
"""Synchronize generated Flutter/Rust version files from config/VERSION."""
from __future__ import annotations

import json
import re
from pathlib import Path

from version_metadata import read_version_metadata

ROOT = Path(__file__).resolve().parents[1]


def replace_once(path: Path, pattern: str, replacement: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    updated, count = re.subn(pattern, replacement, text, count=1)
    if count != 1:
        raise SystemExit(f"{label} does not contain exactly one supported version field")
    path.write_text(updated, encoding="utf-8")


def main() -> int:
    metadata = read_version_metadata()
    flutter_version = metadata.flutter_version

    replace_once(
        ROOT / "apps/leo_app/pubspec.yaml",
        r"(?m)^version:\s*[^\n]+$",
        f"version: {flutter_version}",
        "apps/leo_app/pubspec.yaml",
    )
    replace_once(
        ROOT / "Cargo.toml",
        r'(?ms)(^\[workspace\.package\].*?^version\s*=\s*)"[^\"]+"',
        rf'\g<1>"{metadata.version_name}"',
        "Cargo.toml [workspace.package]",
    )

    channel_path = ROOT / "config/RELEASE_CHANNEL"
    channel = channel_path.read_text(encoding="utf-8").strip()
    policy_path = ROOT / "config/version_policy.json"
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    policy["current_version"] = metadata.public_version
    policy["current_build"] = metadata.build_number
    policy["current_channel"] = channel
    policy["source_of_truth"] = {
        "version_file": "config/VERSION",
        "channel_file": "config/RELEASE_CHANNEL",
        "version_file_contains": ["public_version", "build_number", "release_notes"],
    }
    policy_path.write_text(json.dumps(policy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Keep version-stamped evaluation templates aligned with the same canonical
    # source so they do not become stale after the next VERSION bump.
    voice_template_path = ROOT / "config/voice_eval_template.json"
    voice_template = json.loads(voice_template_path.read_text(encoding="utf-8"))
    voice_metadata = voice_template.setdefault("metadata", {})
    voice_metadata["app_version"] = metadata.public_version
    voice_template_path.write_text(
        json.dumps(voice_template, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    legacy_build_file = ROOT / "config/BUILD_NUMBER"
    if legacy_build_file.exists():
        legacy_build_file.unlink()

    print(
        "Synchronized Flutter and Rust versions to "
        f"{flutter_version}; release notes and build number are read from config/VERSION."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
