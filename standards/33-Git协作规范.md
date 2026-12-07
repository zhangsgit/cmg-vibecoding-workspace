# 33 · Git 协作规范

## 1. 仓库拓扑

`config/project.yaml` 的 `topology` 取值：

| 拓扑 | 目录 | 适用 |
|---|---|---|
| **nested**（默认，推荐） | 业务仓库按仓库名克隆在本仓库 `repos/<仓库名>/` 下（不按前端 / 后端分类）；本仓库用 `.gitignore` 忽略 `repos/*`，用 `.ignore` 让 AI 搜索工具仍能看到代码 | 绝大多数项目：AI 工作目录覆盖全部代码，无需额外授权目录 |
| **sibling** | 业务仓库与本仓库同级，`local_path: ../xxx` | 团队已有统一工作区约定、不便把代码放进 hub |
| **monorepo** | 代码位于本仓库 `apps/` 下 | 新项目、小团队、希望文档与代码一次提交 |

清单只有一份：`config/repositories.yaml`，**键即仓库名**（与 url 末段一致，`vibe.py lint` 检查），TRD 的 `repos` 字段填写仓库名，开发 Agent 由 `owner_agent` 决定。不使用 git submodule。

### 1.1 业务仓库操作（nested / sibling）

```bash
python3 scripts/vibe.py repos sync [仓库名 ...] [--all]   # 克隆缺失仓库；干净的仓库按上游快进；不切分支、不丢改动
python3 scripts/vibe.py repos status                  # 分支、提交、未提交改动、与上游差距
python3 scripts/vibe.py repos lock --release REL-001  # 把各仓库当前提交写入 repos.lock
python3 scripts/vibe.py repos checkout                # 按 repos.lock 还原各仓库版本（分离 HEAD）
```

- 业务代码的提交、推送在各自仓库进行（`git -C repos/<仓库名> ...`），**禁止在 hub 中跟踪 `repos/` 下的内容**；`vibe.py lint` 会检查。
- 并行开发多个需求时，为每个需求开一个 hub worktree，再在其中执行 `repos sync`（或为业务仓库建 worktree 放到该 hub worktree 的 `repos/` 下）。

### 1.2 版本对应（hub ↔ 业务仓库）

- **开发期不锁定**：各仓库跟随任务分支，交付说明或 PR 关联 TRD；不要频繁改 `repos.lock`。
- **发布时锁定**：如项目需要锁定版本，可执行 `repos lock --release REL-xxx`（要求各仓库干净且提交已推送），将 `repos.lock` 随发布记录提交。
- **回溯**：检出 hub 的某个 tag 后执行 `repos checkout`，即可还原该版本对应的全部业务代码。

## 2. 分支策略（主干开发 Trunk-based）

| 分支 | 用途 | 命名 |
|---|---|---|
| main | 可发布主干，受保护 | — |
| feature | 功能开发 | `feature/TRD-001-channel-data-source` |
| bugfix | 缺陷修复 | `bugfix/BUG-003-null-data-source` |
| hotfix | 线上紧急修复 | `hotfix/INC-001-render-crash` |
| spike | 预研，不合入 | `spike/recommendation-sdk` |
| docs | 控制面文档变更 | `docs/PRD-001-v1.1` |

- 分支短命：建议 ≤ 3 天合入。
- 跨仓库同一需求：各仓库使用**相同的 TRD ID 前缀**，便于追踪。

### 2.1 开工分支

- 业务开发使用开发分支，不在配置的默认分支或分离 HEAD 上实施任务。`default_branch` 表示同步和初始化的基线，不是业务开发分支；monorepo 在实际承载代码的仓库遵循同一规则。
- 用户已明确指定开发分支时优先采用。未指定时，每份 TRD 在各目标仓库使用一个功能分支，按仓库命名约定创建，例如 `feature/TRD-001-channel-query`；跨仓默认使用相同名称。同一 TRD 的全部 TASK 复用该分支，不逐项另建。
- `/repo-sync` 可提前准备分支；`/implement` 主会话在派发开发前兜底核对和准备。先查该 TRD 的任务记录及已有分支，已确认属于本次 TRD 的分支直接复用。当前分支与任务无关或归属不明时，不直接沿用；先核对，仍无法判断才请用户确定。
- 确需新建分支时，已有仓库先 fetch，再将本地默认分支快进到对应远端默认分支，从更新后的默认分支创建。新仓库从 `/init-project` 已验证的首次本地提交创建，远端为空时无需等待远端默认分支。同步失败、默认分支分叉或未提交改动影响切换时，保留现场，暂停该仓库的开工，不 stash、reset 或强制切换。
- 恢复任务时沿用记录中的分支，核对 HEAD 和已登记提交；分支不一致时先查明原因，不重新从默认分支创建，不自动合并或变基。用户要求换分支时，核对任务变更与提交已完整保留，再更新记录。
- 派发子 Agent 时给出仓库、开发分支和开工 HEAD；写代码前、暂存前和提交前核对分支。分支意外变化时暂停该仓库。分支及基线沿用现有任务结果记录，无需新增配置字段。

