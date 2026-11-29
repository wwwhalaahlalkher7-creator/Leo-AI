#!/usr/bin/env python3
"""Read Leo's canonical version, build number and release notes from config/VERSION."""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_LINE_RE = re.compile(
    r"^(v(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))\+([1-9]\d*)$"
)


@dataclass(frozen=True)
class VersionMetadata:
    public_version: str
    version_name: str
    build_number: int
    raw_version: str
    release_notes: str

    @property
    def tag(self) -> str:
        return self.public_version

    @property
    def flutter_version(self) -> str:
        return f"{self.version_name}+{self.build_number}"


def parse_version_document(text: str, source: str = "config/VERSION") -> VersionMetadata:
    """Parse one version+build value and Markdown release notes stored as comments."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    value_lines = [
        (index, line.strip())
        for index, line in enumerate(lines)
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if len(value_lines) != 1:
        raise ValueError(
            f"{source} must contain exactly one non-comment value (vMAJOR.MINOR.PATCH+BUILD)."
        )

    value_index, raw_version = value_lines[0]
    match = VERSION_LINE_RE.fullmatch(raw_version)
    if not match:
        raise ValueError(
            f"Invalid version '{raw_version}' in {source}; expected vMAJOR.MINOR.PATCH+BUILD."
        )

    public_version, build_text = match.groups()
    notes_lines: list[str] = []
    for line in lines[value_index + 1 :]:
        if not line.strip():
            notes_lines.append("")
            continue
        if not line.lstrip().startswith("#"):
            raise ValueError(
                f"Only blank lines and # comment lines may follow the version value in {source}."
            )
        comment = line.lstrip()[1:]
        if comment.startswith(" "):
            comment = comment[1:]
        notes_lines.append(comment.rstrip())

    release_notes = "\n".join(notes_lines).strip()
    return VersionMetadata(
        public_version=public_version,
        version_name=public_version.removeprefix("v"),
        build_number=int(build_text),
        raw_version=raw_version,
        release_notes=release_notes,
    )


def read_version_metadata(path: Path | None = None) -> VersionMetadata:
    version_path = path or ROOT / "config/VERSION"
    return parse_version_document(version_path.read_text(encoding="utf-8"), str(version_path))


def write_release_notes(path: Path, metadata: VersionMetadata | None = None) -> None:
    value = metadata or read_version_metadata()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.release_notes + ("\n" if value.release_notes else ""), encoding="utf-8")


def append_github_outputs(path: Path, metadata: VersionMetadata | None = None) -> None:
    value = metadata or read_version_metadata()
    with path.open("a", encoding="utf-8") as output:
        output.write(f"tag={value.tag}\n")
        output.write(f"version={value.version_name}\n")
        output.write(f"build={value.build_number}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=ROOT / "config/VERSION")
    parser.add_argument("--release-notes", type=Path, help="Write Markdown notes extracted from # comments.")
    parser.add_argument("--github-output", type=Path, help="Append tag/version/build outputs for GitHub Actions.")
    args = parser.parse_args()

    try:
        metadata = read_version_metadata(args.file)
        if args.release_notes:
            write_release_notes(args.release_notes, metadata)
        if args.github_output:
            append_github_outputs(args.github_output, metadata)
        print(
            f"{metadata.raw_version} -> tag={metadata.tag}, "
            f"version={metadata.version_name}, build={metadata.build_number}"
        )
        return 0
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
