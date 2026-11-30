from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ReleasePipelineContractTests(unittest.TestCase):
    def test_android_public_package_id_is_confirmed_everywhere(self):
        gradle = (ROOT / "apps/leo_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
        runner = (ROOT / "scripts/verify_android_runner.py").read_text(encoding="utf-8")
        activity = ROOT / "apps/leo_app/android/app/src/main/kotlin/ai/leo/app/MainActivity.kt"
        self.assertIn('namespace = "ai.leo.app"', gradle)
        self.assertIn('applicationId = "ai.leo.app"', gradle)
        self.assertIn('ai\\.leo\\.app', runner)
        self.assertIn('variant\\.buildType\\s*==\\s*\"debug\"', runner)
        self.assertIn('variant\\.enable\\s*=\\s*false', runner)
        self.assertTrue(activity.is_file())
        self.assertIn("package ai.leo.app", activity.read_text(encoding="utf-8"))
        self.assertFalse((ROOT / "apps/leo_app/android/app/src/main/kotlin/ai/leo/leo_app/MainActivity.kt").exists())

    def test_android_release_never_uses_debug_signing(self):
        gradle = (ROOT / "apps/leo_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
        self.assertNotIn('signingConfigs.getByName("debug")', gradle)
        for name in (
            "LEO_ANDROID_KEYSTORE_PATH",
            "LEO_ANDROID_STORE_PASSWORD",
            "LEO_ANDROID_KEY_ALIAS",
            "LEO_ANDROID_KEY_PASSWORD",
        ):
            self.assertIn(name, gradle)
        self.assertIn("hasCompleteReleaseSigning", gradle)
        self.assertIn('variant.buildType == "debug"', gradle)
        self.assertIn("variant.enable = false", gradle)
        build = (ROOT / "scripts/build_android_app.sh").read_text(encoding="utf-8")
        self.assertIn("flutter build apk --release", build)
        self.assertNotIn("--debug", build)
        self.assertNotIn("BUILD_MODE", build)
        prepare = (ROOT / "scripts/prepare_android_runner.sh").read_text(encoding="utf-8")
        self.assertIn("configure_android_release_gradle.py", prepare)
        self.assertIn("src/debug/AndroidManifest.xml", prepare)
        self.assertIn("rm -f", prepare)
        self.assertFalse((ROOT / "apps/leo_app/android/app/src/debug/AndroidManifest.xml").exists())

    def test_both_ci_platforms_build_release_only(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("flutter build windows --release", workflow)
        self.assertNotIn("flutter build windows --debug", workflow)
        self.assertNotIn("app-debug.apk", workflow)
        self.assertIn("leo-android-arm64-", workflow)
        self.assertIn("unsigned-qualification", workflow)
        self.assertIn("verify_android_release_artifact.py", workflow)
        self.assertIn("leo-windows-x64-release-qualification", workflow)
        self.assertIn("package_windows_release.ps1", workflow)
        package_script = (ROOT / "scripts/package_windows_release.ps1").read_text(encoding="utf-8")
        self.assertIn("runner/Release", package_script)
        self.assertIn("Leo-Windows-x64.zip", package_script)
        self.assertIn("leo_llama_backend.dll", package_script)
        windows_prepare = (ROOT / "scripts/prepare_windows_runner.ps1").read_text(encoding="utf-8")
        windows_configurator = (ROOT / "scripts/configure_windows_release_cmake.py").read_text(encoding="utf-8")
        self.assertIn("configure_windows_release_cmake.py", windows_prepare)
        self.assertIn('CMAKE_CONFIGURATION_TYPES "Release"', windows_configurator)
        self.assertIn("CONFIGURATION_BLOCK_START_RE", windows_configurator)
        self.assertIn('set(CMAKE_BUILD_TYPE "Release"', windows_configurator)
        self.assertIn("Release-only CMake configuration", windows_configurator)
        native_windows = (ROOT / "scripts/build_windows_native.ps1").read_text(encoding="utf-8")
        self.assertIn("-DCMAKE_CONFIGURATION_TYPES=Release", native_windows)
        self.assertIn("cmake --build $BuildDir --config Release", native_windows)

    def test_android_scaffold_reapplies_release_policy_without_debug_signing(self):
        template = '''plugins {
    id("com.android.application")
    id("dev.flutter.flutter-gradle-plugin")
}

android {
    namespace = "ai.leo.app"
    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            gradle_file = Path(tmp) / "build.gradle.kts"
            gradle_file.write_text(template, encoding="utf-8")
            subprocess.run(
                [
                    "python",
                    str(ROOT / "scripts/configure_android_release_gradle.py"),
                    str(gradle_file),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            configured = gradle_file.read_text(encoding="utf-8")
            app_gradle = (ROOT / "apps/leo_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
            self.assertIn('applicationId = "ai.leo.app"', app_gradle)
            self.assertNotIn('signingConfig = signingConfigs.getByName("debug")', configured)
            self.assertIn('signingConfig = signingConfigs.getByName("release")', configured)
            self.assertIn('variant.buildType == "debug"', configured)
            before = configured
            subprocess.run(
                [
                    "python",
                    str(ROOT / "scripts/configure_android_release_gradle.py"),
                    str(gradle_file),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(gradle_file.read_text(encoding="utf-8"), before)

    def test_public_release_workflow_uses_unified_version_metadata_and_signed_ci(self):
        workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        gate = (ROOT / "scripts/release_gate.py").read_text(encoding="utf-8")
        metadata = (ROOT / "scripts/version_metadata.py").read_text(encoding="utf-8")

        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotIn("inputs.release_tag", workflow)
        self.assertIn("release_tag: ${{ steps.gate.outputs.tag }}", workflow)
        self.assertIn("python scripts/sync_version.py", workflow)
        self.assertIn("python scripts/release_gate.py", workflow)
        self.assertIn("--github-ref", workflow)
        self.assertIn("GH_TOKEN:", workflow)
        self.assertIn("LEO_ANDROID_KEYSTORE_BASE64", workflow)
        self.assertIn("apksigner", workflow)
        android_verifier = (ROOT / "scripts/verify_android_release_artifact.py").read_text(encoding="utf-8")
        self.assertIn("ai.leo.app", android_verifier)
        self.assertIn("softprops/action-gh-release@v2", workflow)
        self.assertIn("draft: false", workflow)
        self.assertIn("prerelease: false", workflow)
        self.assertNotIn("inputs.draft", workflow)
        self.assertNotIn("inputs.prerelease", workflow)
        self.assertIn("python scripts/version_metadata.py --release-notes", workflow)
        self.assertNotIn("CHANGELOG.md", workflow)
        self.assertIn("python scripts/sync_version.py", ci)
        self.assertIn("LEO_ANDROID_KEYSTORE_BASE64", ci)
        self.assertIn("apksigner", ci)
        self.assertIn("github.ref == 'refs/heads/main'", ci)
        self.assertIn("github.ref != 'refs/heads/main'", ci)
        self.assertIn("leo-android-arm64", ci)
        self.assertIn("leo-windows-x64", ci)
        self.assertIn("actions/cache@v4", ci)
        self.assertIn("actions/cache@v4", workflow)
        self.assertIn("release_notes", metadata)
        self.assertIn("REQUIRED_ASSETS", gate)
        # CI and Release sign trusted builds with the same production secret names.
        for name in (
            "LEO_ANDROID_KEYSTORE_BASE64",
            "LEO_ANDROID_STORE_PASSWORD",
            "LEO_ANDROID_KEY_ALIAS",
            "LEO_ANDROID_KEY_PASSWORD",
        ):
            self.assertIn(name, workflow)
            self.assertIn(name, ci)
        self.assertIn("python -m unittest discover -s scripts/tests -v", workflow)
        flutter_quality = (ROOT / "scripts/run_flutter_quality.sh").read_text(encoding="utf-8")
        rust_quality = (ROOT / "scripts/run_rust_quality.sh").read_text(encoding="utf-8")
        self.assertIn("run_flutter_quality.sh", workflow)
        self.assertIn("run_rust_quality.sh", workflow)
        self.assertIn("dart format --output=none --set-exit-if-changed .", flutter_quality)
        self.assertIn("flutter analyze --fatal-infos", flutter_quality)
        self.assertIn("flutter test --reporter compact", flutter_quality)
        self.assertIn("cargo test --workspace --locked", rust_quality)
        self.assertNotIn("dart format .", workflow)


    def test_ci_and_release_gate_all_quality_tracks_before_any_platform_build(self):
        ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")

        for job in ("quality-contracts", "quality-flutter", "quality-rust"):
            self.assertIn(f"  {job}:\n", ci)
        self.assertIn("needs: [quality-contracts, quality-flutter, quality-rust]", ci)
        self.assertIn("if: always()", ci)
        self.assertIn("${{ needs.quality-contracts.result }}", ci)
        self.assertIn("${{ needs.quality-flutter.result }}", ci)
        self.assertIn("${{ needs.quality-rust.result }}", ci)
        self.assertIn("needs: [foundation, generate-bridge, quality-gate]", ci)

        for job in (
            "release-quality-contracts",
            "release-quality-flutter",
            "release-quality-rust",
        ):
            self.assertIn(f"  {job}:\n", release)
        self.assertIn(
            "needs: [release-quality-contracts, release-quality-flutter, release-quality-rust]",
            release,
        )
        self.assertIn("if: always()", release)
        self.assertIn("needs: [validate-release, generate-bridge, release-quality-gate]", release)
        self.assertIn(
            "needs: [validate-release, release-quality-gate, android-release, windows-release]",
            release,
        )

        flutter_runner = (ROOT / "scripts/run_flutter_quality.sh").read_text(encoding="utf-8")
        rust_runner = (ROOT / "scripts/run_rust_quality.sh").read_text(encoding="utf-8")
        for command in (
            "dart format --output=none --set-exit-if-changed .",
            "flutter analyze --fatal-infos",
            "flutter test --reporter compact",
        ):
            self.assertIn(command, flutter_runner)
        for command in (
            "cargo fmt --all -- --check",
            "cargo test --workspace --locked",
            "--target aarch64-linux-android --locked",
            "--target x86_64-pc-windows-msvc --locked",
            "cargo clippy --workspace --all-targets --locked -- -D warnings",
        ):
            self.assertIn(command, rust_runner)
        self.assertIn('run_check "Flutter tests"', flutter_runner)
        self.assertIn('run_check "Rust Clippy"', rust_runner)

    def test_android_release_checks_signer_against_the_selected_keystore_alias(self):
        verifier = (ROOT / "scripts/verify_android_release_artifact.py").read_text(encoding="utf-8")
        self.assertIn("Production keystore alias inspection", verifier)
        self.assertIn("APK signing certificate does not match", verifier)
        self.assertIn("ANDROID_SIGNING_CERTIFICATE_SHA256.txt", verifier)
        self.assertIn("verify_build_checksum", verifier)
        for workflow in ("ci.yml", "release.yml"):
            text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
            self.assertIn("verify_android_release_artifact.py", text)
            self.assertIn("LEO_ANDROID_KEY_ALIAS", text)

    def test_android_arm64_runtime_smoke_runs_before_qualification_artifact_upload(self):
        smoke = (ROOT / "scripts/smoke_android_apk.sh").read_text(encoding="utf-8")
        for command in (
            "adb install",
            "ai.leo.app/.MainActivity",
            "adb shell pidof ai.leo.app",
            "mResumedActivity|topResumedActivity",
            "FATAL EXCEPTION|Fatal signal|UnsatisfiedLinkError|dlopen failed",
        ):
            self.assertIn(command, smoke)
        self.assertIn("unsigned-qualification", smoke)
        self.assertIn("TEMP_KEYSTORE", smoke)
        smoke_runner = (ROOT / "scripts/run_android_emulator_smoke.sh").read_text(encoding="utf-8")
        self.assertIn('ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"', smoke_runner)
        self.assertIn("Expected exactly one Android APK", smoke_runner)
        self.assertIn('"${ROOT_DIR}/scripts/smoke_android_apk.sh"', smoke_runner)

        for workflow, upload_step in (
            ("ci.yml", "Upload Android ARM64 qualification package"),
            ("release.yml", "Upload signed Android Release files"),
        ):
            text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
            self.assertIn("reactivecircus/android-emulator-runner@v2", text)
            self.assertIn("Clean-install and launch Android ARM64 APK on API 35 emulator", text)
            emulator_step = text.split(
                "      - name: Clean-install and launch Android ARM64 APK on API 35 emulator", 1
            )[1].split(f"      - name: {upload_step}", 1)[0]
            self.assertIn("working-directory: ${{ github.workspace }}", emulator_step)
            self.assertIn('script: bash "$GITHUB_WORKSPACE/scripts/run_android_emulator_smoke.sh"', emulator_step)
            self.assertNotIn('find dist/android', emulator_step)
            self.assertLess(
                text.index("Clean-install and launch Android ARM64 APK on API 35 emulator"),
                text.index(upload_step),
            )

    def test_android_emulator_smoke_resolves_apk_from_workspace_not_caller_directory(self):
        helper_source = (ROOT / "scripts/run_android_emulator_smoke.sh").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as temporary:
            temp_root = Path(temporary)
            project = temp_root / "project"
            caller = temp_root / "unrelated-working-directory"
            scripts = project / "scripts"
            apk_dir = project / "dist/android"
            scripts.mkdir(parents=True)
            apk_dir.mkdir(parents=True)
            caller.mkdir()

            helper = scripts / "run_android_emulator_smoke.sh"
            helper.write_text(helper_source, encoding="utf-8")
            expected_apk = apk_dir / "Leo-Android-arm64.apk"
            expected_apk.write_bytes(b"test-apk")
            smoke_recorder = scripts / "smoke_android_apk.sh"
            smoke_recorder.write_text(
                '#!/usr/bin/env bash\nprintf "%s" "$1" > "$(dirname "${BASH_SOURCE[0]}")/received-apk.txt"\n',
                encoding="utf-8",
            )

            result = subprocess.run(
                ["bash", str(helper)],
                cwd=caller,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(str(expected_apk.resolve()), result.stdout)
            self.assertEqual(
                (scripts / "received-apk.txt").read_text(encoding="utf-8"),
                str(expected_apk.resolve()),
            )

    def test_windows_release_zip_is_reopened_and_integrity_checked_before_upload(self):
        package = (ROOT / "scripts/package_windows_release.ps1").read_text(encoding="utf-8")
        self.assertIn("[System.IO.Compression.ZipFile]::OpenRead($ZipPath)", package)
        self.assertIn("duplicate entry names", package)
        self.assertIn("Unsafe path in Windows Release archive", package)
        self.assertIn("leo_app.exe", package)
        self.assertIn("leo_llama_backend.dll", package)
        self.assertIn("licenses/LICENSING_REGISTER.md", package)
        self.assertIn("$Entry.Open()", package)

    def test_windows_packaged_application_is_extracted_and_started_before_upload(self):
        smoke = (ROOT / "scripts/smoke_windows_package.ps1").read_text(encoding="utf-8")
        self.assertIn("Expand-Archive", smoke)
        self.assertIn("Start-Process", smoke)
        self.assertIn("Get-Process -Id", smoke)
        self.assertIn("WINDOWS RUNTIME SMOKE PASSED", smoke)
        self.assertIn("Stop-Process", smoke)
        for workflow, upload_step in (
            ("ci.yml", "Upload Windows x64 qualification package"),
            ("release.yml", "Upload Windows Release package"),
        ):
            text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
            self.assertIn("smoke_windows_package.ps1", text)
            self.assertLess(
                text.index("smoke_windows_package.ps1"),
                text.index(upload_step),
            )

    def test_release_artifacts_are_downloaded_without_checksum_filename_collisions(self):
        workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        self.assertIn("path: dist/source/android", workflow)
        self.assertIn("path: dist/source/windows", workflow)
        self.assertIn("sha256sum --check SHA256SUMS.txt", workflow)
        self.assertIn("unzip -tq dist/source/windows/Leo-Windows-x64.zip", workflow)

    def test_arabic_is_the_only_declared_ui_locale_without_removing_english_copy(self):
        main = (ROOT / "apps/leo_app/lib/main.dart").read_text(encoding="utf-8")
        self.assertIn("supportedLocales: const [Locale('ar')],", main)
        self.assertNotIn("supportedLocales: const [Locale('ar'), Locale('en')]", main)
        # Locale declaration is intentionally narrow; no translation/string purge is part of this change.
        self.assertIn("locale: const Locale('ar')", main)

    def test_temporary_release_checklists_record_explicit_deferrals(self):
        followups = (ROOT / "docs/audit/POST_RELEASE_FOLLOW_UPS.md").read_text(encoding="utf-8")
        experience = (ROOT / "docs/audit/RELEASE_EXPERIENCE_REQUIRED.md").read_text(encoding="utf-8")
        self.assertIn("deferred until after the first public Release", followups)
        self.assertIn("skill lifecycle scope", followups)
        self.assertIn("Remove the mutating `dart format .` step", followups)
        self.assertIn("Before publishing Leo v1.0.0", experience)
        self.assertIn("model", experience.lower())
        self.assertIn("SHA-256", experience)
        process = (ROOT / "docs/release/PRODUCTION_RELEASE_PROCESS.md").read_text(encoding="utf-8")
        self.assertIn("LEO_ANDROID_KEYSTORE_BASE64", process)

    def test_first_party_ownership_and_external_notices_are_recorded(self):
        license_register = (ROOT / "docs/audit/LICENSING_REGISTER.md").read_text(encoding="utf-8")
        upstream = (ROOT / "native/llama/UPSTREAM_PIN.md").read_text(encoding="utf-8")
        self.assertFalse((ROOT / "source_refs").exists())
        self.assertFalse((ROOT / "source_refs/J.A.R.V.I.R.zip").exists())
        self.assertFalse((ROOT / "source_refs/NEXUS-Beta-1.6.zip").exists())
        self.assertIn("J.A.R.V.I.R reference ZIP was removed", license_register)
        self.assertNotIn("NEXUS", license_register)
        verify = subprocess.run(
            ["python", str(ROOT / "scripts/verify_sources.py")],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(verify.returncode, 0, verify.stderr)
        self.assertIn("retired J.A.R.V.I.R and NEXUS source archives are absent", verify.stdout)
        retired = (ROOT / "docs/audit/RETIRED_REFERENCE_ARCHIVES.md").read_text(encoding="utf-8")
        self.assertIn("does not rewrite previous Git commits", retired)
        self.assertIn("Authored and owned by the Leo project owner", license_register)
        self.assertIn("No separate internal-project license, attribution notice", license_register)
        migration_summary = (ROOT / "docs/audit/MIGRATION_REGISTER_SUMMARY.md").read_text(encoding="utf-8")
        self.assertIn("no separate internal-project license", migration_summary)
        self.assertNotIn("distribution remains blocked", migration_summary.lower())
        current_plan = (ROOT / "docs/planning/LEO_AI_DEVELOPMENT_PLAN_v0.1.0.md").read_text(encoding="utf-8")
        self.assertNotIn("NEXUS", current_plan)
        self.assertIn("llama.cpp license text is preserved", upstream)


if __name__ == "__main__":
    unittest.main()
