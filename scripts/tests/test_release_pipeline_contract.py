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
        self.assertIn("CERT_DIGEST", workflow)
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
        self.assertIn("ai.leo.app", workflow)
        self.assertIn("softprops/action-gh-release@v2", workflow)
        self.assertIn("draft: ${{ inputs.draft }}", workflow)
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
        self.assertIn("dart format --output=none --set-exit-if-changed .", workflow)
        self.assertIn("flutter analyze --fatal-infos", workflow)
        self.assertIn("flutter test --reporter compact", workflow)
        self.assertIn("cargo test --workspace --locked", workflow)
        self.assertNotIn("dart format .", workflow)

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
