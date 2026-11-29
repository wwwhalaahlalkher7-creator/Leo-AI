# Leo production Release process

## Build policy

- CI and the production Release workflow both build Android ARM64 in Flutter `Release` mode and sign trusted builds with the same production keystore. The resulting APKs must pass `apksigner verify` and the app ID check for `ai.leo.app`.
- Pull Request CI and manual CI runs from non-main refs build an unsigned qualification APK. Production signing secrets are exposed only to CI running on `refs/heads/main`; unsigned qualification artifacts are not distributable or update-compatible release artifacts.
- Android Debug variants are disabled in Gradle; there is no debug-key fallback.
- Windows Release is packaged as a portable x64 ZIP containing the Flutter Release runner, Leo native DLL and required notices. The native DLL must pass its export/load smoke test; the final ZIP is reopened and checked for required entries, safe paths, duplicate names and readable contents, then extracted and launched for a process-start smoke test before upload.
- Android artifacts are clean-installed and launched on an API 35 x86_64 Google APIs emulator with ARM64 ABI translation before upload. This is an automated startup smoke test, not a substitute for the documented physical-device/model-inference qualification.
- CI always runs repository validation and bridge generation. Python contract tests, Dart/Flutter checks and Rust checks then run as independent quality tracks; each track continues through its own checks so one failure does not hide the remaining results. A dedicated quality gate must confirm that every track succeeded before either platform build can start. No changed-path detection is used.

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
5. Run the workflow from the canonical version tag. The workflow validates the tag/commit, runs all quality tracks in parallel, and waits for their aggregate gate. Only then does it build Android ARM64 and Windows x64 in parallel, verify signing/package integrity, clean-install and launch Android on the API 35 emulator, and extract/launch the Windows package. It publishes only after every gate succeeds; the Release is created as a normal (not draft or prerelease) release with notes extracted from `config/VERSION`.
6. Review the published APK, Windows archive, `SHA256SUMS.txt` and `ANDROID_SIGNING_CERTIFICATE_SHA256.txt`. CI and Release both compare the APK signer fingerprint against the certificate attached to the production keystore alias; their recorded fingerprints should also match.

A CI qualification artifact is not itself a public Release and does not satisfy physical-device qualification. Automated source/build checks do not prove device-level launch, model inference, offline behavior or lifecycle stability; the required clean-install/upgrade and device matrix remains a separate acceptance step.
