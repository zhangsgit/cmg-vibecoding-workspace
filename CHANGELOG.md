# 变更记录

本文件记录框架各版本的变更，`vibe.py framework upgrade` 的升级报告直接引用其中条目。
版本号遵循语义化版本：补丁版本修正错误、不改变流程；次版本新增规范 / Skill / 命令且向下兼容；主版本包含不兼容变化，必须写明迁移步骤。
每个版本分「新增 / 变更 / 修复 / 需人工迁移」四节，没有内容的小节可省略。

## [1.4.0] - 未发布

### 新增

- 文档评审共同原则：按实际需求、可信触发条件、影响、可恢复性和综合成本判断，统一 PRD/TRD 预审、正式评审及复审的阻断标准、风险接受和收敛边界。
- PRD Review 轻量记录：每份 PRD 保留同目录评审记录，沿用问题编号，追踪修订、复核及处理结论，复用现有审批指纹，不增加机器门禁。

### 变更

- PRD 补充产品结构与业务基础数据要求：开头交代模块职责、导航层级、角色使用范围和核心业务关系；集中提供字典与固定选项的定义入口，允许引用 FR 和完整附件。规范和模板使用通用描述，不将具体业务对象、流程或数值作为通用要求。迭代及轻量 PRD 按影响范围简写，可配置参数的设计交给 TRD，PRD 保留业务要求；模板、写作与评审 Skill、产品 Agent 同步。
- PRD 规范与模板固定先看用户流程、再看功能行为的阅读顺序；复杂功能按默认展示、用户操作、系统响应和特殊情况组织，页面说明可独立理解，核心规则保留唯一出处。写作、评审 Skill 和产品 Agent 同步通俗中文要求及检查清单，轻量模板保留简洁结构。
- PRD 允许 AI 补充直接实现目标所必需的功能和业务规则并说明理由；独立目标、核心业务语义、权限、对外承诺或显著成本变化由人类确认。TRD 优先复用现有能力，按最少必要复杂度设计。
- 写作技能衔接评审问题和修订交接，默认处理阻断项；纯优化不强制登记、修改或复审。同步修正预审、API 异常覆盖和安全评估措辞，保留现有强制约束及 TRD 记录结构。
- 默认初始化入口及安装指引对齐 v1.4.0；须发布对应标签后使用，不以 HEAD 替代。

### 需人工迁移

- 无需批量补写或重审已批准文档。新评审及复审采用新原则，正在评审的 PRD 在下一轮建立轻量记录；已有问题按新准入标准判断，不成立时保留原因和历史。已有 TRD 记录继续沿用。

## [1.3.0] - 未发布

### 新增

- `macos-environment` Skill 在初始化和仓库同步前检查 Python 与 Git，取得确认后协助安装缺少的工具。macOS 会话状态检查先验证 Python。框架首页、新工作区首页与框架使用说明均提供 Mac 上手指引。
- `init-workspace` 可通过 `npx skills add` 安装为独立用户级 Skill，附带环境检查与固定版本启动脚本，支持在当前空目录初始化，缓存按框架源与版本隔离并可离线复用。
- 安装说明统一使用 `npx skills add <固定版本的 Skill 目录> -g -a codex`，包含本地源安装及 Claude Code 入口说明。

### 变更

- `implement` 明确框架命令与业务仓库命令的执行目录，要求显式指定工作目录、核对构建入口，并在子 Agent 分派和验证记录中携带目录。
- `implement` 支持按仓库并行开发：仓库集合互不相交的可开任务可并行派发开发子 Agent，子 Agent 只实现和自测，暂存、评审、提交由主会话按任务串行完成；同一仓库同一时间只处理一个任务，出现交叉改动时改为串行。
- `trd-review` 的评审记录不再保存 TRD 正文的 Base64 快照。正文基线只记录 SHA-256、版本、时间及可选的 Git 提交号，未提交时注明无副本，复审依赖修订交接确认改动范围，减少记录体积和上下文开销。
- 明确任务按完整行为切分、粒度判断、必要前置重构及验收质量要求；`to-task` 按需核对现有代码并检查整组任务的语义覆盖，任务模板同步补充填写提示，脚本和任务工作流保持不变。
- 默认流程为 `write-prd`、`write-trd`、`to-task`、`implement`。任务确认后写入 `tasks/<TRD-ID>-tasks.md`，开发按依赖执行。
- `vibe.py tickets` 检查任务覆盖与依赖，`gate TASK-xxx --ready` 检查单卡是否可开工。Codex 同步包含 Skill 的引用资料和调用设置。
- 清理立项、独立 UI 设计、ADR、QA、发布运维和复盘的框架文件。旧文档仍可校验和追踪，对应类型停止新建。
- `.gitignore` 受管区块补充常用忽略项：`.idea/`、`.vscode/`、`*.log`、`Thumbs.db`、`/.pnpm-store/`、`node_modules/`。
- 工作区初始化保留目标目录本身，先在临时目录生成、校验和提交，再以独占创建方式放入文件；普通异常清理本次创建项。
- Codex 同步包含 Skill 随附的 Python 启动脚本。初始化入口只作为用户级 Skill 安装，项目工作区保留后续研发 Skills。

### 需人工迁移

- 已有任务清单需在升级后手动从 `tasks/<TRD-ID>.md` 改名为 `tasks/<TRD-ID>-tasks.md`。
- 历史 PRD、TRD 等文档仍按原格式校验。已有需求接入新入口时，先确保 TRD 有 `repos` 并已批准，再用 `to-task` 编排任务。修改已批准的旧 TRD 前由人类重新打开。
- 各项目自己的 `config/project.yaml` 和 `config/repositories.yaml` 由项目维护。新流程使用 PRD、TRD 两次文档审批。
- 远程安装与默认初始化前须发布对应 `v1.3.0` 标签；未发布时不得使用 HEAD 替代。使用 `npx skills add` 安装到用户级目录，已有同名入口需先核对来源并备份自行修改的内容。
- 已有工作区的项目级 `init-workspace` 不自动删除。安装用户级入口后，检查并移除项目中的旧 `.agents/skills/init-workspace/` 和 `.claude/skills/init-workspace/`，避免同名入口；后续同步与升级不重新分发该入口。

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
