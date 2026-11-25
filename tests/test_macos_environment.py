"""用临时命令模拟环境，验证预检只检查请求的工具。"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(Path("/bin/sh").is_file(), "需要 POSIX shell")
class MacosEnvironmentTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.bin = Path(directory.name)
        self.mock("uname", "echo Darwin")

    def mock(self, name, body):
        path = self.bin / name
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)

    def check(self, *args):
        return subprocess.run(
            ["/bin/sh", str(ROOT / "scripts/check_macos_environment.sh"), *args],
            env={**os.environ, "PATH": str(self.bin)},
            text=True, capture_output=True, encoding="utf-8",
        )

    def test_clean_mac_reports_both_missing_tools(self):
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python", result.stderr)
        self.assertIn("Git", result.stderr)

    def test_reports_usable_tools(self):
        self.mock("python3", "echo 'Python 3.12.0'")
        self.mock("git", "echo 'git version 2.50.0'")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Python 3.12.0", result.stdout)
        self.assertIn("git version 2.50.0", result.stdout)

    def test_python_only_does_not_call_git(self):
        self.mock("python3", "echo 'Python 3.12.0'")
        self.mock("git", f"echo called > '{self.bin / 'called'}'")
        self.assertEqual(self.check("python").returncode, 0)
        self.assertFalse((self.bin / "called").exists())

    def test_broken_python_and_git_both_fail(self):
        self.mock("python3", "exit 1")
        self.mock("git", "exit 1")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python", result.stderr)
        self.assertIn("Git", result.stderr)

    def test_other_system_skips_checks(self):
        self.mock("uname", "echo Linux")
        self.assertEqual(self.check().returncode, 2)
