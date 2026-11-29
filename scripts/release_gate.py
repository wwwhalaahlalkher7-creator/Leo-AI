#!/usr/bin/env python3
"""Validate the canonical VERSION tag against the workflow commit."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from version_metadata import read_version_metadata

ROOT = Path(__file__).resolve().parents[1]
CHANNEL_FILE = ROOT / "config/RELEASE_CHANNEL"
REQUIRED_ASSETS = {
    "Leo-Android-arm64.apk",
    "Leo-Windows-x64.zip",
    "SHA256SUMS.txt",
    "ANDROID_SIGNING_CERTIFICATE_SHA256.txt",
}
TAG_RE = re.compile(r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


def git_output(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def version_tuple(tag: str) -> tuple[int, int, int] | None:
    match = TAG_RE.fullmatch(tag)
    return tuple(int(part) for part in match.groups()) if match else None


def validate_workflow_commit(github_ref: str, github_sha: str, tag: str, tagged_commit: str) -> str:
    """Require the workflow to run on the canonical tag's exact commit."""
    expected_ref = f"refs/tags/{tag}"
    if github_ref == expected_ref:
        description = "version tag"
    elif github_ref.startswith("refs/heads/"):
        # Some GitHub manual-run surfaces expose branches more consistently
        # than tags. A branch is safe only when its dispatched SHA is the
        # canonical release tag's exact commit.
        description = "branch at canonical tag commit"
    else:
        raise ValueError(
            f"Run this workflow from {tag}, or from a branch whose HEAD is exactly tagged {tag}; "
            f"selected ref is {github_ref or '(missing)'}."
        )
    if not github_sha or tagged_commit != github_sha:
        raise ValueError(f"The canonical tag {tag} must point to the exact workflow commit.")
    return description


def check_latest_tag(tag: str) -> None:
    current = version_tuple(tag)
    if current is None:
        raise ValueError(f"Invalid public release tag: {tag}")
    existing = git_output("tag", "--list", "v*").splitlines()
    newer = [item for item in existing if (version_tuple(item) or (0, 0, 0)) > current]
    if newer:
        raise ValueError(
            f"Release {tag} is older than an existing version tag: {', '.join(sorted(newer))}."
        )


def reject_complete_existing_release(tag: str) -> None:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise ValueError("GH_TOKEN is required to inspect an existing GitHub Release safely.")
    result = subprocess.run(
        ["gh", "release", "view", tag, "--json", "assets"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**os.environ, "GH_TOKEN": token},
        check=False,
    )
    if result.returncode != 0:
        message = (result.stderr + result.stdout).lower()
        if "not found" in message or "no release found" in message:
            return
        raise ValueError(f"Unable to inspect GitHub Release {tag}: {result.stderr.strip()}")

    try:
        data = json.loads(result.stdout)
        names = {item["name"] for item in data.get("assets", [])}
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise ValueError(f"GitHub returned invalid Release asset metadata: {error}") from error
    missing = REQUIRED_ASSETS - names
    if not missing:
        raise ValueError(
            f"Release {tag} already has all expected assets; refusing to republish the same build."
        )
    print("Existing Release is incomplete; repair is allowed. Missing: " + ", ".join(sorted(missing)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-ref", default=os.environ.get("GITHUB_REF", ""))
    parser.add_argument("--github-sha", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--github-output", type=Path, default=Path(os.environ["GITHUB_OUTPUT"]) if os.environ.get("GITHUB_OUTPUT") else None)
    args = parser.parse_args()

    try:
        metadata = read_version_metadata()
        channel = CHANNEL_FILE.read_text(encoding="utf-8").strip()
        if channel != "RELEASE":
            raise ValueError("Public release blocked: config/RELEASE_CHANNEL must be RELEASE.")

        expected_ref = f"refs/tags/{metadata.tag}"
        tagged_commit = git_output("rev-parse", f"{expected_ref}^{{commit}}")
        workflow_ref_description = validate_workflow_commit(
            args.github_ref, args.github_sha, metadata.tag, tagged_commit
        )

        check_latest_tag(metadata.tag)
        reject_complete_existing_release(metadata.tag)

        if not metadata.release_notes:
            raise ValueError("config/VERSION does not contain release notes in # comment lines.")

        if args.github_output:
            with args.github_output.open("a", encoding="utf-8") as output:
                output.write(f"tag={metadata.tag}\n")
                output.write(f"version={metadata.version_name}\n")
                output.write(f"build={metadata.build_number}\n")
        print(
            f"Release gate passed: {metadata.tag} (build {metadata.build_number}) "
            f"at {tagged_commit[:12]} ({workflow_ref_description}) with "
            f"{len(metadata.release_notes)} release-note characters."
        )
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"RELEASE GATE FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
