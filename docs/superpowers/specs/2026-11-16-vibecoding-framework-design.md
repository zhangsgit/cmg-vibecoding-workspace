# VibeCoding AI 研发协作框架 · 设计文档

- 日期：2026-11-16
- 状态：待确认
- 输入：《ZB Multi-Agent AI 研发协作架构与规范》初稿（Codex 版）

---

## 1. 意图与动机

建设一个**可复用的「AI 研发协作控制面」模板仓库**。任何新产品项目引入（复制 / fork）后，即可让 Claude Code 中的多个角色 Agent，在**统一的项目上下文、统一的阶段规范、统一的交付协议与门禁**下，按软件全生命周期一步步完成项目；人类在关键节点审批把关。

初稿的问题：
1. 绑定 Codex，且只覆盖 PRD→TRD→Code→QA；
2. 规范只能"读"，无法"执行"，门禁依赖自觉；
3. 缺少立项、UX 设计、任务拆解、代码评审、安全、发布、运维、复盘环节；
4. 缺少按任务规模裁剪流程的机制（小改动也走全流程会拖垮效率）。

## 2. 目标 / 非目标 / 反目标

**目标**
- G1：覆盖全生命周期 10 个阶段，每阶段有规范、模板、负责 Agent、门禁。
- G2：规范层与工具无关（`AGENTS.md` + `standards/` + `templates/` 为唯一事实来源）；执行层为 Claude Code（`CLAUDE.md` + `.claude/`）。
- G3：关键门禁可被机器检查（文档元数据、ID、必填章节、追踪链、审批状态）。
- G4：审批权在人：Agent 不能把任何文档改成 Approved。
- G5：按任务类型裁剪流程（完整 / 轻量 / 缺陷 / 热修 / 探索）。
- G6：支持多仓库（控制面 + 前后端仓库）与单仓库两种拓扑。
- G7：附带一个端到端示例（沿用初稿"栏目第三方推荐数据源"案例）。

**非目标**
- 不建设独立的 Agent 编排平台 / 服务端。
- 不绑定具体技术栈（Java/React 等编码细则由各代码仓库自己的 `CLAUDE.md` 补充，本仓库只提供模板）。
- 本期不产出 Codex 适配层，只预留 `adapters/README.md` 说明映射关系。

**反目标（即使能跑也算失败）**
- 规范冗长到 Agent 每次都要读几万字 → 必须分层按需加载（总纲短、细则按阶段读）。
- Agent 自行补充业务规则、自行批准文档。
- 小需求被迫写 BRD/PRD/TRD 全套文档。

## 3. 借鉴的成熟实践

| 来源 | 借鉴点 | 落在哪里 |
|---|---|---|
| Anthropic 多 Agent 研究系统 / Context Engineering | Orchestrator–Worker 模式；子 Agent 独立上下文、产出落文件、只回传摘要 | Agent 架构、交接协议 |
| GitHub Spec Kit | Constitution → Spec → Plan → Tasks 的规格驱动开发 | `AGENTS.md` 作为"宪法"、阶段链 |
| AWS Kiro | EARS 需求句式 + 验收标准 | PRD 规范 |
| Amazon Working Backwards（PR/FAQ） | 立项先写"新闻稿 + FAQ" | BRD 模板 |
| Google Design Doc / Code Review | 设计文档结构、备选方案、评审标准 | TRD 规范、代码评审规范 |
| ADR（Michael Nygard） | 架构决策记录 | ADR 模板 |
| Conventional Commits / Trunk-based | 提交与分支 | Git 规范 |
| OWASP ASVS / STRIDE | 安全需求与威胁建模 | 安全规范 |
| Google SRE | SLO、无责复盘 | 运维 / 复盘规范 |
| DORA | 交付效能指标 | 度量规范 |
| Scrum DoR / DoD | 就绪定义 / 完成定义 | 门禁 G4 / G5 |

## 4. 生命周期与门禁

