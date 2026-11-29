# Retired source-reference archives

**Decision date:** 2026-11-29  
**Status:** Removed from the current Leo source package

## J.A.R.V.I.R

- Archive: `source_refs/J.A.R.V.I.R.zip`
- Historical SHA-256: `ad07e171884c9d01e256a76944ce337b630b3c30e658e0161f513613c70e6331`
- Action: removed from the current Leo source tree. Its checksum manifest entry and the `source_refs/` directory were removed with it.
- Runtime/build status: the application, Flutter/Rust runtime, Android and Windows build pipelines do not consume this ZIP. The old migration register and planning/audit records remain as historical documentation only.

## NEXUS

- Archive: `source_refs/NEXUS-Beta-1.6.zip`
- Status: already removed from the current Leo source package under the earlier owner decision; no archive is retained.

## Safety checks

`scripts/verify_sources.py` now acts as a repository guard. It scans the current source tree (excluding generated/build/cache folders) and fails if either retired archive is reintroduced anywhere in the repository. CI and the manual production-release workflow continue to run this check.

This change removes the files from the current source package; it does not rewrite previous Git commits, previously downloaded ZIPs, or backups outside this working tree. Historical references in old work logs are retained so past test claims are not silently rewritten. Any upstream license/notice obligations for actual code or assets copied into Leo must still be honored independently of whether the original archive is stored here.
