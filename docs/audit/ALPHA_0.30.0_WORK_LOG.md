# Leo Alpha v0.30.0 — Integration freeze kickoff

**Date:** 2026-11-29  
**Status:** IN PROGRESS  
**Source version:** `v0.30.0 / ALPHA`  
**Previous source baseline:** `v0.27.0 / ALPHA`

## Approved milestone order

The user approved deferring the original `v0.28.0` Android and `v0.29.0` Windows physical qualification milestones until after the first `v1.0.0 RELEASE`. v0.30.0 is now the active Alpha integration-freeze milestone. The deferred workstreams remain open and must never be reported as passed. Their numeric IDs are for traceability and cannot downgrade the public version after the project enters v1.x.

## Existing CI evidence at kickoff

GitHub Actions run [46263304074](https://github.com/wwwhalaahlalkher7-creator/Leo-AI/actions/runs/46263304074) completed successfully on 2026-11-29. Observed successful jobs:

- `foundation`
- `full-stack`
- Android ARM64 debug + release qualification build
- Windows x64 native backend + Flutter debug application build

This run was produced before the v0.30.0 version transition. It is evidence that the preceding source baseline builds on both CI runners, not evidence that the v0.30.0 source has already passed a new run and not evidence of physical-device/host qualification.

## Version transition

- Public source version advanced from `v0.27.0` to `v0.30.0` under the explicit milestone-sequence exception in `config/version_policy.json`.
- Skipped IDs: `v0.28.0` (Android physical qualification) and `v0.29.0` (Windows physical qualification), both deferred until after first RELEASE.
- Channel remains `ALPHA`.
- Platform build number advanced from `4` to `5` for the next installable artifact.

## Kickoff limitations

No v0.30.0 CI run has yet been observed at this kickoff. No physical Android or Windows host tests have been run as part of this milestone kickoff. No threat-model, full dependency/license or complete release-blocker review is claimed complete merely by creating this plan.

## Next work

Execute the milestone in `docs/planning/milestones/v0.30.0_ALPHA_INTEGRATION_FREEZE.md`, attach evidence to a validation report, then update the roadmap with actual results.
