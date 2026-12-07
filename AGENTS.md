# AGENTS.md · 项目宪法
<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->

本文件是项目内所有 AI 的最高规则，与 Skill、README 冲突时以本文件为准。Codex 直接读取本文件；Claude Code 通过 `CLAUDE.md` 引入。

## 工作范围

本仓库维护项目上下文、PRD、TRD、任务文档和项目补充规范。业务仓库登记在 `config/repositories.yaml`，默认位于 `repos/<仓库名>/`，各自管理 Git。monorepo 拓扑下业务代码位于 `apps/`。

## 仓库定位

本文件同时适用于框架源（脚手架）和由框架生成的项目工作区。根目录存在 `examples/`、`media/`、`docs/superpowers/` 时，本仓库是框架源：在 `standards/`、`templates/`、`scripts/`、`.claude/` 中维护框架，改动同步 `CHANGELOG.md`、按发布规则升版本并运行框架自测。否则本仓库是项目工作区：框架文件只升级、不直接修改，项目内容写在 `standards/local/`、`docs/` 和 `tasks/`。

## 默认流程

1. `write-prd <需求>`。澄清后写范围、业务规则、页面行为和验收标准。
2. `prd-review <PRD-ID>`。评审并在门禁通过后登记产品负责人的批准。
3. `write-trd <PRD-ID>`。调研实际代码，写明改动方案、实施顺序和验证要点。
4. `trd-review <TRD-ID>`。评审并在门禁通过后登记技术负责人的批准。
5. `to-task <TRD-ID>`。确认分工与依赖后写入 `tasks/<TRD-ID>-tasks.md`。
6. 准备仓库。已有仓库用 `repo-sync <仓库名>`；新仓库用 `init-project <TRD-ID>`。
7. `implement <TASK-ID 或 TRD-ID>`。按依赖实现、自测、`code-review` 后提交到目标仓库的当前开发分支；推送和创建 PR 由人类授权。

## 工作规则

- 会话开始运行 `python3 scripts/vibe.py status --brief`。开始工作前读 `docs/project/overview.md` 和当前阶段的规范，查代码前读目标仓库的 `AGENTS.md`。
- 在 macOS 上，会话状态检查前先运行 `/bin/sh scripts/check_macos_environment.sh python`。初始化工作区、初始化业务仓库和同步仓库由对应 Skill 使用 `all` 检查 Python 和 Git。检查通过后再执行相应的框架命令。
- 环境检查失败时，按 [macOS 环境 Skill](.claude/skills/macos-environment/SKILL.md) 说明缺少的工具。确实需要安装时，先取得用户同意。安装后在运行框架命令的 Shell 里重新检查。门禁和审批登记仍须由框架脚本实际验证。
- 业务规则由人类确认，代码事实从实际仓库核对。遇到会影响交付的未决问题，确认后写入对应文档的草稿；已批准文档先按文档通用规范取得负责人的明确 reopen 确认。
- `vibe.py gate <ID>` 检查文档能否送审，`vibe.py gate <ID> --ready` 检查能否进入下一阶段。审批和 reopen 决定由人类做出；直接 `approve` 和 `reopen` 命令由人类在终端执行。主会话可通过 `review-approve` 和 `review-reopen` 登记负责人在当前聊天中的明确确认，分别遵守评审技能和文档通用规范。Agent 不改已批准正文、审批状态或审批人字段。
- 遇到需求、设计或代码冲突时，停止受影响的工作，明确冲突位置和影响。只改当前范围内的文件。
- 用 FR、TD 和 TASK 关联需求、设计和代码。提交关联 TASK 与 TRD，任务文档记录每项任务的实际验证及提交号。
- 初始化、开发及收尾提交遇到签名失败时，按 Git 协作规范仅对本次命令关闭签名重试一次，不修改持久配置；其他错误仍报告。
- 文档、注释和提交说明使用中文。ID、目录名和代码标识符使用英文。

## 执行层

- 主会话负责协调，按阶段 Skill 推进；需要上下文隔离或只读评审时派生子 Agent。子 Agent 统一由主会话派生，自身不再派生，分派格式见 `standards/01-Agent协作规范.md`。
- Claude Code 使用 `/write-prd`、`/write-trd`、`/to-task`、`/implement`。Codex 用相同名称，前缀换成美元符号。
- Agent 和 Skill 的来源在 `.claude/`。更改后运行 `python3 scripts/codex_sync.py`，生成 `.codex/agents/` 和 `.agents/skills/`。

<!-- vibe:end -->

## 项目补充规则

项目特有规范见 `standards/local/`，与通用规范冲突时以项目补充为准。`standards/`、`templates/`、`scripts/`、`.claude/` 由框架升级维护；项目补充写在 `standards/local/` 或受管区块之外。

### 编码规范（前端 / 后端）

实现阶段按目标仓库读取对应手册：

- 前端仓库：[standards/local/31-编码规范-前端.md](standards/local/31-编码规范-前端.md)
- Java 后端仓库：[standards/local/31-编码规范-后端.md](standards/local/31-编码规范-后端.md)

手册中的【必须】/【禁止】条款优先于通用 [编码规范](standards/31-编码规范.md) 的对应细节；目标仓库 `AGENTS.md` 可细化或收紧，不能豁免，例外须写明原因。实施、自测和评审时按手册条款核对，提交前逐项确认文末自检清单，未通过不得提交。

### 整份 TRD 的任务文档与提交

`to-task` 把已批准 TRD 的任务写入 `tasks/<TRD-ID>-tasks.md`。启动 `implement` 时确认采用对应的任务清单。任务文档记录每项任务的依赖、状态、实际验证和各仓库提交号，用提交号追踪 TASK、TRD 和代码。

自动提交前用 `git-commit-message` 根据对应仓库的暂存 diff 生成单行提交信息。格式和类型见 [Git 提交规范](standards/33-Git协作规范.md#3-提交规范)。

### PRD 和 TRD 的聊天审批

`prd-review` 和 `trd-review` 可以在评审及门禁通过后，接收项目配置中对应负责人的明确批准。负责人须确认当前展示的文档编号和声明版本；PRD 未声明版本时，明确确认该编号及本次评审指纹对应的内容，不为审批强加版本字段。主会话可通过 `vibe.py review-approve` 登记这次决定，沿用现有审批字段。脚本核对审批人和评审指纹，同一个指纹只适用于当时评审的内容。

原有终端 `approve` 和 `reopen` 继续由人类执行。PRD、TRD 也支持负责人在当前聊天中明确确认 reopen，主会话按[文档通用规范](standards/02-文档通用规范.md#聊天确认-reopen)取得指纹并通过 `review-reopen` 登记。正文修改和审批字段的直接写入仍受原有规则约束。
