# VibeCoding · AI 研发协作框架（Claude Code 版）

一套可复用的**多 Agent AI 研发协作控制面模板**：引入到任何产品项目后，Claude Code 中的多个角色 Agent 会在统一的项目上下文、统一的阶段规范、统一的交付协议与门禁下，按软件全生命周期一步步完成项目；人类在每个关键节点审批把关。

## 核心理念

- **规范即代码**：规范不只是给人读的文档，还落成 Agent 定义、Skill、门禁脚本与 Hook，AI 必须照做。
- **规格驱动**：BRD → PRD → UXD → TRD → TASK → 代码 → TEST → REL，每一步都有正式文档，下游只依据已批准的上游。
- **审批权在人**：AI 起草、自检、预审；只有人类能把文档改为 Approved（Hook 强制）。
- **一切可追踪**：`FR → TD → TASK → PR → TC → REL`，脚本自动生成追踪矩阵、发现缺口。
- **按需裁剪**：full / lite / bugfix / hotfix / spike 五条轨道，小改动不走重流程。

借鉴：Anthropic 多 Agent 编排与上下文工程、GitHub Spec Kit、AWS Kiro（EARS）、Amazon Working Backwards、Google Design Doc 与 Code Review、ADR、Conventional Commits、OWASP / STRIDE、Google SRE、DORA。

## 目录

```
├── AGENTS.md                 项目宪法（工具无关，所有 AI 的最高规则）
├── CLAUDE.md                 Claude Code 入口（主会话 = orchestrator）
├── standards/                全生命周期规范 00–60（按阶段按需读）
├── templates/                文档模板（含轻量版、代码仓库 CLAUDE.md 模板）
├── .claude/
│   ├── agents/               9 个专业子 Agent
│   ├── skills/               17 个 Skill（斜杠命令）
│   ├── hooks/guard.py        审批门禁 Hook
│   └── settings.json         Hook 与权限配置
├── scripts/vibe.py           新建 / 校验 / 门禁 / 追踪 / 状态 / 审批 CLI（零依赖）
├── config/                   项目配置、代码仓库清单
├── docs/                     项目正式文档（project/ brd/ prd/ ux/ trd/ adr/ api/ testing/ release/ ops/ retro/）
├── tasks/                    任务卡
├── examples/                 端到端示例
├── adapters/                 其他 AI 工具（如 Codex）适配说明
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

## 引入到新项目

1. **复制**本仓库为 `<project>-hub`（控制面仓库），删除 `examples/`（可保留作参考）与 `docs/superpowers/`。
2. **配置**：
   - `config/project.yaml`：项目名、拓扑（multi-repo / monorepo）、各门禁审批人；
   - `config/repositories.yaml`：代码仓库地址与本地路径（与控制面同级目录）；
   - `docs/project/overview.md`：项目背景、术语、系统概览、全局技术约定（**所有 Agent 的共同上下文，务必认真写**）。
3. **代码仓库**：每个仓库根目录放入 `templates/repo/CLAUDE.md` 并补充技术栈、命令、约定。
4. **GitHub**：替换 `.github/CODEOWNERS` 中的账号，开启 main 分支保护（PR + CI + 人类批准），AI 使用的凭证不授予合并权限。
5. **开始**：在控制面仓库启动 Claude Code：

   ```
   /vibe-start 栏目支持接入第三方推荐数据源，推荐栏目由前端独立渲染
   ```

## 人类常用命令

```bash
python3 scripts/vibe.py status                       # 项目状态、待审批、未关闭 TBD
python3 scripts/vibe.py gate PRD-001                 # 门禁检查
python3 scripts/vibe.py approve PRD-001 --by 张三     # 审批（仅人类）
python3 scripts/vibe.py reopen PRD-001 --reason "…"  # 重新打开已批准文档（仅人类）
python3 scripts/vibe.py trace --write                # 更新 docs/traceability.md
python3 -m unittest discover tests                   # 框架自测
```

## 体验示例

见 [examples/channel-recommendation/README.md](examples/channel-recommendation/README.md)。

## 演进

- 复盘中发现的问题按 `standards/60-复盘与度量规范.md` 第 5 节回灌到规范 / 模板 / Agent / Skill。
- Codex 等其他工具版本：按 `adapters/README.md` 只替换执行层。
- 执行层稳定后可抽取为 Claude Code 插件，跨项目分发。
