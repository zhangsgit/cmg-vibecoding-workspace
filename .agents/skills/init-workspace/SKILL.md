---
name: init-workspace
description: 从业务想法初始化独立研发主工作区。可作为用户级 Skill 安装，在空目录直接创建 PRD、TRD 和任务所需的工作环境，也支持指定其他目标目录。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/init-workspace/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$init-workspace <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# 初始化项目主工作区

输入：调用时附带的参数（格式：[业务需求、项目名称或英文标识]）。也可读取聊天里的业务描述和资料。本 Skill 自带启动脚本，首次使用自动获取固定发布版本，无需事先 clone 框架。业务工程在 TRD 获批后通过新工作区里的 `$init-project` 创建。

## 安装入口

用户级安装统一使用 `npx skills add`，安装需要 Node.js 22.20+ 和可用的 Git。发布 `v2.3.1` 标签后，Codex 用户执行：

```sh
npx skills add \
  https://github.com/zhangsgit/cmg-vibecoding-workspace/tree/v2.3.1/.agents/skills/init-workspace \
  -g -a codex
```

安装目录必须包含 `SKILL.md` 和随附的 `scripts/bootstrap.py`。Claude Code 使用同一标签下的 `.claude/skills/init-workspace` 源目录与 `-a claude-code`。本地验证可把远程 URL 换为对应 Skill 源目录的绝对路径。已有同名 Skill 时先核对来源并备份自行修改的内容。未发现入口时重新打开聊天，必要时重启客户端。用户询问安装方式时提供命令，不自行执行全局安装。

维护者发布时核对启动脚本默认版本与 `framework.yaml` 一致。远程安装命令依赖标签已发布；从本地安装时，默认初始化使用的框架标签仍须已发布。初始化本身需要 Python 3.9+ 与 Git，不依赖 Node.js。

## 确定目标目录

先找到本次实际加载的 `SKILL.md` 所在目录，下文的 `scripts/bootstrap.py` 均相对此目录，执行时使用绝对路径。不要相对当前项目寻找启动脚本，也不依赖其他用户级 Skill。

- 当前目录为空时，默认直接在当前目录初始化。展示实际绝对路径，用户确认后继续。
- 当前目录是框架源或已有项目时，建议在同级创建 `<英文标识>-hub`，仍须确认实际目标路径。用户明确指定的路径优先。
- 目标是普通文件、符号链接或包含其他内容时停止，不覆盖、不清理；报告原因并请用户选择路径。完整工作区可由初始化脚本判断是否属于同一项目并复用。

## 补齐项目资料

每轮只问缺少或需要确认的字段，沿用用户已提供的有效值。

1. 从业务描述提炼项目简介，建议项目名称与英文标识，并给一到两个备选。英文标识以小写字母开头，使用小写字母、数字和连字符，连字符两侧须为字母或数字。请用户确认。只收到名称或标识时，询问项目给谁用、解决什么问题，业务细节留给 `$write-prd`。
2. 同轮收集产品负责人和技术负责人，分别审批 PRD 与 TRD，可由同一人担任。接受姓名或 Git 账号，不从当前 Git 身份或示例推断。
3. 主工作区 `origin` 和业务仓库未提供时默认留空，在摘要中说明。业务仓库每项需要无凭证的克隆地址、默认分支和职责 frontend 或 backend，只追问已提供但不完整的条目，也可暂缓登记。此处只登记，不克隆业务仓库。

## 检查环境

先通过 Shell 检查可用的 Python 3.9+，然后用该解释器执行启动脚本的 `--check`。macOS 上同时确认 Git 命令实际可运行，系统可能尚未安装命令行工具。

```sh
python3 '/本次加载的Skill目录/scripts/bootstrap.py' '/目标目录' --check
```

缺 Python 或 Git 时报告具体工具，取得用户同意后协助安装；有 Homebrew 时可以使用，否则引导使用 Python 官方安装包或 Apple 命令行工具。不要擅自修改全局环境。安装后在原 Shell 重新检查，再继续原任务。缺少 Git 提交身份时提示用户按自己的配置方式设置，不代填身份。首次提交先沿用当前签名配置；仅遇到签名失败时，用命令级 `-c commit.gpgsign=false` 重试一次，不修改全局或仓库配置，不让签名服务故障阻塞初始化。其他提交错误仍报告，重试失败时保留错误原因。

## 初始化

1. 默认源地址与固定版本来自启动脚本常量，也可由用户显式指定 `--source` 和 `--version`。展示实际采用值，不使用 HEAD 或 latest。默认标签尚未发布、无权访问或不存在时停止，说明原因；不回退到未发布代码。使用自定义源前确认它是用户信任的框架仓库，因为会执行该版本的脚本。
2. 执行前展示项目名称、英文标识、简介、两位负责人、目标绝对路径、框架源与版本、origin 和业务仓库，说明会生成首次本地提交。资料已确认且目标路径已确定即可执行。
3. 将项目资料序列化为 JSON 临时文件，通过标准输入传给启动脚本，使用参数数组或正确的 Shell 引号，结束后清理临时文件。缓存按源地址和版本隔离，相同版本可离线复用。缓存锁冲突时先检查是否仍有初始化运行，不盲目删锁重试。

```sh
python3 '/本次加载的Skill目录/scripts/bootstrap.py' '/目标目录' < '/临时目录/workspace-input.json'
```

```json
{
  "project": "event-registration",
  "name": "活动报名管理",
  "description": "参与者在线报名，管理员审核并通知结果。",
  "product_owner": "张三",
  "technical_owner": "李四"
}
```

可选 `origin` 为无凭证 Git 地址；可选 `repositories` 为列表，每项包含 `url`、`default_branch` 和 `role`。未提供时省略。

## 继续项目工作

脚本返回 `created` 或 `exists` 时，报告路径、框架版本与提交号。返回错误时报告具体原因，保留已有内容，不将失败当作完成。

当前目录初始化成功后，显式读取新工作区的 `AGENTS.md`、`docs/project/overview.md`，运行 `python3 scripts/vibe.py status --brief`，并检查项目级 `$write-prd` 是否已发现，再继续写 PRD。若尚未发现，读取新项目对应的 `SKILL.md` 按其流程执行；需要客户端重新加载时明确说明。不要声称终端 cd 已迁移聊天目录或权限。

指定其他目录时，报告该目录；在 Codex 正式切换到目标目录后继续。新工作区不分发本初始化 Skill，避免与用户级同名入口重复；后续研发 Skills 保留在项目中。远程建仓库、推送或安装用户级 Skill 需要用户另行明确要求。
