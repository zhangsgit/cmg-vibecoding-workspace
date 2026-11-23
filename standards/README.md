# 规范索引

按阶段**按需阅读**，不要一次加载全部。

| 编号 | 规范 | 何时阅读 | 主要读者 |
|---|---|---|---|
| 00 | [流程总纲](00-流程总纲.md) | 任何任务开始时 | orchestrator、全员 |
| 01 | [Agent 协作规范](01-Agent协作规范.md) | 分派 / 交接 / 遇到 TBD 时 | orchestrator、全员 |
| 02 | [文档通用规范](02-文档通用规范.md) | 写任何正式文档前 | 全员 |
| 10 | [BRD 规范](10-BRD规范.md) | P0 立项 | product |
| 11 | [PRD 规范](11-PRD规范.md) | P1 需求 | product、qa |
| 12 | [UX 设计规范](12-UX设计规范.md) | P2 设计 | ux-designer、frontend-dev |
| 20 | [TRD 规范](20-TRD规范.md) | P3 技术方案 | architect、开发 |
| 21 | [ADR 规范](21-ADR规范.md) | 重大技术决策 | architect |
| 22 | [API 契约规范](22-API契约规范.md) | 设计 / 实现接口 | architect、开发 |
| 23 | [数据库设计规范](23-数据库设计规范.md) | 数据模型变更 | architect、backend-dev |
| 24 | [安全规范](24-安全规范.md) | P3 / P5 / P7 | security、全员 |
| 30 | [任务拆解规范](30-任务拆解规范.md) | P4 | orchestrator |
| 31 | [编码规范](31-编码规范.md) | P5 | 开发 |
| 32 | [代码评审规范](32-代码评审规范.md) | P5 评审 | code-reviewer |
| 33 | [Git 协作规范](33-Git协作规范.md) | 任何代码 / 文档提交 | 全员 |
| 40 | [测试规范](40-测试规范.md) | P6 | qa、开发 |
| 50 | [发布规范](50-发布规范.md) | P7 | sre |
| 51 | [运维与可观测性规范](51-运维与可观测性规范.md) | P3 / P8 | sre、architect |
| 60 | [复盘与度量规范](60-复盘与度量规范.md) | P9 | orchestrator、全员 |
| — | [项目补充规范](local/README.md) | 本项目有特有约定时 | 全员 |

每份规范结构统一：**定位 → 必填章节 → 编写规则 → 检查清单**。`/doc-review` 使用各规范的检查清单进行评审。

项目特有的补充规范写在 `local/`（项目层，框架升级不触碰），与通用规范冲突时以项目补充为准。

---

# 框架使用说明

> 以下是 VibeCoding 研发协作框架的使用说明（框架拥有，随框架升级更新）。项目自己的介绍见根目录 `README.md`。

VibeCoding 是一套可复用的**多 Agent AI 研发协作控制面模板**：引入到产品项目后，Claude Code 或 Codex 中的多个角色 Agent 会在统一的项目上下文、统一的阶段规范、统一的交付协议与门禁下，按软件全生命周期一步步完成项目；人类在每个关键节点审批把关。

## 核心理念

- **规范即代码**：规范不只是给人读的文档，还落成 Agent 定义、Skill、门禁脚本与 Hook，AI 必须照做。
- **规格驱动**：BRD → PRD → UXD → TRD → TASK → 代码 → TEST → REL，每一步都有正式文档，下游只依据已批准的上游。
- **审批权在人**：AI 起草、自检、预审；只有人类能把文档改为 Approved（Hook 强制）。
- **一切可追踪**：`FR → TD → TASK → PR → TC → REL`，脚本自动生成追踪矩阵、发现缺口。
- **按需裁剪**：full / lite / bugfix / hotfix / spike 五条轨道，小改动不走重流程。

借鉴：Anthropic 多 Agent 编排与上下文工程、GitHub Spec Kit、AWS Kiro（EARS）、Amazon Working Backwards、Google Design Doc 与 Code Review、ADR、Conventional Commits、OWASP / STRIDE、Google SRE、DORA。

## 目录

