#!/usr/bin/env python3
"""Validate Leo's custom version policy and generated Flutter/Rust metadata."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from version_metadata import read_version_metadata

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
CHANNELS = {"ALPHA", "BETA", "RELEASE"}


def parse_version(value: str) -> tuple[int, int, int]:
    match = VERSION_RE.fullmatch(value.strip())
    if not match:
        raise ValueError(f"Invalid version '{value}'. Expected vMAJOR.MINOR.PATCH.")
    return tuple(int(part) for part in match.groups())


def validate_bump(previous: str, next_version: str, kind: str, policy: dict | None = None) -> None:
    old = parse_version(previous)
    new = parse_version(next_version)
    if kind == "milestone":
        exceptions = (policy or {}).get("milestone_sequence_exceptions", [])
        approved = any(
            item.get("from") == previous and item.get("to") == next_version
            for item in exceptions
        )
        if not approved:
            raise ValueError(
                f"Milestone transition {previous} -> {next_version} is not explicitly approved in config/version_policy.json."
            )
        valid_same_generation = old[0] == new[0] and new[1] > old[1] and new[2] == 0
        valid_new_generation = new[0] > old[0] and new[1:] == (0, 0)
        if not (valid_same_generation or valid_new_generation):
            raise ValueError("A milestone transition must move forward and reset patch (or reset minor and patch for a new major generation).")
        return
    expected = {
        "patch": (old[0], old[1], old[2] + 1),
        "minor": (old[0], old[1] + 1, 0),
        "major": (old[0] + 1, 0, 0),
    }[kind]
    if new != expected:
        expected_text = f"v{expected[0]}.{expected[1]}.{expected[2]}"
        raise ValueError(
            f"{kind} bump from {previous} must produce {expected_text}, not {next_version}."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", help="Previous public version for a bump check")
    parser.add_argument("--kind", choices=("patch", "minor", "major", "milestone"))
    parser.add_argument("--next", dest="next_version", help="Next public version for a bump check")
    args = parser.parse_args()

    try:
        metadata = read_version_metadata()
        version = metadata.public_version
        channel = (ROOT / "config/RELEASE_CHANNEL").read_text(encoding="utf-8").strip()
        policy = json.loads((ROOT / "config/version_policy.json").read_text(encoding="utf-8"))
        major, minor, patch = parse_version(version)
        if channel not in CHANNELS:
            raise ValueError(f"Unknown release channel '{channel}'.")
        if policy.get("current_version") != version:
            raise ValueError("config/version_policy.json current_version is out of sync with config/VERSION.")
        if policy.get("current_build") != metadata.build_number:
            raise ValueError("config/version_policy.json current_build is out of sync with config/VERSION.")
        if policy.get("current_channel") != channel:
            raise ValueError("config/version_policy.json current_channel is out of sync with config/RELEASE_CHANNEL.")
        if (ROOT / "config/BUILD_NUMBER").exists():
            raise ValueError("Remove config/BUILD_NUMBER; build number now belongs in config/VERSION.")

        voice_template = json.loads(
            (ROOT / "config/voice_eval_template.json").read_text(encoding="utf-8")
        )
        if voice_template.get("metadata", {}).get("app_version") != metadata.public_version:
            raise ValueError(
                "config/voice_eval_template.json metadata.app_version is out of sync with config/VERSION."
            )

        pubspec = (ROOT / "apps/leo_app/pubspec.yaml").read_text(encoding="utf-8")
        match = re.search(r"(?m)^version:\s*([0-9]+\.[0-9]+\.[0-9]+\+[0-9]+)\s*$", pubspec)
        if not match:
            raise ValueError("Flutter pubspec must contain version: MAJOR.MINOR.PATCH+BUILD.")
        if match.group(1) != metadata.flutter_version:
            raise ValueError(
                f"pubspec version {match.group(1)} is out of sync; expected {metadata.flutter_version}."
            )

        cargo_workspace = (ROOT / "Cargo.toml").read_text(encoding="utf-8")
        cargo_match = re.search(r"(?ms)^\[workspace\.package\].*?^version\s*=\s*\"([^\"]+)\"", cargo_workspace)
        if not cargo_match or cargo_match.group(1) != f"{major}.{minor}.{patch}":
            actual = cargo_match.group(1) if cargo_match else "missing"
            raise ValueError(
                f"Cargo workspace version {actual} is out of sync; expected {major}.{minor}.{patch}."
            )

        if any((args.previous, args.kind, args.next_version)):
            if not all((args.previous, args.kind, args.next_version)):
                raise ValueError("A bump check requires --previous, --kind, and --next together.")
            validate_bump(args.previous, args.next_version, args.kind, policy)

        notes_status = "with release notes" if metadata.release_notes else "without release notes"
        print(
            f"PASS: {metadata.raw_version} / {channel}; pubspec, Cargo workspace and policy are synchronized ({notes_status})."
        )
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
