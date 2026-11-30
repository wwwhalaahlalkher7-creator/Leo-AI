#!/usr/bin/env python3
"""Fetch and verify the bundled assets declared in config/bundled_assets.json.

The declared files are never committed to Git. Each distinct upstream archive is
downloaded over HTTPS, its SHA-256 is checked, and only the declared members are
extracted to their destinations, where size and SHA-256 are checked again.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "bundled_assets.json"


class BundledAssetError(ValueError):
    """Raised when a bundled asset cannot be fetched or verified."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_relative(value: str, label: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value or not value:
        raise BundledAssetError(f"Unsafe {label}: {value!r}")
    return path


def _download(url: str, target: Path, allow_file_urls: bool) -> None:
    if url.startswith("https://"):
        pass
    elif url.startswith("file://") and allow_file_urls:
        pass
    else:
        raise BundledAssetError(f"Only HTTPS archive URLs are allowed: {url}")
    with urllib.request.urlopen(url, timeout=120) as response, target.open("wb") as out:  # noqa: S310
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def fetch_bundled_assets(
    config_path: Path = DEFAULT_CONFIG,
    root: Path = ROOT,
    allow_file_urls: bool = False,
) -> list[Path]:
    document = json.loads(config_path.read_text(encoding="utf-8"))
    assets = document.get("assets", [])
    written: list[Path] = []
    by_archive: dict[tuple[str, str], list[dict]] = {}
    for entry in assets:
        fetch = entry.get("fetch")
        if not fetch:
            raise BundledAssetError(f"Asset {entry.get('id')} has no fetch declaration.")
        by_archive.setdefault((fetch["archive_url"], fetch["archive_sha256"].lower()), []).append(entry)

    for (url, archive_sha), entries in by_archive.items():
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_path = Path(temp_dir) / "archive"
            _download(url, archive_path, allow_file_urls)
            if _sha256_file(archive_path) != archive_sha:
                raise BundledAssetError(f"Archive SHA-256 mismatch: {url}")
            with tarfile.open(archive_path) as archive:
                for entry in entries:
                    member = str(_safe_relative(entry["fetch"]["member"], "archive member"))
                    destination = root / _safe_relative(entry["fetch"]["destination"], "destination")
                    source = archive.extractfile(member)
                    if source is None:
                        raise BundledAssetError(f"Archive member not found or not a file: {member}")
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    partial = destination.with_suffix(destination.suffix + ".partial")
                    with source, partial.open("wb") as out:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            out.write(chunk)
                    if partial.stat().st_size > int(entry["max_bytes"]):
                        partial.unlink()
                        raise BundledAssetError(f"Asset exceeds max_bytes: {entry['id']}")
                    if _sha256_file(partial) != str(entry["sha256"]).lower():
                        partial.unlink()
                        raise BundledAssetError(f"Asset SHA-256 mismatch: {entry['id']}")
                    partial.replace(destination)
                    written.append(destination)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    try:
        written = fetch_bundled_assets(args.config)
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        print(f"BUNDLED ASSET FETCH FAILED: {error}", file=sys.stderr)
        return 1
    for path in written:
        print(f"verified: {path}")
    print(f"BUNDLED ASSETS READY: {len(written)} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