```
├── AGENTS.md                 项目宪法（工具无关，所有 AI 的最高规则；Codex 入口；受管区块 + 项目补充）
├── CLAUDE.md                 Claude Code 入口（主会话 = orchestrator；受管区块 + 项目补充）
├── README.md                 项目首页（初始化时生成一次，归项目所有）
├── standards/                全生命周期规范 00–60（按阶段按需读）
│   └── local/                项目补充规范（项目层，升级不触碰）
├── templates/                文档模板（含轻量版、代码仓库 AGENTS.md / CLAUDE.md 模板、项目首页模板）
├── .claude/
│   ├── agents/               9 个专业子 Agent
│   ├── skills/               17 个 Skill（斜杠命令）
│   ├── hooks/guard.py        审批门禁 Hook
│   └── settings.json         Hook 与权限配置
├── .codex/                   Codex 执行层
│   ├── agents/               9 个子 Agent（由 .claude/agents 生成）
│   ├── hooks.json            审批门禁 Hook（复用 guard.py）
│   └── rules/vibe.rules      禁止命令规则
├── .agents/skills/           17 个 Codex Skill（由 .claude/skills 生成）
├── .vibe/framework.lock      框架版本登记（由 vibe.py framework 维护，随项目提交）
├── scripts/vibe.py           新建 / 校验 / 门禁 / 追踪 / 状态 / 审批 / 框架升级 CLI（零依赖）
├── scripts/codex_sync.py     从 .claude/ 生成 Codex 执行层
├── config/                   项目配置、代码仓库清单
├── docs/                     项目正式文档（project/ brd/ prd/ ux/ trd/ adr/ api/ testing/ release/ ops/ retro/）
├── tasks/                    任务卡
├── repos/                    业务仓库（按仓库名，hub 不跟踪）
├── adapters/                 多工具适配说明（Claude Code ↔ Codex 映射）
├── tests/                    框架自测
└── .github/                  PR 模板、CODEOWNERS、CI
```

## 生命周期

| 阶段 | 产物 | Agent | Skill | 门禁 / 审批人 |
|---|---|---|---|---|
| P0 立项 | BRD | product | `/brd-write` | G0 业务负责人 |
| P1 需求 | PRD | product | `/prd-write` | G1 产品负责人 |
| P2 体验设计 | UXD | ux-designer | `/ux-write` | G2 设计负责人 |
| P3 技术方案 | TRD / ADR / API | architect + security | `/trd-write` `/adr-write` | G3 技术负责人 |
| P4 任务拆解 | TASK | orchestrator | `/task-breakdown` | G4 技术负责人 |
| P5 开发 | 代码 / PR | frontend-dev / backend-dev + code-reviewer | `/implement` `/code-review` | G5 代码 Owner |
| P6 验证 | TEST / BUG | qa | `/test-plan` `/test-run` | G6 QA 负责人 |
| P7 发布 | REL | sre | `/release-plan` | G7 发布负责人 |
| P8 运维 | INC / SLO | sre | — | — |
| P9 复盘 | RETRO | orchestrator | `/retro` | 项目负责人 |

随时可用：`/vibe-start`（入口）、`/vibe-status`、`/doc-review`、`/gate-check`、`/repo-sync`。

> 表中 Skill 均为 Claude Code 写法；Codex 中把 `/` 换成 `$`，如 `$prd-write PRD-001`。

## 引入到新项目

控制面仓库（建议命名 `<project>-hub`）有两种落地方式：

**方式一：`framework init`（推荐）**

```bash
mkdir <project>-hub && cd <project>-hub && git init
# 先从框架源取得引导脚本（新目录里还没有 scripts/）：
git clone --depth 1 --branch v1.1.0 <框架源地址> /tmp/vibe-src
mkdir -p scripts && cp /tmp/vibe-src/scripts/vibe.py /tmp/vibe-src/scripts/vibe_framework.py scripts/
python3 scripts/vibe.py framework init --source <框架源地址> [--version 1.1.0]
```

引导脚本只是临时入口：`init` 会按所选版本写入该版本自带的 `scripts/vibe.py` 与 `scripts/vibe_framework.py`（覆盖引导副本）。

`init` 按框架清单（`framework.yaml`）写入框架文件与 seed 文件（项目配置、项目概览、`README.md` 等，已存在的不覆盖），并生成 `.vibe/framework.lock` 记录版本；不指定 `--version` 时取最新版本。

**方式二：复制后 `adopt`**

已经手工复制框架源（删除了 `examples/`、`media/`、`docs/superpowers/` 等只属于框架源的内容）的项目，补登记基线版本：

旧版本（如 v1.0.0）自带的 `scripts/vibe.py` 没有 `framework` 命令，需先用新版脚本引导（演练验证过的做法）：

```bash
git clone --depth 1 --branch v1.1.0 <框架源地址> /tmp/vibe-src
cp /tmp/vibe-src/scripts/vibe.py /tmp/vibe-src/scripts/vibe_framework.py scripts/
git add scripts && git commit -m "chore: 引入 framework 命令"   # 升级要求工作区干净
python3 scripts/vibe.py framework adopt --version 1.0.0 --source <框架源地址>
```

