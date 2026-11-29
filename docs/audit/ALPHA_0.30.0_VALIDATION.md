# Leo Alpha v0.30.0 — Kickoff validation report

**Date:** 2026-11-29  
**Version/channel:** `v0.30.0 / ALPHA`  
**Flutter package/build:** `0.30.0+5`  
**Status:** IN PROGRESS — planning/version transition verified; full v0.30.0 CI and product audit still pending. Security/privacy review is owner-deferred until after the first public Release.

## Owner-approved amendments — 2026-11-29

- The current Android and Windows CI pipelines now build Release configurations only. The Debug artifacts mentioned in the historical run below are from the old v0.27.0 workflow and are not current policy.
- The confirmed public Android application ID is `ai.leo.app`.
- The full security/privacy review is deferred until after the first public Release and tracked in `docs/audit/POST_RELEASE_FOLLOW_UPS.md`.
- The app declares Arabic as its only UI locale; existing English strings/content are retained without claiming a complete English localization.
- The owner confirmed Leo as an independent first-party project. No separate internal-project license or attribution is required; independent third-party notices remain mandatory.

## Checks run in the authoring workspace

| Check | Result | Boundary |
|---|---|---|
| `python scripts/check_version.py` | PASS | `config/VERSION`, channel, pubspec, Cargo workspace and changelog synchronized. |
| `python scripts/check_version.py --previous v0.27.0 --kind milestone --next v0.30.0` | PASS | Exact skip is allowed only by the explicit policy exception documenting deferred v0.28/v0.29. |
| `python scripts/verify_sources.py` | PASS | The retained J.A.R.V.I.R reference archive matches its pinned SHA-256. The owner-authored internal prototype archive was intentionally removed from the current tree by owner decision; it is not a distribution dependency. |
| `python scripts/check_dependency_lockfiles.py` | PASS | Cargo.lock: 130 packages; pubspec.lock: 129 packages; six Leo workspace crates and native/runtime dependencies verified. |
| Python source/architecture suite | **238/238 PASS** | `python -m unittest discover -s scripts/tests -q`. |
| Python scripts syntax | PASS | `python -m compileall -q scripts`. |
| JSON/TOML/CI YAML parsing | PASS | Repository JSON/TOML files and `.github/workflows/ci.yml` parsed successfully. |

## Previously observed CI baseline (not the v0.30.0 commit)

GitHub Actions run [46263304074](https://github.com/wwwhalaahlalkher7-creator/Leo-AI/actions/runs/46263304074) passed all four jobs on the preceding `v0.27.0` source baseline:

- Foundation checks.
- Full-stack Flutter/Rust/FRB checks.
- Android ARM64 debug and release qualification APK build.
- Windows x64 native backend and Flutter debug application build.

This confirms that the preceding source baseline built on the pinned CI runners. A fresh CI run against the v0.30.0 source is required before v0.30.0 can be CI-qualified.

## Not yet verified / still open

- Flutter/Dart format, analyze and widget tests were not run locally in this authoring workspace.
- Rust format, tests, target checks and Clippy were not run locally here.
- No Android NDK or Windows MSVC build was run locally; only the previous GitHub Actions run provides build evidence.
- No real Android device or Windows host validation has been run as part of this kickoff. These are explicitly deferred until after the first `v1.0.0 RELEASE`.
- The separate internal-prototype ownership decision is resolved by the owner. A complete generated transitive third-party dependency/license report, threat-model review, accessibility review, offline regression review, performance and package-size assessment, and release-blocker triage are not yet complete. The full security/privacy review remains deferred until after the first public Release by owner decision.

## Decision

The v0.30.0 planning/version transition is synchronized and the Python source-contract suite passes. The milestone remains **IN PROGRESS**. It is not yet source/CI/platform qualified as a whole. Do not change the status to complete until the acceptance criteria in `docs/planning/milestones/v0.30.0_ALPHA_INTEGRATION_FREEZE.md` have evidence attached.
