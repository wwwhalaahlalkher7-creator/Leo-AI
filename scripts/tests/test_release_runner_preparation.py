from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ReleaseRunnerPreparationTests(unittest.TestCase):
    def test_android_python_heredocs_run_as_independent_programs(self):
        script = (ROOT / "scripts/prepare_android_runner.sh").read_text(encoding="utf-8")
        blocks = re.findall(r"python3 - <<'PY_ANDROID'\n(.*?)\nPY_ANDROID", script, re.DOTALL)
        self.assertEqual(len(blocks), 2, "Expected the two Android runner Python configuration blocks")

        with tempfile.TemporaryDirectory() as temporary_directory:
            work = Path(temporary_directory)
            gradle = work / "android/app/build.gradle.kts"
            gradle.parent.mkdir(parents=True)
            gradle.write_text(
                '''plugins {\n    id("com.android.application")\n}\n\nandroid {\n    namespace = "org.example.template"\n    compileSdk = flutter.compileSdkVersion\n    defaultConfig {\n        applicationId = "org.example.template"\n        minSdk = flutter.minSdkVersion\n    }\n    ndkVersion = flutter.ndkVersion\n}\n''',
                encoding="utf-8",
            )
            properties = work / "android/gradle.properties"
            properties.write_text("org.gradle.jvmargs=-Xmx4G\n", encoding="utf-8")
            manifest = work / "android/app/src/main/AndroidManifest.xml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                '''<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n    <application android:label="Leo" />\n</manifest>\n''',
                encoding="utf-8",
            )

            for block in blocks:
                subprocess.run(
                    [sys.executable, "-c", block],
                    cwd=work,
                    check=True,
                    capture_output=True,
                    text=True,
                )

            configured_gradle = gradle.read_text(encoding="utf-8")
            self.assertIn('namespace = "ai.leo.app"', configured_gradle)
            self.assertIn('applicationId = "ai.leo.app"', configured_gradle)
            self.assertIn('abiFilters += "arm64-v8a"', configured_gradle)
            self.assertIn('"**/x86_64/**"', configured_gradle)
            configured_manifest = manifest.read_text(encoding="utf-8")
            self.assertIn('android:allowBackup="false"', configured_manifest)
            self.assertIn('android:fullBackupContent="@xml/leo_backup_rules"', configured_manifest)
            self.assertIn("android.builtInKotlin=false", properties.read_text(encoding="utf-8"))

    def test_windows_cmake_template_becomes_release_only_and_is_idempotent(self):
        template = """# Project-level configuration.
cmake_minimum_required(VERSION 3.14)
project(leo_app LANGUAGES CXX)

cmake_policy(VERSION 3.14...3.25)

get_property(IS_MULTICONFIG GLOBAL PROPERTY GENERATOR_IS_MULTI_CONFIG)
if(IS_MULTICONFIG)
  set(CMAKE_CONFIGURATION_TYPES "Debug;Profile;Release"
    CACHE STRING "" FORCE)
else()
  if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE "Debug" CACHE STRING "Flutter build mode" FORCE)
    set_property(CACHE CMAKE_BUILD_TYPE PROPERTY STRINGS "Debug" "Profile" "Release")
  endif()
endif()

function(APPLY_STANDARD_SETTINGS TARGET)
  target_compile_definitions(${TARGET} PRIVATE "$<$<CONFIG:Debug>:_DEBUG>")
endfunction()
"""
        with tempfile.TemporaryDirectory() as temporary_directory:
            cmake_file = Path(temporary_directory) / "CMakeLists.txt"
            cmake_file.write_text(template, encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts/configure_windows_release_cmake.py"), str(cmake_file)]
            first = subprocess.run(command, check=True, capture_output=True, text=True)
            configured = cmake_file.read_text(encoding="utf-8")
            self.assertIn("cmake_minimum_required(VERSION 3.15)", configured)
            self.assertIn("cmake_policy(VERSION 3.15...3.25)", configured)
            self.assertEqual(
                len(re.findall(r"(?ims)^\s*set\s*\(\s*CMAKE_CONFIGURATION_TYPES\b.*?\)", configured)),
                1,
            )
            self.assertIn(
                'set(CMAKE_CONFIGURATION_TYPES "Release" CACHE STRING "Leo supported Windows configuration" FORCE)',
                configured,
            )
            self.assertNotIn('"Debug;Profile;Release"', configured)
            self.assertNotIn('set(CMAKE_BUILD_TYPE "Debug"', configured)
            self.assertIn(
                'set(CMAKE_BUILD_TYPE "Release" CACHE STRING "Leo supported Windows configuration" FORCE)',
                configured,
            )

            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertEqual(cmake_file.read_text(encoding="utf-8"), configured)
            self.assertIn("Release-only CMake configuration", first.stdout)


if __name__ == "__main__":
    unittest.main()