| 阶段 | 名称 | 主要产物 | 负责 Agent | 门禁 | 人类审批人 |
|---|---|---|---|---|---|
| P0 | 立项 | BRD（含 PR/FAQ） | product | G0 立项评审 | 业务负责人 |
| P1 | 需求 | PRD（FR/NFR/BR/AC/TBD） | product | G1 需求评审 | 产品负责人 |
| P2 | 体验设计 | UXD（信息架构、流程、页面状态） | ux-designer | G2 设计评审（无 UI 可 N/A） | 设计负责人 |
| P3 | 技术方案 | TRD、ADR、API 契约、数据设计、威胁建模 | architect（+security） | G3 技术评审 | 技术负责人 |
| P4 | 任务拆解 | TASK 清单、依赖、迭代计划 | orchestrator | G4 就绪（DoR） | 技术负责人 |
| P5 | 开发 | 代码、单测、PR、实现报告 | frontend-dev / backend-dev | G5 完成（DoD：CI + 代码评审） | 代码 Owner |
| P6 | 验证 | 测试计划、用例、测试报告、缺陷 | qa | G6 质量签收 | QA 负责人 |
| P7 | 发布 | 发布计划、回滚方案、变更说明 | sre | G7 发布审批 | 发布负责人 |
| P8 | 运维 | 监控告警、SLO、事故记录 | sre | — | — |
| P9 | 复盘 | 复盘报告、改进项、知识回灌 | orchestrator | — | 项目负责人 |

**流程轨道（按任务裁剪）**

| 轨道 | 适用 | 必经阶段 |
|---|---|---|
| full 完整 | 新产品 / 新功能 / 跨仓库 | P0–P9 |
| lite 轻量 | 单仓库、小于约 3 人日、无新业务规则 | 简化 PRD（需求卡）→ 简化 TRD（设计卡）→ P5 → P6 → P7 |
| bugfix 缺陷 | 已有功能缺陷 | BUG 单 → P5 → P6 |
| hotfix 热修 | 线上紧急 | INC/BUG → P5 → P7，事后补 P9 |
| spike 探索 | 技术预研 | 探索报告，产物不可直接合入主干 |

`/vibe-start` 负责识别轨道，判定依据写在 `standards/00-流程总纲.md`。

## 5. 制品体系与 ID

**统一元数据（YAML Front Matter）**，所有正式文档必须有：

```yaml
---
id: PRD-001
title: 栏目支持第三方推荐数据源
type: PRD
status: Draft          # Draft | InReview | Approved | Superseded | Deprecated
version: 1.0
owner: product-agent
approvers: []          # 由人类通过 approve 脚本写入
refs: [BRD-001]        # 上游文档（扁平列表，便于零依赖解析）
covers: []             # TASK/TEST 覆盖的 FR / TD 编号
updated: 2026-11-16
---
```

**ID 体系**：BRD-001、PRD-001（内含 FR-001 / NFR-001 / BR-001 / AC-001 / TBD-001）、UXD-001、TRD-001（内含 TD-001-01）、ADR-0001、API-001、TASK-001、TC-001、BUG-001、REL-001、INC-001、RETRO-001。追踪链：`FR → TD → TASK → PR/commit → TC → REL`。

## 6. 仓库目录结构

