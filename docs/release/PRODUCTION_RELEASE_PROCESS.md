# Leo production Release process

## Build policy

- The app is built in Flutter `Release` mode for both platforms. Android Debug variants are disabled in Gradle; Windows Visual Studio/CMake configuration lists are restricted to `Release`; native Windows and Android builds use Release configuration. Qualification CI and production packaging do not create or publish Debug artifacts.
- Android qualification builds may be unsigned when running on pull requests or normal CI events. They are not public release files.
- A public Android Release must use the production keystore and must pass `apksigner verify`; there is no debug-key fallback.
- Windows Release is packaged as a portable x64 ZIP containing the Flutter Release runner, Leo native DLL and required notices.
- The public release workflow refuses to run unless `config/RELEASE_CHANNEL` is `RELEASE` and the selected tag exactly matches `config/VERSION`. The final Android application ID is `ai.leo.app`; the former Alpha package ID `ai.leo.leo_app` is a separate app identity and does not receive in-place updates or private-data migration.

## GitHub Actions secrets for Android

Before using `.github/workflows/release.yml`, create these GitHub repository secrets (the current workflow reads repository-level secrets):

- `LEO_ANDROID_KEYSTORE_BASE64`: base64-encoded production `.jks`/`.keystore` file.
- `LEO_ANDROID_STORE_PASSWORD`: keystore password.
- `LEO_ANDROID_KEY_ALIAS`: production key alias.
- `LEO_ANDROID_KEY_PASSWORD`: production key password.

The workflow writes the keystore only to the ephemeral runner's temporary directory and removes it automatically when the runner is destroyed. Never commit the keystore, key properties, passwords or decoded key file.

## Release sequence

1. Finish the required checklist in `docs/audit/RELEASE_EXPERIENCE_REQUIRED.md`.
2. Set `config/RELEASE_CHANNEL` to `RELEASE`, synchronize `config/version_policy.json`, update `CHANGELOG.md`, and make sure `config/VERSION` and `pubspec.yaml`/Cargo versions agree.
3. Create and push the matching version tag from the exact reviewed commit.
4. Run the manual **Leo Production Release** workflow, enter the exact tag, and keep the GitHub Release as a draft for review first.
5. Verify the Android signature/application ID and both platform packages, then review the generated SHA-256 manifest and release notes.
6. Publish the draft only after the final review.

A successful CI qualification artifact is not itself a public Release and does not satisfy physical-device qualification that was explicitly deferred until after the first Release.
