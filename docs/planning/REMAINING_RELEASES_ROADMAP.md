# Leo AI — Remaining milestones and release sequence

**Current source:** Leo Alpha `v0.30.0` / `ALPHA`  
**Application:** Leo  
**Targets:** Android and Windows  
**Plan revision:** 2026-11-29  
**Status:** v0.30.0 Alpha integration-freeze work is active. Android and Windows CI builds have passed on the preceding v0.27.0 baseline (workflow run [46263304074](https://github.com/wwwhalaahlalkher7-creator/Leo-AI/actions/runs/46263304074)); physical-device/host qualification is deliberately deferred until after the first `v1.0.0` RELEASE by the user's approved schedule change. The successful CI run is build evidence, not platform qualification.

## Delivered through v0.27.0

The workspace includes the v0.26.0 memory privacy controls plus v0.27.0 runtime/conversation resilience: actual loaded-context diagnostics, whole-turn application-side compaction with system-policy pinning, dynamic output allowances for chat/agent continuation/recovery, opt-in metadata-only runtime benchmarks, native nonblocking model-session operations, a memory reserve check, and a Rust-to-C++ pending-cancellation handshake. Exact boundaries and unverified platform checks are recorded in the v0.27.0 work log and validation report.

## Approved execution-order change — 2026-11-29

The user has explicitly postponed the original `v0.28.0` Android qualification and `v0.29.0` Windows qualification milestones until **after the first `v1.0.0` RELEASE**. They are deferred, not cancelled or marked complete.

Their identifiers remain in the roadmap for traceability, but after `v1.0.0` has been released they are post-release qualification workstream IDs only. They must not cause the public application version to move backwards from `v1.x` to `v0.28` or `v0.29`; any post-release code correction follows the normal `v1.x` version policy. Reports and evidence must clearly separate CI build success from physical platform qualification.

## Current execution order

| Order | Milestone | Status | Delivery boundary |
|---:|---|---|---|
| 1 | **v0.30.0 — Alpha integration freeze** | **ACTIVE** | Integrate the v1.0.0 baseline, run the automated pipeline and required dependency/license, offline, accessibility and performance checks, and prepare the Beta handoff. The full security/privacy review is deferred until after the first public Release. |
| 2 | **v1.0.0 — BETA entry, then RELEASE** | NEXT | Feature freeze, automated regression and release preparation. The release documentation must disclose that real-device/host qualification remains pending. |
| 3 | **Deferred v0.28.0 — Android qualification** | DEFERRED until after RELEASE | Complete the two-device Android matrix, including real GGUF inference, memory, voice, permissions, offline, storage/recovery and upgrade/uninstall behavior. |
| 4 | **Deferred v0.29.0 — Windows qualification** | DEFERRED until after RELEASE | Complete supported-host tests for DLL loading, local inference, model/voice storage, file picker, OS handoffs, secure storage and task/skill recovery. |

## v0.30.0 — Alpha integration freeze (active)

The milestone is an integration, evidence and release-readiness pass—not a new feature cycle. It must:

1. Reconcile the implemented application against the v1.0.0 product baseline and identify any missing, stubbed, misleading or unsafe behavior.
2. Pass the complete automated CI pipeline on the v0.30.0 source: foundation, full-stack, Android ARM64 Release qualification build and Windows x64 Release/native packaging.
3. Record the full threat-model/security/privacy review as deferred until after the first public Release; its detailed scope is maintained in `docs/audit/POST_RELEASE_FOLLOW_UPS.md`. Do not treat v0.30.0 functional tests as a completed security audit.
4. Review every direct and transitive dependency for license, maintenance status, toolchain compatibility and package-size impact; update the dependency/license registers where evidence requires it. Security/privacy assessment remains in the post-Release review.
5. Review offline-first behavior and failure messaging so no online action is represented as completed while offline.
6. Review Arabic/English localization, accessibility semantics, keyboard/focus behavior and responsive UI at source/widget-test level.
7. Review context budgeting, cancellation, memory pressure, benchmark behavior and retention controls, and the functional correctness of memory backup/restore and recovery. This is not a substitute for the deferred security/privacy review.
8. Review APK/Windows artifact contents, checksums, architecture constraints and packaging reproducibility. Production signing remains in the RELEASE stage.
9. Produce a release-blocker ledger and explicit handoff report separating verified, CI-qualified, source-reviewed and deferred/unverified items.

### v0.30.0 pre-release acceptance

- [ ] Version/channel/build metadata and lockfiles are synchronized.
- [ ] Python source/architecture contracts pass.
- [ ] Flutter Rust Bridge generation and generated-output checks pass.
- [ ] Dart format, Flutter analyze and Flutter tests pass.
- [ ] Rust format, workspace tests, target checks and Clippy pass.
- [ ] Android ARM64 Release APK builds and pass all ELF/ABI/packaging/checksum verifiers.
- [ ] Windows x64 native DLL and Flutter Release application build and package successfully.
- [ ] Full security/privacy review is explicitly recorded as deferred until after the first public Release; its mandatory follow-up scope is retained in `docs/audit/POST_RELEASE_FOLLOW_UPS.md` and it is not represented as passed.
- [ ] Dependency/license and third-party package-size review is recorded.
- [ ] Offline, accessibility/localization, runtime resilience, memory/backup/recovery and artifact-integrity reviews have evidence or explicitly tracked exceptions.
- [ ] Release-blocker ledger has an owner/decision for every open issue; no known data-loss, privilege-bypass, misleading-success or build-blocking defect is hidden.
- [ ] The v1.0.0 handoff and release documentation explicitly state that physical Android/Windows qualification is deferred.

**v0.30.0 is not allowed to claim `PLATFORM QUALIFIED`.** The CI build jobs prove the relevant artifacts compile/package on their pinned runners, not that the app has passed real-device/host runtime tests.

## Deferred v0.28.0 — Android qualification (post-release)

The original Android protocol remains authoritative: `docs/testing/ANDROID_QUALIFICATION_PROTOCOL.md`. It requires at least two materially different ARM64 Android devices and evidence for installation/upgrade/uninstall, local GGUF import and inference, context/cancellation/low-memory behavior, encrypted memory and backup/key recovery, durable task/skill recovery, offline voice, permission revocation, OS handoffs and lifecycle behavior. Store a redacted report under `docs/audit/` after the tests actually run.

## Deferred v0.29.0 — Windows qualification (post-release)

Complete host qualification on supported Windows versions and hardware. Cover x64 DLL discovery/loading, local inference, memory/context/cancellation, model and voice storage, file picker and safe OS handoffs, secure-storage lifecycle, encrypted memory/backup, task/skill recovery, clean install/upgrade/uninstall and lifecycle/resource-pressure behavior. Store a redacted report under `docs/audit/` after the tests actually run.

## v1.0.0 — First coherent application and Beta/Release path

`v1.0.0` remains the first integrated Leo application built for Android and Windows. The successful CI run on 2026-11-29 established that both platform pipelines can produce qualification artifacts on the preceding source baseline. The v0.30.0 run must repeat those checks after the versioned changes. Because physical qualification has been deferred by explicit decision, neither the Beta nor Release notes may describe Android/Windows as platform-qualified; the post-release device/host workstreams remain visible risks and follow-up obligations.

## Beta cycle

- Change `RELEASE_CHANNEL` to `BETA` only for the exact v0.30.0-reviewed contents; feature work is frozen by default.
- Run the full automated regression suite, packaging/architecture/checksum checks, dependency/license checks and all reproducible offline/runtime tests available in CI. Full security/privacy review remains deferred until after the first public Release and must not be pulled back into the Beta/Release gates without a new owner decision.
- Any patch/minor change follows the version policy and repeats the affected gates.
- Record physical Android/Windows qualification as deferred, not passed. Any release decision taken before those tests is an explicit schedule exception and must disclose the unverified device/host behavior in the release documentation.

## Release cycle

The `RELEASE` channel covers final brand/icon locking, completion of the mandatory `docs/audit/RELEASE_EXPERIENCE_REQUIRED.md` checklist, production Android and Windows packaging, signing, signature/checksum verification, clean-install smoke checks that are available, release notes and publication. Never include signing keys in the repository or CI artifacts. The release report must keep the deferred platform qualification visible until the v0.28/v0.29 workstreams are completed after release.

## Remaining work count

- **1 active Alpha milestone:** `v0.30.0` integration freeze.
- **2 deferred post-release qualification workstreams:** original IDs `v0.28.0` Android and `v0.29.0` Windows.
- **1 first integrated application milestone:** `v1.0.0` Beta/Release path.
- **Beta correction releases:** as needed, following `v1.x` patch/minor rules.

This remains a gated plan. A milestone is not complete because a UI or source implementation exists; evidence must be attached, and no source/CI result may be presented as a physical-device result.

## Historical progress notes

- **2026-11-18:** Android qualification preparation began: NDK pinning, generated-runner validation and a two-device protocol. This was preparation only.
- **2026-11-25:** The lockfile/locked-resolution policy was added; the lockfile absence noted at that time was later resolved.
- **2026-11-28:** Flutter `pubspec.lock` and workspace `Cargo.lock` were integrated and the bootstrap workflow was retired in favor of the main CI workflow.
- **2026-11-29:** GitHub Actions run [46263304074](https://github.com/wwwhalaahlalkher7-creator/Leo-AI/actions/runs/46263304074) passed `foundation`, `full-stack`, Android ARM64 debug/release qualification build, and Windows x64 native/debug application jobs. This is CI build qualification on the run's source, not physical platform qualification. The user-approved schedule change deferred v0.28 and v0.29 until after the first RELEASE and activated v0.30.
