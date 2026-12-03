# VibeCoding · AI 研发协作框架

> 把一个业务需求交给 AI 工具，按 **初始化工作区 → PRD → TRD → 任务编排 → 代码实施** 推进。每个阶段都有文档产出、门禁检查和人类审批：产品负责人批准 PRD，技术负责人批准 TRD。

Claude Code 与 Codex 共用同一套规范、Agent 和 Skills。Claude Code 用 `/write-prd`，Codex 用 `$write-prd`，名称相同。

## 1. 先理解三个位置

| 位置 | 作用 |
|---|---|
| **主工作区**（建议 `<英文标识>-hub`） | AI 的工作目录，存放项目概览、PRD、TRD、任务和配置 |
| **业务仓库** | 前后端代码，登记在 `config/repositories.yaml`，克隆到 `repos/<仓库名>/`，各自独立 Git |
| **框架源**（本仓库） | 分发规范、模板、Skills、Agent 和 `scripts/vibe.py`；主工作区由固定发布版本生成 |

业务代码位于主工作区的 `repos/` 下，处于 AI 工作目录之内，因此 AI 工具只需在主工作区根目录启动。

## 2. 开始前准备

- Python 3.9+ 和 Git。脚本只用 Python 标准库；
- Claude Code 或 Codex；
- 框架源地址和一个已发布版本标签（如 `v1.1.0`）；
- 产品负责人、技术负责人的姓名或 Git 账号，可同一人担任；
- 要接入的已有业务仓库克隆地址（可选，后续补登记）。

### Mac 上第一次使用

1. 首次使用时，通过下方 `npx skills add` 命令安装用户级 `init-workspace`。安装命令需要 Node.js 22.20+ 和可用的 Git；安装后初始化项目还需要 Python 3.9+。
2. 为新项目准备空目录，在 Codex 中打开该目录，输入 `$init-workspace <需求描述>`。无需先 clone 或打开框架仓库。
3. 按提示确认名称、简介、两位负责人和当前目录。入口检查 Python 与 Git，自动缓存确定的框架发布版本，在当前目录创建工作区并完成首次本地提交。
4. 在当前项目继续 `$write-prd`。新工作区自带后续研发 Skills，初始化入口只安装在用户级目录。加入已有项目时，直接打开团队提供的 hub。

发布 `v2.0.0` 标签后，执行以下命令安装到用户级目录，供 Codex 使用：

```sh
npx skills add \
  https://github.com/zhangsgit/cmg-vibecoding-workspace/tree/v2.0.0/.agents/skills/init-workspace \
  -g -a codex
```

`-g` 表示用户级安装，`-a codex` 指定 Codex。安装工具会一并安装 `SKILL.md` 和随附启动脚本。已有同名 Skill 时，先核对来源并备份自行修改的内容，再确认安装。未发现 Skill 时重新打开聊天，必要时重启 Codex。私有仓库使用已配置的 Git 认证。

维护者本地验证安装时，也可把远程地址换成本仓库的 `.agents/skills/init-workspace` 绝对路径。Claude Code 使用 `.claude/skills/init-workspace` 源目录及 `-a claude-code`。命令和参数详见 [Skills CLI 安装说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add)。

入口自带框架源地址与固定版本，不依赖本地框架目录。维护者发布时须核对启动脚本的默认版本与 `framework.yaml` 一致，再发布对应标签。本地安装尚未发布的入口，也需要对应框架发布标签才能按默认配置初始化，不使用 HEAD 替代。