## 3. 提交规范

常规开发提交和 `/implement` 的任务提交均根据实际 Git diff 生成一行 Conventional Commits 提交信息，格式为 `<type>: <description>`。

- `type` 使用 `feat`、`fix`、`refactor`、`perf`、`docs`、`test`、`build`、`ci`、`chore` 或 `style`。
- `description` 使用简体中文，准确概括核心变更。优先用「新增」「修复」「优化」「重构」「调整」「移除」「升级」等动词开头。省去重复表达和无关的实现细节，只写 diff 能证实的内容。
- 提交信息只写标题行。省略 scope、正文和尾注。单独生成时只输出这一行，省略 Markdown、引号和解释。

本地提交使用该仓库的暂存 diff。自动实施任务时，由 `/git-commit-message` 生成提交信息。任务文档通过每项任务的编号和各仓库提交号关联 TASK、TRD 和实际提交。

`/init-project` 的首次模板提交由初始化脚本生成，沿用其工程恢复所需的提交来源标记格式。该标记与 Git 的 GPG / SSH 提交签名分别处理。

例如 `fix: 修复任务恢复时重复提交的问题`。

### 3.1 提交签名失败时的处理

初始化、常规开发及整份任务收尾提交，先沿用用户当前的签名配置。仅在 Git 明确报告提交签名失败时，以相同暂存内容和提交信息执行 `git -c commit.gpgsign=false commit <原提交参数>`，最多重试一次。原命令显式带有 `-S` 或 `--gpg-sign` 时，重试时以 `--no-gpg-sign` 覆盖该选项，放在所有提交选项之后、路径分隔符 `--` 之前，不修改消息或文件名。该规则同样适用于框架自身的维护提交。

临时配置只对本次命令生效，不修改全局或仓库配置，不关闭 hooks，不跳过检查，不重新暂存其他文件。缺少提交身份、hook 拒绝、冲突、权限等其他错误仍报告；重试失败时保留现场及具体错误。成功后核对提交号和工作区状态，并说明本次提交因签名失败使用了未签名提交。签名降级不授予额外的提交、推送或合并权限。

## 4. Pull Request

- 使用 `.github/PULL_REQUEST_TEMPLATE.md`；标题 `[TRD-001] 简述`。
- 必须包含：关联 ID、变更说明、测试结果，按实际情况写兼容性与恢复方式。
- 合并方式：Squash Merge（保持主干整洁）。

## 5. 保护与权限

- main 禁止直接 push，必须 PR + CI 通过 + 至少 1 名人类批准。
- 配置 CODEOWNERS：`docs/prd/` → 产品负责人；`docs/trd/`、`docs/adr/`、`docs/api/` → 技术负责人。
- AI Agent 使用的凭证**无合并权限、无绕过保护权限**。
- 禁止 `git push --force` 到共享分支；禁止提交密钥（建议开启 secret scanning）。

## 6. AI 操作纪律

- 开工分支按第 2.1 节准备；续做任务保留已有开发分支；
- 提交前 `git status` / `git diff` 自查，只包含任务范围内文件；
- 不执行破坏性命令（`reset --hard`、`clean -fd`、删除分支）除非人类明确要求。

## 7. 框架升级

控制面仓库中的框架文件（规范、模板、脚本、Agent / Skill 等）由框架源仓库提供，版本登记在 `.vibe/framework.lock`。

- 升级前工作区必须干净，在单独分支进行：`chore/vibe-upgrade-<版本>`；
- 先 `python3 scripts/vibe.py framework upgrade --dry-run` 预览，再执行 `framework upgrade [--to <版本>]`；
- 升级结果以 PR 提交，标题如 `chore: 升级 VibeCoding 框架到 1.2.0`，PR 描述附升级报告；报告中「冲突」文件解决冲突标记后再提交，「需人工迁移」条目逐条处理；
- 「本地改过且被合并」的文件须人工评审语义是否自洽；
- 项目特有约定写在 `standards/local/` 或 `AGENTS.md` / `CLAUDE.md` 受管区块之外，不直接改框架文件；
- 不手改 `.vibe/framework.lock`，它由 `vibe.py framework` 命令维护。
