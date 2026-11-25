#!/bin/sh
# 在调用框架脚本的同一个 Shell 中检查工具。检查本身不安装任何软件。
case "${1:-all}" in
    all|python) ;;
    *) printf '%s\n' '用法：sh scripts/check_macos_environment.sh [all|python]' >&2; exit 2 ;;
esac

if [ "$(uname -s)" != Darwin ]; then
    printf '%s\n' '此环境检查仅用于 macOS。' >&2
    exit 2
fi

tool_path() {
    path=$(command -v "$1") || return 1
    case "$path" in
        /usr/bin/git|/usr/bin/python3)
            # 干净的 Mac 上，这些系统入口可能弹出命令行工具安装窗口。
            developer_dir=$(/usr/bin/xcode-select -p 2>/dev/null) || return 1
            [ -d "$developer_dir" ] || return 1
            ;;
    esac
    printf '%s\n' "$path"
}

missing=0
if python_path=$(tool_path python3) &&
    python_version=$("$python_path" -I -c '
import sys

if sys.version_info < (3, 9):
    sys.exit(1)
import graphlib
print("Python " + sys.version.split()[0])
' 2>/dev/null); then
    printf '%s（%s）\n' "$python_version" "$python_path"
else
    printf '%s\n' '当前 Shell 没有可用的 Python 3.9+（命令 python3）。' >&2
    missing=1
fi

if [ "${1:-all}" = all ]; then
    if git_path=$(tool_path git) && git_version=$("$git_path" --version 2>/dev/null); then
        printf '%s（%s）\n' "$git_version" "$git_path"
    else
        printf '%s\n' '当前 Shell 没有可用的 Git。' >&2
        missing=1
    fi
fi

exit "$missing"
