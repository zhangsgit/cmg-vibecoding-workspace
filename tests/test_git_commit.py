"""使用隔离 Git 仓库验证签名降级及配置保留。"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


class CommitSigningTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": "0",
            "GIT_AUTHOR_NAME": "测试", "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "测试", "GIT_COMMITTER_EMAIL": "test@example.com",
        }))
        self.git("init", "-q")
        (self.root / "content.txt").write_text("测试提交\n")
        self.git("add", "content.txt")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, check=True).stdout.strip()

    def test_signing_failure_creates_unsigned_commit_without_changing_config(self):
        from vibe_git import commit
        self.git("config", "commit.gpgsign", "true")
        self.git("config", "gpg.program", "false")
        before = (self.root / ".git/config").read_bytes()
        result = commit(self.root, "-qm", "测试签名降级", text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        self.assertEqual(self.git("log", "-1", "--format=%G?"), "N")
        self.assertEqual((self.root / ".git/config").read_bytes(), before)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_regular_commit_succeeds_without_retry(self):
        from vibe_git import commit
        result = commit(self.root, "-qm", "正常提交")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        # 空暂存区是普通错误，不应被当成签名错误而重试。
        self.assertNotEqual(commit(self.root, "-qm", "空提交").returncode, 0)

    def test_explicit_signing_options_are_overridden_only_for_retry(self):
        from vibe_git import commit
        self.git("config", "gpg.program", "false")
        for option in ("-S", "-Sdummy-key", "--gpg-sign", "--gpg-sign=dummy-key"):
            with self.subTest(option=option):
                # 消息和文件名包含选项字样时，仍须原样保留。
                result = commit(self.root, option, "--allow-empty", "-m", "-S", "--", "content.txt", text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.git("log", "-1", "--format=%s"), "-S")
                self.assertNotIn("gpgsig ", self.git("cat-file", "commit", "HEAD"))

    def test_ssh_signing_without_key_falls_back_without_reading_keys(self):
        from vibe_git import commit
        self.git("config", "commit.gpgsign", "true")
        self.git("config", "gpg.format", "ssh")
        before = (self.root / ".git/config").read_bytes()
        result = commit(self.root, "-qm", "SSH 签名未配置", text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("gpgsig ", self.git("cat-file", "commit", "HEAD"))
        self.assertEqual((self.root / ".git/config").read_bytes(), before)

    def test_hook_failure_is_not_bypassed_or_retried(self):
        from vibe_git import commit
        hook = self.root / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nprintf 'called\\n' >> hook-calls\nexit 1\n")
        hook.chmod(0o755)
        result = commit(self.root, "-qm", "被 hook 阻止")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root / "hook-calls").read_text(), "called\n")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "content.txt")

    def test_successful_signing_is_preserved(self):
        from vibe_git import commit
        # 使用真实 Git 消费的最小签名协议替身，验证正常签名提交没有降级。
        signer = self.root / "signer"
        signer.write_text("#!/bin/sh\ncat >/dev/null\nprintf '[GNUPG:] SIG_CREATED D 1 10 00 0 X\\n' >&2\n"
                          "printf '%s\\n' '-----BEGIN PGP SIGNATURE-----' test '-----END PGP SIGNATURE-----'\n")
        signer.chmod(0o755)
        self.git("config", "commit.gpgsign", "true")
        self.git("config", "gpg.program", str(signer))
        result = commit(self.root, "-qm", "保留正常签名")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gpgsig -----BEGIN PGP SIGNATURE-----", self.git("cat-file", "commit", "HEAD"))
