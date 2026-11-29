#!/usr/bin/env python3
"""Ensure retired prototype/reference ZIPs are not reintroduced into Leo."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RETIRED_ARCHIVE_NAMES = {
    "J.A.R.V.I.R.zip",
    "NEXUS-Beta-1.6.zip",
}
IGNORED_DIRECTORY_NAMES = {
    ".git",
    ".dart_tool",
    "build",
    "target",
    "__pycache__",
}


def find_retired_archives(root: Path) -> list[Path]:
    """Return any retired archive files found anywhere in the source tree."""
    found: list[Path] = []
    for path in root.rglob("*"):
        relative_parts = path.relative_to(root).parts
        if any(part in IGNORED_DIRECTORY_NAMES for part in relative_parts[:-1]):
            continue
        if path.is_file() and path.name in RETIRED_ARCHIVE_NAMES:
            found.append(path)
    return sorted(found)


def main() -> int:
    retired = find_retired_archives(ROOT)
    if retired:
        for path in retired:
            print(
                f"ERROR: retired source archive must not be present: {path.relative_to(ROOT)}",
                file=sys.stderr,
            )
        return 1

    print("PASS: retired J.A.R.V.I.R and NEXUS source archives are absent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
