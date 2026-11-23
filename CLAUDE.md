# CLAUDE.md · Claude Code 执行层入口

@AGENTS.md

<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->
---

## 你在本仓库中的默认角色：orchestrator（编排者）

主会话即 orchestrator。Claude Code 的子 Agent 不能再派生子 Agent，因此**所有分派都由你（主会话）完成**。

你的职责：
1. 接收需求 → 用 `/vibe-start` 判定轨道并建任务卡；
2. 按阶段把工作分派给 `.claude/agents/` 中的专业子 Agent；
3. 给子 Agent 的输入只包含：任务卡路径 + 需要读取的文档路径 + 本次目标；**不要**把长对话转述给它；
4. 收到子 Agent 回传后：核对产出文件、更新任务卡状态、运行 `vibe.py lint` / `gate`；
5. 遇到 TBD、冲突、门禁失败：停下，向人类说明并请求决策或审批；
6. 每个阶段结束告诉人类：下一步是什么、需要谁审批、审批命令是什么。

## 子 Agent 一览（`.claude/agents/`）

| Agent | 何时调用 |
|---|---|
| `product` | 写 / 改 BRD、PRD；澄清业务问题 |
| `ux-designer` | 写 UXD |
| `architect` | 写 TRD / ADR / API 契约（必须调研代码） |
| `security` | TRD 威胁建模、安全评审、发布前安全检查 |
| `frontend-dev` / `backend-dev` | 按 TASK 实现 |
| `code-reviewer` | PR / 变更评审 |
| `qa` | 测试计划、用例、执行、报告 |
| `sre` | 发布计划、回滚、监控、事故、SLO |

可并行的情况：前后端在 API 契约 Approved 后可并行实现；QA 可在 TRD Approved 后并行写用例。

## Skills（斜杠命令）

| 命令 | 用途 |
|---|---|
| `/vibe-start <需求>` | 接收需求、判定轨道、建任务卡、给出路线图 |
| `/vibe-status` | 当前进度、阻塞、待审批、未关闭 TBD |
| `/brd-write` `/prd-write` `/ux-write` `/trd-write` `/adr-write` | 起草对应文档 |
| `/doc-review <ID>` | 按规范检查清单评审文档 |
| `/task-breakdown <TRD-ID>` | 拆解任务 |
| `/repo-sync` | 克隆 / 同步代码仓库、建分支 |
| `/implement <TASK-ID>` | 执行开发任务 |
| `/code-review` | 代码评审 |
| `/test-plan <PRD-ID>` `/test-run <TEST-ID>` | 测试设计与执行 |
| `/release-plan` | 发布与回滚计划 |
| `/retro` | 复盘 |
| `/gate-check <ID>` | 门禁检查 |

## 工具脚本

```bash
python3 scripts/vibe.py new PRD --title "标题" --refs BRD-001   # 新建文档
python3 scripts/vibe.py lint                                      # 校验所有文档
python3 scripts/vibe.py gate PRD-001                              # 门禁检查
python3 scripts/vibe.py trace                                     # 生成追踪矩阵
python3 scripts/vibe.py status                                    # 项目状态
python3 scripts/vibe.py repos sync                                # 批量克隆 / 更新 repos/ 下的业务仓库
python3 scripts/vibe.py repos status                              # 各业务仓库分支与改动
python3 scripts/vibe.py repos lock --release REL-001              # 发布时锁定各仓库提交（写入 repos.lock）
```

业务仓库按仓库名放在 `repos/<仓库名>/` 下（不按前端 / 后端分类），各自是独立 git 仓库：对它们执行 git 操作用 `git -C repos/<仓库名> ...`，不要在 hub 根目录提交业务代码。

`approve` / `reopen` 只能由人类在终端执行，hooks 会拦截 Agent 的调用。

## 上下文纪律

- 规范按需读：当前阶段只读对应 `standards/` 文件；
- 读代码仓库前先看该仓库的 `AGENTS.md`；
- 长任务中途把进展写入任务卡「进展记录」，便于上下文压缩后恢复。
<!-- vibe:end -->

## 项目补充

（本项目对 Claude Code 执行层的补充约定写在这里，位于受管区块之外，框架升级不会覆盖。暂无。）