只想检查一台 Mac 时，在 Codex 输入 `$macos-environment`，在 Claude Code 输入 `/macos-environment`。也可以在框架或工作区根目录运行只读检查 `/bin/sh scripts/check_macos_environment.sh all`。详见 [Mac 环境检查与安装](standards/README.md#mac-环境检查与安装)。

## 3. 一次需求的完整流程

用户级入口可在空目录直接调用；本仓库中的入口仍可用于指定其他目标目录。

### 3.1 初始化业务主工作区

```text
/init-workspace 参与者在网页填写姓名和邮箱报名，管理员在后台审核，系统通过邮件通知报名结果
```

技能会提炼项目名称和英文标识，确认两位负责人和目标路径。空目录默认原地初始化；已有框架或项目目录则建议在同级创建 `<英文标识>-hub`。使用固定发布版本生成工作区并完成首次本地提交，原地初始化后可在当前项目继续。指定其他目录时需在 AI 工具中打开目标目录。

工作区自带同样的 Skills 和 `scripts/`。建议尽早补齐：

- `docs/project/overview.md`：项目背景、术语、系统概览、全局技术约定，是所有 Agent 的共同上下文；
- `config/project.yaml`：项目名、拓扑和审批人；`config/repositories.yaml`：业务仓库清单；
- `standards/local/`：项目补充规范，与通用规范冲突时以项目补充为准。

### 3.2 写 PRD 并审批

```text
/write-prd 活动报名：参与者填写姓名和邮箱，管理员审核，邮件通知结果
```

也可以把需求资料放进 `docs/requirements/` 后引用文件。产出 `docs/prd/PRD-001.md`：范围、业务规则（FR）、页面行为、验收标准和待确认事项。需要界面时，产品可再用 `/write-prototype PRD-001` 生成单文件 HTML 原型。

```text
/prd-review PRD-001
```

AI 按 PRD 规范评审，门禁通过后登记产品负责人的批准。只想先做一次 AI 预审、不进入审批时用 `/doc-review PRD-001`。

### 3.3 写 TRD 并审批

```text
/repo-sync my-project-server
/write-trd PRD-001
/trd-review TRD-001
```

涉及已有仓库时先用 `/repo-sync` 克隆或更新。TRD 写明各仓库的改动方案、实施顺序和验证要点，必须关联一份 PRD，并在 `repos` 中列出目标仓库；PRD 的每个 FR 都要有设计项（TD）覆盖。`/trd-review` 通过后登记技术负责人的批准。

### 3.4 任务编排

```text
/to-task TRD-001
```

生成Markdown任务文档 `tasks/TRD-001-tasks.md`，并在workspace的 `acceptance/<TASK-ID>/` 实际准备Python验收脚本及数据初始化、清理代码。每项记录目标仓库、验收场景、依赖和执行状态。用 `python3 scripts/vibe.py tickets TRD-001` 查看任务覆盖情况和当前可开工项。

### 3.5 准备代码仓库

- **已有仓库**：`/repo-sync <仓库名>` 克隆或更新，并准备开发分支；
- **新建仓库**：先在 Git 平台建空仓，把仓库登记进 TRD 的 `repos` 和 `config/repositories.yaml`，TRD 获批后执行 `/init-project TRD-001`。新工程生成到 `repos/<仓库名>/`，脚本验证构建并完成首次本地提交。

### 3.6 实施与提交

```text
/implement TRD-001      # 按依赖连续执行整份 TRD
/implement TASK-002     # 或单独执行一项
```

拆任务时实际准备workspace Python验收脚本及数据初始化清理代码，Markdown记录场景和入口。实施时在业务仓库用快速单元测试推进 `tdd`，默认命令不执行待实现的workspace验收。应用迁移和就绪后创建场景数据，完成实现再明确执行当前TASK验收并清理；必要内部集成和人工检查保留。`code-review`核对脚本变化及逐项证据，记录脚本workspace版本与业务被测版本。不要求测试基线或预先独立提交。实现与验收分开，受阻记录原因和恢复条件，继续独立工作。推送和创建 PR 由人类另行授权。具体字段及示例见[任务拆解规范](standards/30-任务拆解规范.md)。

### 3.7 随时查看进度

```text
/vibe-status            # PRD、TRD 审批进度，任务依赖和下一步
/gate-check TRD-001     # 某份文档或任务卡能否送审、能否进入下一阶段
```

终端里也可以运行 `python3 scripts/vibe.py status --brief` 获取简报。

## 4. 阶段、产出与门禁

| 阶段 | 技能 | 产出 | 通过条件 |
|---|---|---|---|
| 定需求 | `/write-prd`、`/prd-review` | `docs/prd/PRD-*.md` | 无未关闭的待确认事项，FR 及验收标准齐全，产品负责人批准 |
| 定方案 | `/write-trd`、`/trd-review` | `docs/trd/TRD-*.md` | 关联一份 PRD，`repos` 已登记，FR 被 TD 覆盖，技术负责人批准 |
| 排任务 | `/to-task` | `tasks/<TRD-ID>-tasks.md` | TD 覆盖、依赖闭合，逐项场景明确，workspace脚本及数据初始化清理已准备 |
| 备仓库 | `/repo-sync`、`/init-project` | `repos/<仓库名>/` | 新仓库构建通过并完成首次提交 |
| 写代码 | `/implement` | 业务提交、workspace验收脚本与逐项证据 | 实现及必要评审完成，验收通过或受阻原因及恢复条件明确 |

审批由人类决定。评审技能只能登记已确认的批准，不能修改已批准的正文。终端中的人工操作：

```bash
python3 scripts/vibe.py gate PRD-001                  # 送审前检查
python3 scripts/vibe.py approve PRD-001 --by 张三      # 审批（仅人类）
python3 scripts/vibe.py reopen PRD-001 --reason "原因" # 重新打开已批准文档（仅人类）
```

## 5. 常用命令

```bash
python3 scripts/vibe.py status                # 项目状态与待审批
python3 scripts/vibe.py lint                  # 校验所有文档
python3 scripts/vibe.py tickets TRD-001       # 任务覆盖、可开工项与验收状态
python3 scripts/vibe.py task-check TASK-001 --phase prepared # 核对workspace脚本与数据代码
python3 scripts/vibe.py task-check TASK-001 --phase delivery # 检查交付证据
python3 scripts/vibe.py task-acceptance TASK-001 --result "补验结果" # Done 后补验
python3 scripts/vibe.py trace                 # 需求、设计与任务关联
python3 scripts/vibe.py repos sync            # 克隆 / 更新业务仓库
python3 scripts/vibe.py repos status          # 各仓库分支与改动
python3 scripts/vibe.py framework status      # 框架版本与本地改动
```

## 6. 目录速览

```
├── AGENTS.md / CLAUDE.md   项目宪法与 Claude Code 入口（受管区块 + 项目补充）
├── standards/              研发规范（按需读）；local/ 为项目补充规范
├── templates/              文档、任务、项目入口和业务仓库模板
├── .claude/                Agent、Skills 与审批门禁 Hook（唯一来源）
├── .codex/ .agents/        Codex 执行层（由 .claude/ 生成）
├── scripts/vibe.py         新建 / 校验 / 门禁 / 追踪 / 状态 / 审批 / 框架升级
├── config/                 项目配置、业务仓库清单
├── docs/                   项目概览、需求原料、PRD、TRD
├── tasks/                  每份 TRD 一份任务文档
└── repos/                  业务仓库（控制面仓库不跟踪其内容）
```

## 7. 工具适配

- 只用 Codex 也要保留 `.claude/`，它是 Agent、Skill 和 `guard.py` 的来源；只用 Claude Code 时可以删除 `.codex/` 与 `.agents/`。
- 修改 Agent 或 Skill 只改 `.claude/`，然后运行 `python3 scripts/codex_sync.py`。
- Codex 首次启动需信任项目并审核门禁 Hook，映射和差异见 [adapters/README.md](adapters/README.md)。

## 8. 框架源仓库维护

本节只适用于本仓库，项目工作区不需要。

- `framework.yaml` 声明框架拥有（升级覆盖 / 合并）、受管区块（`AGENTS.md`、`CLAUDE.md`、`.gitignore` 只替换 `vibe:begin` / `vibe:end` 之间）和 seed 文件（仅初始化时生成一次）。未列出的路径属于项目层。
- `README.md` 是 seed 文件，只在初始化时生成、升级不覆盖；新工作区的首页来自 [templates/project-README.md](templates/project-README.md)。
- 发布规则：补丁版本修正错误；次版本新增规范 / Skill / 命令且向下兼容；主版本包含不兼容变化。每次发布在 [CHANGELOG.md](CHANGELOG.md) 按「新增 / 变更 / 修复 / 需人工迁移」记录，并打 `v<版本>` tag。
- 框架自测：`python3 -m unittest discover tests`。
- `examples/`、`media/`、`docs/superpowers/` 和根目录草稿只存在于框架源，不随框架分发。

框架的安装、引入到新项目、版本升级和常用命令参考：[standards/README.md](standards/README.md)。旧流程示例见 [examples/channel-recommendation/README.md](examples/channel-recommendation/README.md)。
