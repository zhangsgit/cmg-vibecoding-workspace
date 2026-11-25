---
name: macos-environment
description: 检查并协助安装 macOS 上框架所需的 Python 3 和 Git。用于初始化工作区、初始化业务仓库、同步仓库前的环境检查，或用户报告框架命令缺少 Python 或 Git 时。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/macos-environment/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$macos-environment <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# 检查 macOS 环境

输入：调用时附带的参数（格式："[all|python]"）。初始化或仓库操作用 `all`，仅执行框架文档命令时用 `python`。默认检查两项。

## 检查所需工具

先用 `uname -s` 确认命令执行环境为 Darwin。其他系统沿用原流程。在框架或项目根目录，用后续运行框架命令的同一个 Shell 环境检查。

```sh
/bin/sh scripts/check_macos_environment.sh all
```

退出码 `0` 表示所需工具可用，可以继续。退出码 `1` 时按输出处理缺失项。退出码 `2` 时核对系统和入参。检查无需 Python 或 Git，也不会启动安装。

## 安装后继续

1. 告诉用户具体缺少什么，计划通过哪个渠道安装，以及可能出现的系统窗口。取得明确确认后再执行安装。已有开发工具可用时直接复用。发现公司设备限制安装时，请 IT 通过批准的方式提供相应工具。
2. **缺 Git。** 经确认后运行 `/usr/bin/xcode-select --install`，让用户在 Apple 系统窗口完成安装。如果系统提示已经安装，复查当前 Shell 能否运行 Git。用户告知装完后重新检查，命令行工具可能同时提供可用的 Python。
3. **仍缺 Python。** 已有 Homebrew 时，经确认后运行 `brew install python`。没有 Homebrew 时，引导用户从 [Python 官网 macOS 下载页](https://www.python.org/downloads/macos/) 选择受支持的 Python 3 稳定版并完成安装。先用新 Shell 复查。工具已安装但当前 Shell 找不到时，核对实际安装目录并在后续命令的 Shell 中临时调整 `PATH`。
4. 重新运行原模式的检查。所需工具可用后，继续用户原来请求的框架操作。用户暂缓安装时，说明哪些操作需要工具。文档门禁和审批登记必须由脚本实际通过。
