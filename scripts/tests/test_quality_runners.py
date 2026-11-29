from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class QualityRunnerTests(unittest.TestCase):
    def _write_executable(self, path: Path, content: str) -> None:
        path.write_text(content, encoding="utf-8")
        path.chmod(0o755)

    def test_flutter_checks_continue_after_format_or_analyzer_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            bin_dir = temp / "bin"
            bin_dir.mkdir()
            log = temp / "commands.log"
            self._write_executable(
                bin_dir / "dart",
                "#!/usr/bin/env bash\n"
                "printf 'dart %s\\n' \"$*\" >> \"$QUALITY_TEST_LOG\"\n"
                "exit 7\n",
            )
            self._write_executable(
                bin_dir / "flutter",
                "#!/usr/bin/env bash\n"
                "printf 'flutter %s\\n' \"$*\" >> \"$QUALITY_TEST_LOG\"\n"
                "if [[ \"$1\" == analyze ]]; then exit 8; fi\n"
                "exit 0\n",
            )
            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
            env["QUALITY_TEST_LOG"] = str(log)
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/run_flutter_quality.sh")],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            commands = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(commands), 3)
            self.assertIn("dart format --output=none --set-exit-if-changed .", commands[0])
            self.assertIn("flutter analyze --fatal-infos", commands[1])
            self.assertIn("flutter test --reporter compact", commands[2])

    def test_rust_checks_continue_after_each_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            bin_dir = temp / "bin"
            bin_dir.mkdir()
            log = temp / "commands.log"
            self._write_executable(
                bin_dir / "cargo",
                "#!/usr/bin/env bash\n"
                "printf 'cargo %s\\n' \"$*\" >> \"$QUALITY_TEST_LOG\"\n"
                "exit 9\n",
            )
            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
            env["QUALITY_TEST_LOG"] = str(log)
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/run_rust_quality.sh")],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            commands = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(commands), 5)
            self.assertIn("cargo fmt --all -- --check", commands[0])
            self.assertIn("cargo test --workspace --locked", commands[1])
            self.assertIn("--target aarch64-linux-android", commands[2])
            self.assertIn("--target x86_64-pc-windows-msvc", commands[3])
            self.assertIn("cargo clippy --workspace --all-targets --locked", commands[4])


if __name__ == "__main__":
    unittest.main()
