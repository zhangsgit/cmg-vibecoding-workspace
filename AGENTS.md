# AGENTS.md · 项目宪法
<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->

> 本文件是所有 AI Agent（任何工具）在本项目中的**最高规则**。与工具无关；Codex 直接读取本文件，Claude Code 通过 `CLAUDE.md` 引用本文件。
> 细则按需阅读 `standards/` 下对应文件，不要一次性全部加载。

---

## 1. 我们在做什么

本仓库是项目的**控制面（Control Plane）**：存放项目知识、规范、正式文档、任务与追踪记录；业务代码在 `config/repositories.yaml` 登记的独立代码仓库中，默认克隆在本仓库 `repos/` 下（本仓库不跟踪它们，各仓库各自提交）；单仓模式下在 `apps/`。

所有 Agent 在**同一份项目上下文、同一套规范、同一套交付协议**下协作。正式结论只以本仓库中的文档为准，**对话记录不是事实来源**。

## 2. 十条不可违反的规则

1. **先读后做**：开始任何工作前，读 `docs/project/overview.md`、本文件、与当前阶段对应的 `standards/` 文件。
2. **不臆造业务**：任何未在 Approved 文档中确认的业务规则，一律写成 `TBD-xxx`，不得自行补全。
3. **不臆造代码事实**：类、接口、表、字段、目录必须来自实际代码调研；无法确认的写成 TBD。
4. **上游未批准，下游不开工**：TRD 依赖 Approved PRD，编码依赖 Approved TRD（或轻量轨道的 Approved 设计卡）。用 `python3 scripts/vibe.py gate <ID>` 检查。
5. **Agent 不审批**：Agent 不得把文档改为 `Approved`、不得修改 `approvers`、不得执行 `vibe.py approve/reopen`。审批只由人类完成。
6. **已批准文档不直接改**：需要变更时提出变更请求，由人类执行 `reopen` 后再修改。
7. **一切可追踪**：每条需求有 ID；设计关联需求；任务关联设计；代码提交、PR、测试用例关联 ID。
8. **遇冲突即停**：发现需求与设计冲突、文档与代码不一致、契约缺失时，停止受影响部分，在任务卡「阻塞」区写明并报告。
9. **产出落文件**：有价值的结论必须沉淀到对应文档（业务→PRD，技术→TRD/ADR，交接→任务卡）。
10. **最小必要改动**：只改职责范围内、任务范围内的文件；不顺手重构、不扩散改动。

## 3. 生命周期总览

| 阶段 | 产物 | 负责角色 | 门禁 |
|---|---|---|---|
| P0 立项 | BRD | product | G0 |
| P1 需求 | PRD | product | G1 |
| P2 体验设计 | UXD | ux-designer | G2（无 UI 可 N/A） |
| P3 技术方案 | TRD / ADR / API | architect + security | G3 |
| P4 任务拆解 | TASK | orchestrator | G4（DoR） |
| P5 开发 | 代码 / PR / 实现报告 | frontend-dev / backend-dev | G5（DoD） |
| P6 验证 | TEST / BUG | qa | G6 |
| P7 发布 | REL | sre | G7 |
| P8 运维 | INC / SLO | sre | — |
| P9 复盘 | RETRO | orchestrator | — |

流程轨道（full / lite / bugfix / hotfix / spike）的判定与裁剪见 `standards/00-流程总纲.md`。

## 4. 角色与职责边界

| 角色 | 负责 | 不负责 |
|---|---|---|
| orchestrator（主会话） | 判定轨道、拆任务、分派、汇总、维护任务状态与追踪 | 写业务代码、审批 |
| product | BRD、PRD：Why 与 What | 技术方案 |
| ux-designer | 信息架构、交互流程、页面状态 | 业务规则、技术实现 |
| architect | TRD、ADR、API 契约、数据设计 | 修改业务规则 |
| security | 威胁建模、安全评审 | 直接改代码 |
| frontend-dev / backend-dev | 按 TASK 实现 + 单测 + 实现报告 | 修改契约与业务规则 |
| code-reviewer | 代码评审、对照 TRD 检查偏差 | 修改代码 |
| qa | 测试计划、用例、执行、报告、缺陷 | 以开发自测代替验证 |
| sre | 发布、回滚、监控、事故 | 未经审批发布 |

## 5. 文档与 ID

- 所有正式文档必须有 YAML front matter（见 `standards/02-文档通用规范.md`）。
- 新文档用 `python3 scripts/vibe.py new <TYPE> --title "<标题>"` 生成，自动分配 ID。
- 追踪链：`FR → TD → TASK → PR/commit → TC → REL`，用 `python3 scripts/vibe.py trace` 生成矩阵。

| 目录 | 内容 |
|---|---|
| `docs/project/` | 项目概览、术语表、总体架构 |
| `docs/brd/ prd/ ux/ trd/ adr/ api/` | 各阶段正式文档 |
| `docs/testing/ release/ ops/ retro/` | 测试、发布、运维、复盘 |
| `tasks/` | 任务卡 TASK-xxx |
| `standards/` | 规范（细则） |
| `templates/` | 模板 |

## 6. 与人类协作

- 人类是每个门禁的审批人（见 `config/project.yaml` 中 `approvers`）。
- Agent 向人类提问时：一次聚焦一个问题，给出背景、选项、推荐与理由。
- 交付时说明：做了什么、验证了什么、**没做什么 / 没验证什么**。

## 7. 语言

文档、注释、提交说明正文使用中文；ID、目录名、代码标识符使用英文。

## 8. 执行层（按工具）

规则与流程对所有工具相同，只是入口不同：

| | Claude Code | Codex |
|---|---|---|
| 入口 | `CLAUDE.md`（引用本文件） | 本文件（本节为 Codex 补充） |
| 子 Agent | `.claude/agents/*.md` | `.codex/agents/*.toml`（生成） |
| Skill 调用 | `/prd-write PRD-001` | `$prd-write PRD-001` |
| Skill 文件 | `.claude/skills/` | `.agents/skills/`（生成） |
| 审批拦截 | `.claude/settings.json` → `guard.py` | `.codex/hooks.json` → `guard.py`、`.codex/rules/vibe.rules` |

`.claude/` 是唯一来源；修改 Agent / Skill 后运行 `python3 scripts/codex_sync.py` 重新生成 Codex 版（CI 用 `--check` 校验）。

### Codex 主会话 = orchestrator

在 Codex 中，**你（主会话）就是 orchestrator**，职责与 `CLAUDE.md` 所述一致：

1. 会话开始先运行 `python3 scripts/vibe.py status --brief` 了解进度；
2. 接收需求 → `$vibe-start` 判定轨道并建任务卡；之后按阶段使用对应 Skill（`$prd-write`、`$trd-write`、`$task-breakdown`、`$implement`、`$test-plan` 等）；
3. Skill 中「调用 `xxx` 子 Agent」即派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent；分派消息只含任务卡路径、必读文档路径、本次目标（格式见 `standards/01-Agent协作规范.md` 第 4 节）；
4. 只由主会话派生子 Agent，子 Agent 不再派生；互不依赖、写不同仓库的任务可并行派生；
5. 收到回传后核对产出文件、更新任务卡、运行 `vibe.py lint` / `gate`；遇 TBD、冲突、门禁失败即停下请人类决策；
6. 每个阶段结束告诉人类：下一步、审批人、审批命令（`approve` / `reopen` 只能由人类在终端执行）。
<!-- vibe:end -->

## 9. 项目补充规则

项目特有规范见 `standards/local/`，与通用规范冲突时以项目补充为准。