adopt 会生成 `.vibe/` 目录；旧版 `.gitignore` 没有忽略 `.vibe/cache/`，提交前先把它排除（`echo '.vibe/cache/' >> .git/info/exclude`），只提交 `.vibe/framework.lock`。

`adopt` 只写锁定文件，并列出与该版本不同的框架文件（本地改过的文件升级时会三方合并）。

**之后的配置（两种方式相同）**：

1. **配置**：
   - `config/project.yaml`：项目名、拓扑（nested / sibling / monorepo，默认 nested）、各门禁审批人；
   - `config/repositories.yaml`：业务仓库清单，键即仓库名（地址、默认分支、负责的开发 Agent），克隆到 `repos/<仓库名>`；
   - `docs/project/overview.md`：项目背景、术语、系统概览、全局技术约定（**所有 Agent 的共同上下文，务必认真写**）。
2. **代码仓库**：执行 `python3 scripts/vibe.py repos sync` 把业务仓库批量克隆到 `repos/` 下（hub 通过 `.gitignore` 忽略它们，各仓库各自提交）。每个仓库根目录放入 `templates/repo/AGENTS.md`（补充技术栈、命令、约定）；使用 Claude Code 时再放入 `templates/repo/CLAUDE.md`（内容为 `@AGENTS.md`）。
3. **GitHub**：替换 `.github/CODEOWNERS` 中的账号，开启 main 分支保护（PR + CI + 人类批准），AI 使用的凭证不授予合并权限。
4. **开始**：在控制面仓库**根目录**启动 AI 工具（业务代码都在 `repos/` 下，处于 AI 工作目录之内，无需额外授权目录）。

   Claude Code：

   ```
   /vibe-start 栏目支持接入第三方推荐数据源，推荐栏目由前端独立渲染
   ```

   Codex（首次启动需信任项目，并用 `/hooks` 审核门禁 Hook，详见 `adapters/README.md`）：

   ```
   $vibe-start 栏目支持接入第三方推荐数据源，推荐栏目由前端独立渲染
   ```

5. **只用一种工具时**：只用 Codex 也要保留 `.claude/`，因为它是 Agent / Skill 的来源，`guard.py` 也在那里；只用 Claude Code 时可以删除 `.codex/` 与 `.agents/`。

## 升级框架

框架文件分三类（见框架源的 `framework.yaml`）：

| 类别 | 示例 | 升级时 |
|---|---|---|
| 框架拥有 | `standards/`、`templates/`、`scripts/`、`.claude/`、`.codex/` 等 | 本地没改过直接更新；本地改过则三方合并，冲突列入报告 |
| 受管区块 | `AGENTS.md`、`CLAUDE.md`、`.gitignore` | 只替换 `vibe:begin` 与 `vibe:end` 之间的内容，区块外原样保留 |
| 项目层 / seed | `docs/`、`tasks/`、`config/`、`README.md`、`standards/local/` | 永不触碰 |

```bash
python3 scripts/vibe.py framework status                  # 当前版本、可升级版本、本地改过的框架文件
git switch -c chore/vibe-upgrade-1.2.0                     # 建议在单独分支升级（工作区须干净）
python3 scripts/vibe.py framework upgrade --dry-run        # 预览：将替换 / 合并 / 冲突的文件与 CHANGELOG 条目
python3 scripts/vibe.py framework upgrade [--to 1.2.0]     # 执行升级（默认升到最新）
```

升级完成后自动同步 Codex 执行层、运行框架自测与 `vibe.py lint`、更新 `.vibe/framework.lock`，并输出报告。报告中的「需人工迁移」条目必须逐条处理；有冲突的文件解决冲突标记后再提交，升级通过 PR 由人评审合入。

项目特有约定写在 `standards/local/` 或 `AGENTS.md` / `CLAUDE.md` 受管区块之外，**不要直接改框架文件**，否则每次升级都要合并。

## 人类常用命令

```bash
python3 scripts/vibe.py status                       # 项目状态、待审批、未关闭 TBD
python3 scripts/vibe.py gate PRD-001                 # 门禁检查
python3 scripts/vibe.py approve PRD-001 --by 张三     # 审批（仅人类）
python3 scripts/vibe.py reopen PRD-001 --reason "…"  # 重新打开已批准文档（仅人类）
python3 scripts/vibe.py trace --write                # 更新 docs/traceability.md
python3 scripts/vibe.py framework status             # 框架版本与本地改动
python3 -m unittest discover tests                   # 框架自测
python3 scripts/codex_sync.py                        # 修改 .claude/ 后同步 Codex 版
```
