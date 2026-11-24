---
name: git-commit-message
description: 根据实际 Git diff 生成一行简体中文 Conventional Commits 提交信息。用于生成提交标题，或由项目实施流程在本地提交前调用。
---

# /git-commit-message

1. 使用用户提供或指定的实际 Git diff。给已暂存变更生成提交信息时，读取目标仓库的 `git diff --cached`。独立调用且未指定范围时，优先取暂存 diff；没有暂存变更时查看工作区 diff。每个仓库单独生成。
2. 依据 [Git 提交规范](../../../standards/33-Git协作规范.md#3-提交规范) 写一行 `<type>: <description>`。`type` 只能是 `feat`、`fix`、`refactor`、`perf`、`docs`、`test`、`build`、`ci`、`chore` 或 `style`。省略 scope。
3. `description` 用简体中文准确概括核心变更，优先用新增、修复、优化、重构、调整、移除或升级等动词开头。省去重复和无关实现细节。只写 diff 能证实的内容。空 diff 时没有可生成的信息。
4. 只返回提交信息这一行，省略正文、尾注、Markdown、引号和解释。该技能负责生成文本，Git 提交由调用流程负责。
