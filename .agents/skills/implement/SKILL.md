---
name: implement
description: 在单份 TRD 任务文档中恢复或执行任务。逐项自测、评审并本地提交，整份 TRD 完成后运行全量测试。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/implement/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$implement <参数>` 显式调用。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $implement

输入：调用时附带的参数（格式：<TASK-ID 或 TRD-ID>）

## 命令执行目录

- 框架命令 `python3 scripts/vibe.py ...` 在项目工作区根目录执行。
- 业务仓库的构建、测试、检查和 Git 命令，在对应业务仓库或其指定模块目录执行。根据 `config/repositories.yaml`、任务和实际构建文件确定目录；工作区根目录本身是目标构建入口时，可以在根目录执行。
- 每次调用命令工具都显式指定工作目录，使用绝对路径；工具提供 `workdir` 参数时使用该参数，不依赖前一次命令中的 `cd`。工具不支持工作目录参数时，使用 `cd "<目标目录>" && <命令>`。
- 首次验证某个仓库或切换仓库时，核对 `pwd`、Git 根目录及构建入口，如 `pom.xml`、`package.json`。目录不匹配时先纠正，再运行命令。
- 分派开发或评审子 Agent 时，明确传入目标仓库的绝对路径和验证目录。
- 记录验证结果时，同时记录执行目录、完整命令和实际结果。

## 执行步骤

1. 用户启动时采用当前的任务清单。指定 TRD 时运行 `python3 scripts/vibe.py tickets <TRD-ID>`，优先恢复可继续的 `Doing`，再按文档顺序执行依赖已完成的 `Todo`。每项处理后刷新清单。存在多项可开任务时，按 `repos` 分组调度：仓库集合互不相交的任务组可并行开发，同一仓库同一时间只派一个开发子 Agent；并行组之间出现同一文件、共享契约或配置的交叉改动时，停止受影响的组并改为串行。指定 TASK 时只处理该项。开工前运行 `python3 scripts/vibe.py gate <TASK-ID> --ready`，读取对应任务、PRD、TRD 和目标仓库规则。新建仓库等 `$init-project` 完成首次提交后再实施；能独立开工的其他项可继续。
2. 由主会话按 [Git 协作规范的开工分支规则](../../../standards/33-Git协作规范.md#21-开工分支)核对各目标仓库的分支、HEAD 和工作区，并在派发开发前准备好分支。用户指定的开发分支优先；否则复用本 TRD 的已有分支，缺少时按仓库约定创建，例如 `feature/TRD-001-channel-query`。同一 TRD 的 TASK 共用开发分支。已有仓库从更新后的默认分支创建，新仓库从初始化首次提交创建；业务开发不直接留在默认分支或分离 HEAD。`$repo-sync` 已准备好时直接核对复用，monorepo 也执行此检查。无关改动影响切换或分支归属不明时暂停该仓库。新开工时运行 `python3 scripts/vibe.py task-update <TASK-ID> --status Doing --result "<各仓库开工分支与 HEAD>"`。恢复 `Doing` 时核对并保留已有分支与提交记录，继续未完成的仓库，不重新从默认分支创建。若上次提交后尚未登记，只复用父提交和树都匹配已审记录的实际提交。
3. 按仓库和设计项调用负责的开发子 Agent，传入已核对的开发分支和开工 HEAD，要求写代码前检查分支；用本地 [$tdd](../tdd/SKILL.md) 对确认过的行为测试先行，运行任务相关单测和必要检查。并行开发时，子 Agent 只完成实现和自测，不暂存、不提交；暂存、评审和提交由主会话按任务逐项串行执行，同一仓库同一时间只处理一个任务。暂存前再次核对分支，变化时暂停该仓库；仅暂存本项业务变更。任务进度文档 `tasks/<TRD-ID>-tasks.md` 和无关改动留在暂存区之外，目标仓库为 hub 时也一样。用本地 [$code-review](../code-review/SKILL.md) 评审待提交 diff，按项目要求处理安全评审。修复后重新验证并复审。
4. 提交前核对仍在记录的开发分支，且暂存内容仍是已评审变更，用 `git write-tree` 得到暂存树，并在 `Doing` 的结果中记录分支、开工 HEAD、暂存树和验证结果。每个目标仓库分别用 [$git-commit-message](../git-commit-message/SKILL.md) 从实际暂存 diff 生成提交信息，核对格式与内容后提交到该开发分支。暂存 diff 为空时，核对是否已有可复用的任务提交；缺少可核对的提交时记录原因并标记 `Blocked`。每个仓库提交后立即用 `task-update <TASK-ID> --status Doing --commit <仓库>=<提交号>` 登记。各仓库提交均核对后，用 `task-update <TASK-ID> --status Done --result "<实际验证和评审结果>"` 完成。推送和创建 PR 另需用户授权。
5. 遇到无法确认归属的改动、测试和评审无法通过或提交受阻时，保留现场，用 `task-update <TASK-ID> --status Blocked --result "<原因和已有恢复依据>"` 记录，并继续依赖已满足且工作区互不冲突的任务。用户指定重试某个 `Blocked` 任务时，先确认原因已解除，再用 `task-update <TASK-ID> --status Todo` 恢复。已完成任务直接跳过。
6. TRD 模式下，所有任务 `Done` 后，运行各受影响仓库的全量测试，使用 `python3 scripts/vibe.py task-finish <TRD-ID> --status <Passed 或 Failed> --result "<各仓库实际命令及结果>"` 登记。环境或偶发问题从失败的验证继续。若查实是本次 TRD 范围内的代码回归，用 `vibe.py new TASK` 在同一文档中新增修复任务，填写关联 TD、真实依赖和验收标准，并用 `vibe.py tickets <TRD-ID>` 校验。按同样的测试、评审和提交流程执行后，重新运行全量测试。涉及范围变化时暂停受影响的工作，说明冲突和影响。全量测试已经通过时直接报告。