```
<project>-hub/                       # 本模板实例化后的控制面仓库
├── AGENTS.md                        # 项目"宪法"：所有 AI 的总规则（工具无关）
├── CLAUDE.md                        # Claude Code 入口：@引用 AGENTS.md + 执行层说明
├── README.md                        # 如何引入到新项目、快速开始
├── .claude/
│   ├── settings.json                # hooks 与权限
│   ├── agents/                      # 10 个角色子 Agent
│   ├── skills/                      # 工作技能（可 / 斜杠调用）
│   └── hooks/                       # 门禁拦截脚本
├── standards/                       # 规范层（按阶段编号，按需加载）
├── templates/                       # 文档模板（含代码仓库 CLAUDE.md 模板）
├── config/
│   ├── project.yaml                 # 项目名、拓扑（multi-repo / monorepo）、审批人
│   └── repositories.yaml            # 代码仓库清单
├── docs/
│   ├── project/                     # 项目背景、术语表、总体架构
│   ├── brd/ prd/ ux/ trd/ adr/ api/ # 各阶段正式文档
│   ├── testing/ release/ ops/ retro/
│   └── traceability.md              # 由脚本生成
├── tasks/                           # TASK 卡片（状态写在 front matter，不靠目录搬移）
├── scripts/vibe.py                  # 校验 / 生成 / 追踪 / 门禁 / 审批 CLI（Python3 标准库）
├── examples/channel-recommendation/ # 端到端示例
├── adapters/README.md               # 其他 AI 工具（Codex 等）的映射说明
└── .github/                         # PR 模板、CODEOWNERS 示例、文档校验 workflow
```

决策（我的选择）：任务状态用 front matter 字段而不是 `backlog/in-progress/completed` 目录搬移——避免 Git 中文件频繁移动，也方便脚本统计。

## 7. Agent 设计（`.claude/agents/`）

| Agent | 职责 | 可写范围 | 禁止 |
|---|---|---|---|
| orchestrator（主会话） | 识别轨道、拆解任务、分派子 Agent、汇总、维护任务状态与追踪 | `tasks/`、`docs/traceability.md` | 写业务代码、批准文档 |
| product | BRD / PRD | `docs/brd/`、`docs/prd/` | 技术实现方案 |
| ux-designer | UXD：信息架构、流程、页面状态、交互规则 | `docs/ux/` | 改业务规则 |
| architect | TRD、ADR、API 契约、数据设计；必须先调研真实代码 | `docs/trd/`、`docs/adr/`、`docs/api/` | 改 PRD 规则、臆造类/接口 |
| security | 威胁建模、安全评审、依赖风险 | TRD 安全章节评审意见 | 直接改代码 |
| frontend-dev | 前端实现 + 单测 + 实现报告 | 前端仓库、`tasks/*/report` | 改 API 契约 |
| backend-dev | 后端实现 + 单测 + 迁移脚本 + 实现报告 | 后端仓库 | 改 API 契约 |
| code-reviewer | 按评审规范审 PR，对照 TRD 检查偏差 | 只读 + 评审意见 | 修改代码 |
| qa | 测试计划、用例、执行、报告、缺陷 | `docs/testing/`、QA 仓库 | 以开发自测替代验证 |
| sre | 发布计划、回滚、监控、事故、SLO | `docs/release/`、`docs/ops/` | 未经审批发布 |

> 修订（实施时）：Claude Code 子 Agent 不能再派生子 Agent，因此 orchestrator 由**主会话**承担，规则写在 `CLAUDE.md` 与 `vibe-start` 等 Skill 中；`.claude/agents/` 只放 9 个专业子 Agent。

**协作协议**（借鉴 Anthropic orchestrator–worker）：
1. 子 Agent 只接收"任务卡 + 引用文档路径"，不接收长对话；
2. 产出写入文件，回传给 orchestrator 的只有 ≤200 字摘要 + 文件路径 + 新增 TBD；
3. 遇到 TBD / 冲突立即停止受影响部分，写入任务卡的「阻塞」区，等待人类；
4. 每个子 Agent 的 prompt 开头都要求按需读取对应 `standards/` 文件，而不是全量读取。

## 8. Skills（`.claude/skills/`，均可斜杠调用）

决策（我的选择）：只用 Skills，不单独建 `commands/`——当前 Claude Code 中 Skill 可以直接 `/名称` 调用，避免两处重复维护。

