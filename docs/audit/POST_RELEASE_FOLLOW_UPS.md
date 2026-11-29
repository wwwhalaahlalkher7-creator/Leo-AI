# Post-Release follow-ups — mandatory reminders

**Created:** 2026-11-29  
**Applies to:** Leo v1.0.0 first public Release and the work immediately after it  
**Status:** Deferred by explicit owner decision; these items are not marked complete.

This file keeps intentionally postponed work visible so it is not lost during the first Release. It does not waive the work or claim that the relevant reviews have passed.

## 1. Repair the CI formatting workflow

**Priority:** High  
**Decision:** Leave unchanged until after the first real Release.

The current `.github/workflows/ci.yml` full-stack job runs `dart format .` before `dart format --output=none --set-exit-if-changed .`. On `main`, it can also commit and push the resulting formatting changes automatically. This makes the later check less useful as a detector of formatting drift and gives CI write access to the repository.

After the first Release:

- [ ] Remove the mutating `dart format .` step from CI.
- [ ] Keep the non-mutating format check as the gate.
- [ ] Remove the CI auto-commit/auto-push steps and reduce workflow permissions to read-only unless a specific job needs more.
- [ ] Add a clear developer command or pre-commit check for applying formatting locally.
- [ ] Confirm the generated Flutter Rust Bridge outputs are reproducible and committed only through an intentional change.

## 2. Complete the security and privacy review

**Priority:** High  
**Decision:** Explicitly deferred until after the first public Release (2026-11-29).

After the first Release, complete and document the threat-model/privacy review covering:

- [ ] GGUF and optional voice/model import paths, malformed files, integrity checks and resource exhaustion.
- [ ] Chat history, memory database, encrypted backups, secure-storage keys, rotation, deletion and recovery.
- [ ] Agent task checkpoints, skill import/learning, untrusted skill content and tool proposals.
- [ ] Capability broker, OS permissions, user approvals, native FFI boundaries and external application handoffs.
- [ ] Sensitive information in logs, crash reports, diagnostics, benchmark records and support attachments.
- [ ] Clear user-facing disclosure of local storage, optional external integrations, data export/deletion and backup limitations.
- [ ] Record findings, severity, evidence, fixes and any accepted residual risks in a dated audit report.

Until completed, do not state that Leo has passed a full source-level security or privacy audit.

## 3. Explain and decide the skill lifecycle scope

**Priority:** Medium  
**Decision:** Explain the current implementation and proposed completion after the first Release.

After Release, prepare a focused comparison between the current skill lifecycle implementation and the original product plan. In particular explain that the current `verified` state is a user-confirmed completion marker, not an automatic proof that every validation scenario ran; validation examples are not necessarily executed test suites; and rollback/version-history behavior may be incomplete.

- [ ] Present the implemented behavior and its limitations in plain language to the owner.
- [ ] Decide whether executable skill tests and version rollback belong in the next feature release.
- [ ] Update user-facing labels, documentation and roadmap promises to match the implemented behavior.
- [ ] Add regression tests for any behavior selected for completion.

