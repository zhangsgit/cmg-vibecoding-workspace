"""本地提交的共用入口：签名失败时仅对本次提交降级。"""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys


def _unsigned_args(args: tuple[str, ...]) -> list[str]:
    """在路径分隔符前追加覆盖选项，避免把消息正文或文件名误当签名参数删除。"""
    value_options = {"--message", "--file", "--reuse-message", "--reedit-message", "--fixup", "--squash",
                     "--author", "--date", "--cleanup", "--template", "--trailer", "--pathspec-from-file"}
    value_next = False
    for index, arg in enumerate(args):
        if value_next:
            value_next = False
            continue
        if arg == "--":
            return [*args[:index], "--no-gpg-sign", *args[index:]]
        value_next = arg in value_options
        if arg.startswith("-") and not arg.startswith("--"):
            # 短选项可合并，如 -qm；-S 的可选密钥只能紧跟该选项。
            for offset, char in enumerate(arg[1:], start=1):
                if char in "mFCct":
                    value_next = offset == len(arg) - 1
                    break
                if char in "Su":
                    break
    return [*args, "--no-gpg-sign"]


def commit(root: Path, *args: str, text: bool = False) -> subprocess.CompletedProcess:
    """先按用户配置提交，明确的签名错误仅以临时配置重试一次。"""
    # 固定本次 Git 诊断的语言，避免系统语言影响签名错误识别。
    env = dict(os.environ, LC_ALL="C")
    command = ["git", "-C", str(root), "commit", *args]
    result = subprocess.run(command, capture_output=True, text=text, env=env)
    error = result.stderr if text else result.stderr.decode(errors="replace")
    signing_error = re.search(
        r"^error: (?:gpg failed to sign the data|ssh signing failed|couldn't load public key|"
        r"no private key found for public key|ssh-keygen -Y sign is needed for ssh signing)|"
        r"^(?:error|fatal): (?:either user\.signingkey or gpg\.ssh\.defaultkeycommand needs to be configured|"
        r"user\.signingkey needs to be set for ssh signing)", error, re.I | re.M,
    )
    if result.returncode and signing_error:
        print(f"提交签名失败，仅为本次提交临时关闭签名并重试一次（{root}）；不修改 Git 配置。", file=sys.stderr)
        # -c 只影响该命令，保留暂存内容、提交信息、hooks 和用户原有配置。
        result = subprocess.run(["git", "-c", "commit.gpgsign=false", "-C", str(root), "commit", *_unsigned_args(args)],
                                capture_output=True, text=text, env=env)
    return result