| Skill | 作用 |
|---|---|
| vibe-start | 接收需求 → 判定轨道 → 生成任务卡 → 给出下一步 |
| vibe-status | 汇总当前阶段、阻塞、待审批、TBD |
| brd-write / prd-write / ux-write / trd-write / adr-write | 按模板与规范起草对应文档 |
| doc-review | 按对应规范的检查清单评审任一文档，输出问题清单 |
| task-breakdown | TRD → TASK 拆解（含依赖、仓库、验收） |
| implement | 按 TASK 执行：同步仓库、建分支、TDD、实现、自检、实现报告 |
| code-review | 按评审规范审查变更，对照 TRD |
| test-plan / test-run | 生成用例 / 执行并出报告 |
| release-plan | 发布与回滚计划 |
| retro | 复盘报告与知识回灌 |
| gate-check | 调用 `vibe.py gate` 检查某阶段门禁 |
| repo-sync | 按 `repositories.yaml` 克隆 / 同步 / 建分支 |

## 9. 机器门禁

- `scripts/vibe.py`（Python 3 标准库，零依赖）子命令：
  - `new <type>`：按模板与下一个可用 ID 生成文档；
  - `lint`：校验 front matter、ID 唯一与格式、必填章节、链接目标存在；
  - `trace`：生成 `docs/traceability.md`（FR→TD→TASK→TC，标出缺口）；
  - `gate <G1..G7> <id>`：检查门禁条件（如 G3 要求关联 PRD 为 Approved 且 TRD 无未关闭 TBD）；
  - `approve <id> --by <name>`：**仅人类在终端执行**，写入 approvers 与 Approved 状态。
- Hooks：
  - `guard-approval`（PreToolUse：Edit/Write）：阻止 Agent 把 `status` 改为 `Approved` 或修改 `approvers`；
  - `guard-approved-doc`（PreToolUse：Edit/Write）：已 Approved 的文档禁止直接修改，需走变更（版本+1、状态回 Draft）并提示；
  - `session-context`（SessionStart）：注入进行中的任务卡摘要与待审批清单。
- `.github/workflows/docs-lint.yml`：PR 中运行 `vibe.py lint` 与 `trace`。

## 10. standards/ 清单（规范层）

```
00-流程总纲.md          生命周期、轨道、门禁、RACI
01-Agent协作规范.md      角色边界、交接协议、上下文三层、TBD 与冲突处理
02-文档通用规范.md        元数据、ID、状态机、版本与变更
10-BRD规范.md  11-PRD规范.md  12-UX设计规范.md
20-TRD规范.md  21-ADR规范.md  22-API契约规范.md  23-数据库设计规范.md  24-安全规范.md
30-任务拆解规范.md  31-编码规范.md  32-代码评审规范.md  33-Git协作规范.md
40-测试规范.md  50-发布规范.md  51-运维与可观测性规范.md  60-复盘与度量规范.md
```

每份规范结构统一：定位 / 必填章节 / 编写规则 / 检查清单（供 doc-review 使用）/ 反例与正例。

## 11. templates/ 清单

BRD、PRD、PRD-lite（需求卡）、UXD、TRD、TRD-lite（设计卡）、ADR、API（含 OpenAPI 骨架）、TASK、实现报告、测试计划、测试用例、测试报告、BUG、发布计划、事故记录、复盘报告、项目概览，以及 `templates/repo/CLAUDE.md`（代码仓库入口模板：引用控制面规范 + 本仓库技术栈细则占位）。

## 12. 引入新项目的方式

1. 复制本仓库为 `<project>-hub`；
2. 填写 `config/project.yaml`、`config/repositories.yaml`、`docs/project/overview.md`；
3. 在各代码仓库放入 `templates/repo/CLAUDE.md` 并补充技术栈细则；
4. 在控制面仓库启动 Claude Code，执行 `/vibe-start <需求描述>`。

## 13. 留给实现者的事项

- 各规范与模板的具体措辞与示例；
- `vibe.py` 各门禁的具体判定细节（以本文第 4、9 节为准）；
- hooks 脚本实现方式（bash + python 均可，需 macOS/Linux 可用）。
