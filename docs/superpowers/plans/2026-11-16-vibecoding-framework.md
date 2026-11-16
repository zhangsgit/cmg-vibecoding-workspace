# VibeCoding AI 研发协作框架 · 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 生成可复用的 Claude Code 版 AI 研发协作控制面模板仓库（规范层 + 执行层 + 门禁脚本 + 示例）。

**Architecture：** 规范层（`AGENTS.md`、`standards/`、`templates/`）与工具无关；执行层（`CLAUDE.md`、`.claude/agents|skills|hooks`）面向 Claude Code；`scripts/vibe.py` 提供机器门禁，hooks 阻止 Agent 自行审批。

**Tech Stack：** Markdown；Python 3.9+ 标准库（unittest）；Claude Code subagents / skills / hooks。

**Spec：** `docs/superpowers/specs/2026-11-16-vibecoding-framework-design.md`

## Global Constraints

- 所有文档、注释、规则使用中文；目录与文件 ID 使用英文。
- `vibe.py` 与 hooks 仅用 Python 3 标准库，macOS / Linux 可运行。
- 正式文档 front matter 必填：`id, title, type, status, owner, updated`；可选：`version, approvers, refs, covers, track, repo`。
- 列表值仅支持行内 `[a, b]` 形式；不支持嵌套映射。
- 文档状态：`Draft | InReview | Approved | Superseded | Deprecated`；TASK：`Todo | Doing | Blocked | Review | Done`；BUG：`Open | Fixing | Verified | Closed`。
- ID 格式：`BRD|PRD|UXD|TRD|API|TASK|TEST|BUG|REL|INC|RETRO-\d{3}`，`ADR-\d{4}`；文档内：`FR|NFR|BR|AC|TBD-\d{3}`，`TD-\d{3}-\d{2}`，`TC-\d{3}`。
- 文件名以 ID 开头：`<ID>.md` 或 `<ID>-<slug>.md`。
- 只有人类可执行 `vibe.py approve` / `reopen`；Agent 不得写入 `status: Approved` 或修改 `approvers`。

## Review Focus

- 中文标题 / 无 front matter 的 Markdown（如 README）放在 docs 下 → lint 跳过非 ID 命名文件，不报错。
- 同一 FR 编号出现在不同 PRD → 追踪按 `refs` 限定范围，不串号。
- Edit 工具只改正文、不触碰 status 的 Approved 文档 → 仍应被 guard 拦截（已批准文档需 reopen）。
- `python3 scripts/vibe.py approve` 的变体写法（`./scripts/vibe.py approve`、多空格）→ 都应被拦截。
- 在非框架目录运行 vibe.py → 给出清晰错误而非堆栈。

---

### Task 1：规范层（AGENTS.md、CLAUDE.md、README、config、standards/）

**Files：** Create `AGENTS.md`、`CLAUDE.md`、`README.md`、`config/project.yaml`、`config/repositories.yaml`、`adapters/README.md`、`standards/00…60` 共 18 份。

- [ ] 每份规范统一结构：定位 / 必填章节 / 编写规则 / 检查清单 / 正反例。
- [ ] 验证：`ls standards | wc -l` = 18；人工通读 AGENTS.md 与 00-流程总纲 一致。

### Task 2：模板层（templates/）

**Files：** `templates/` 下 BRD、PRD、PRD-lite、UXD、TRD、TRD-lite、ADR、API、TASK、TEST、BUG、REL、INC、RETRO、project-overview、repo/CLAUDE.md。

- [ ] 模板 front matter 使用占位符 `{{ID}} {{TITLE}} {{DATE}} {{REFS}}`；章节标题与 `vibe.py` 的 `REQUIRED_SECTIONS` 关键字一致。

### Task 3：vibe.py（TDD）

**Files：** Create `scripts/vibe.py`、`tests/test_vibe.py`。

**Interfaces（Produces）：**
- `parse_front_matter(text: str) -> tuple[dict, str]`
- `find_root(start: Path) -> Path`（向上查找 `config/project.yaml`，找不到抛 `VibeError`）
- `load_docs(root: Path) -> dict[str, Doc]`（扫描 `docs/`、`tasks/`，`Doc(id, type, path, meta, body)`）
- `lint(root) -> list[str]`、`trace(root) -> str`、`gate(root, doc_id) -> list[str]`、`approve(root, doc_id, by) -> None`、`reopen(root, doc_id, reason) -> None`、`new_doc(root, type, title, lite=False, refs=()) -> Path`、`status(root, brief=False) -> str`
- CLI：`python3 scripts/vibe.py {new,lint,trace,gate,approve,reopen,status} …`，失败退出码 1。

- [ ] 写失败测试：front matter 解析（标量 / 行内列表 / 缺失）；lint 报 ID 重复、refs 不存在、Approved 无 approvers、缺必填章节；trace 输出 FR→TD→TASK→TC 且标出缺口；gate 在上游未 Approved / 存在 Open TBD 时失败；approve 写入状态与审批人；new 生成递增 ID。
- [ ] 运行 `python3 -m unittest tests.test_vibe -v` → FAIL。
- [ ] 实现 vibe.py。
- [ ] 再次运行 → 全部 PASS。

### Task 4：Hooks 与 settings（TDD）

**Files：** `.claude/hooks/guard.py`、`.claude/settings.json`、`tests/test_guard.py`。

**Interfaces：** `check(event: dict, project_dir: Path) -> str | None`（返回拦截原因）；`main()` 读取 stdin JSON，拦截时 stderr 输出原因并 `exit(2)`。

- [ ] 写失败测试：Write/Edit 引入 `status: Approved` 被拦；修改 approvers 被拦；编辑已 Approved 文档被拦；普通 Draft 编辑放行；Bash `vibe.py approve|reopen` 各种写法被拦；`vibe.py lint` 放行。
- [ ] 实现 → `python3 -m unittest discover tests -v` 全部 PASS。
- [ ] settings.json：PreToolUse(`Edit|Write|MultiEdit|NotebookEdit|Bash`) → guard.py；SessionStart → `vibe.py status --brief`；permissions deny approve/reopen。

### Task 5：执行层 Agents 与 Skills

**Files：** `.claude/agents/` 9 个（product、ux-designer、architect、security、frontend-dev、backend-dev、code-reviewer、qa、sre）；`.claude/skills/` 17 个（vibe-start、vibe-status、brd-write、prd-write、ux-write、trd-write、adr-write、doc-review、task-breakdown、repo-sync、implement、code-review、test-plan、test-run、release-plan、retro、gate-check）。

- [ ] Agent 统一结构：角色 / 必读 / 输入 / 产出 / 工作步骤 / 禁止 / 回传格式。
- [ ] Skill 统一结构：用途 / 前置条件（门禁）/ 步骤 / 产出 / 完成标准。

### Task 6：示例、docs 骨架、CI 与总体验证

**Files：** `examples/channel-recommendation/`（BRD/PRD/TRD/ADR/TASK/TEST 全链）、`docs/**/.gitkeep`、`docs/project/overview.md`、`.github/` PR 模板 / CODEOWNERS 示例 / docs-lint workflow。

- [ ] `python3 scripts/vibe.py --root examples/channel-recommendation lint` → 0 问题；`trace` 输出完整链。
- [ ] `python3 scripts/vibe.py lint`（空项目）→ 0 问题。
- [ ] 全部单测 PASS。
