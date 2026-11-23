# 变更记录

本文件记录框架各版本的变更，`vibe.py framework upgrade` 的升级报告直接引用其中条目。
版本号遵循语义化版本：补丁版本修正错误、不改变流程；次版本新增规范 / Skill / 命令且向下兼容；主版本包含不兼容变化，必须写明迁移步骤。
每个版本分「新增 / 变更 / 修复 / 需人工迁移」四节，没有内容的小节可省略。

## [1.1.0] - 2026-11-23

### 新增

- `vibe.py framework status / upgrade / adopt / init`：框架版本登记（`.vibe/framework.lock`）、按版本三方合并升级、升级报告；框架清单 `framework.yaml` 声明框架拥有、受管区块与 seed 文件。
- `AGENTS.md`、`CLAUDE.md`、`.gitignore` 增加受管区块标记，区块外为项目补充位置，升级只替换区块内容。
- `standards/local/`：项目补充规范覆盖层（项目层，升级不触碰），与通用规范冲突时以项目补充为准。
- 框架使用说明移到 `standards/README.md`；项目 `README.md` 改为初始化时由 `templates/project-README.md` 生成一次。

### 变更

- 业务仓库按仓库名组织：`config/repositories.yaml` 的键即仓库名，克隆到 `repos/<仓库名>/`（不再按前端 / 后端分类）；`vibe.py lint` 检查键与仓库名一致。

### 需人工迁移

- `config/repositories.yaml` 的键改为仓库名，并删除 `name` / `local_path` 字段；把 `repos/backend` 等目录改名为 `repos/<仓库名>`。
- 任务卡（TASK）的 `repo` 字段改为仓库名。
- 首次升级时 AGENTS.md、CLAUDE.md、.gitignore 会整文件合并并加上 `vibe:begin` / `vibe:end` 标记；本地改过这些文件时可能出现冲突，解决时把项目内容移到 `vibe:end` 之后，并保留两个标记行。
- 以复制方式落地的项目，先执行 `python3 scripts/vibe.py framework adopt --version 1.0.0 --source <框架源地址>` 登记基线版本，再执行 `framework upgrade --to 1.1.0`。
- 从 1.0.0 `adopt` 的项目保留的是旧的框架 `README.md`（README 属 seed 文件，升级不会更新）：请以 `templates/project-README.md` 为基础替换为项目自己的首页，框架使用说明已移到 `standards/README.md`。

## [1.0.0] - 2026-11-17

### 新增

- 首个版本：全生命周期规范、文档模板、Claude Code / Codex 执行层（子 Agent、Skill、审批门禁 Hook）、`vibe.py` 文档工具与框架自测。
