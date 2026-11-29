# Leo production Release process

## Build policy

- CI and the production Release workflow both build Android ARM64 in Flutter `Release` mode and sign trusted builds with the same production keystore. The resulting APKs must pass `apksigner verify` and the app ID check for `ai.leo.app`.
- Pull Request CI and manual CI runs from non-main refs build an unsigned qualification APK. Production signing secrets are exposed only to CI running on `refs/heads/main`; unsigned qualification artifacts are not distributable or update-compatible release artifacts.
- Android Debug variants are disabled in Gradle; there is no debug-key fallback.
- Windows Release is packaged as a portable x64 ZIP containing the Flutter Release runner, Leo native DLL and required notices.
- CI always runs the repository validation, bridge generation, Flutter/Rust checks and both platform builds. It does not use changed-path detection to skip jobs. Quality checks and platform builds run in parallel after the shared generated bridge is ready.

## Version source of truth

`config/VERSION` is the only source for the public version, platform build number and release notes. Its format is:

```text
vMAJOR.MINOR.PATCH+BUILD

# Release heading
# - Feature or change
# - Fix or compatibility note
```

The public Git tag is `vMAJOR.MINOR.PATCH`; the build number remains Flutter/platform build metadata. Only blank lines and `#` comment lines may follow the version value. `scripts/sync_version.py` copies the version into `apps/leo_app/pubspec.yaml`, the Cargo workspace and `config/version_policy.json`, and `config/voice_eval_template.json`'s version stamp. The old `config/BUILD_NUMBER` file is not used.

## GitHub Actions secrets for Android

Create these repository secrets for both trusted CI builds and production Release builds:

- `LEO_ANDROID_KEYSTORE_BASE64`: base64-encoded production `.jks`/`.keystore` file.
- `LEO_ANDROID_STORE_PASSWORD`: keystore password.
- `LEO_ANDROID_KEY_ALIAS`: production key alias.
- `LEO_ANDROID_KEY_PASSWORD`: production key password.

The workflows write the keystore only to the ephemeral runner's temporary directory. Never commit the keystore, key properties, passwords or decoded key file. CI never exposes these secrets to Pull Request workflows.

## Release sequence

1. Complete the required checklist in `docs/audit/RELEASE_EXPERIENCE_REQUIRED.md`.
2. Set `config/RELEASE_CHANNEL` to `RELEASE`, update the version/build line and release-note comments in `config/VERSION`, then run `python scripts/sync_version.py` and `python scripts/check_version.py`.
3. Commit the reviewed source and create/push the matching public tag from that exact commit: `vMAJOR.MINOR.PATCH` (the `+BUILD` suffix is not part of the tag).
4. Open **Leo Production Release** in GitHub Actions and run it from the version tag. If the UI only offers branches, run it from the branch only after the matching version tag has been pushed and only when that branch points to the exact same commit. The workflow does not ask for a separately typed release tag; it derives the tag, version, build number and release notes from `config/VERSION`, then refuses to publish unless the canonical tag points to the workflow commit.
5. Keep the GitHub Release as a draft for final human review. The workflow builds signed Android ARM64 and portable Windows x64 packages, verifies signatures and checksums, and publishes the release notes extracted from `config/VERSION`.
6. Compare `ANDROID_SIGNING_CERTIFICATE_SHA256.txt` from CI and Release artifacts to confirm that both Android builds use the same signing identity. Review the APK, Windows archive and `SHA256SUMS.txt` before publishing the draft.

A CI qualification artifact is not itself a public Release and does not satisfy physical-device qualification that has been explicitly deferred.
