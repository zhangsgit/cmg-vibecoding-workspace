# 33 · Git 协作规范

## 1. 仓库拓扑

- **multi-repo**：控制面仓库（本仓库）+ 前端 / 后端 / QA 等代码仓库，本地同级目录，互不嵌套；清单见 `config/repositories.yaml`。
- **monorepo**：代码位于本仓库 `apps/` 下，其余规则相同。

## 2. 分支策略（主干开发 Trunk-based）

| 分支 | 用途 | 命名 |
|---|---|---|
| main | 可发布主干，受保护 | — |
| feature | 功能任务 | `feature/TASK-012-channel-data-source` |
| bugfix | 缺陷修复 | `bugfix/BUG-003-null-data-source` |
| hotfix | 线上紧急修复 | `hotfix/INC-001-render-crash` |
| spike | 预研，不合入 | `spike/recommendation-sdk` |
| docs | 控制面文档变更 | `docs/PRD-001-v1.1` |

- 分支短命：建议 ≤ 3 天合入。
- 跨仓库同一需求：各仓库使用**相同的任务 ID 前缀**，便于追踪。

## 3. 提交规范（Conventional Commits）

```
<type>(<scope>): <简述>

<正文：做了什么、为什么>

Refs: TASK-012, TD-001-01
```

type：`feat | fix | refactor | perf | test | docs | build | ci | chore | revert`。
简述可中文；`Refs:` 行必须有任务 ID。

## 4. Pull Request

- 使用 `.github/PULL_REQUEST_TEMPLATE.md`；标题 `[TASK-012] 简述`。
- 必须包含：关联 ID、变更说明、测试证据、与 TRD 偏差、回滚方式。
- 合并方式：Squash Merge（保持主干整洁）。

## 5. 保护与权限

- main 禁止直接 push，必须 PR + CI 通过 + 至少 1 名人类批准。
- 配置 CODEOWNERS：`docs/prd/` → 产品负责人；`docs/trd/`、`docs/adr/`、`docs/api/` → 技术负责人。
- AI Agent 使用的凭证**无合并权限、无绕过保护权限**。
- 禁止 `git push --force` 到共享分支；禁止提交密钥（建议开启 secret scanning）。

## 6. AI 操作纪律

- 开工前 `git fetch` 并基于最新 main 建分支；
- 提交前 `git status` / `git diff` 自查，只包含任务范围内文件；
- 不执行破坏性命令（`reset --hard`、`clean -fd`、删除分支）除非人类明确要求。
