---
name: code-review
description: 对指定 PR、分支或任务的代码变更做 AI 预评审（对照任务卡与 TRD，按评审规范分级输出意见）。开发提交 PR 后、人类评审前使用。
argument-hint: <TASK-ID | PR 号 | 分支名>
---

# /code-review：代码评审

输入：$ARGUMENTS

1. 确定评审范围：任务卡 → 仓库与分支；PR 号 → `gh pr diff`；分支 → `git diff <default_branch>...<branch>`。
2. 调用 `code-reviewer` 子 Agent，提供：任务卡路径、TRD / API 路径、仓库路径、diff 获取方式。
3. 涉及鉴权、敏感数据、上传、新依赖时，同时调用 `security` 子 Agent 评审 diff。
4. 合并两份意见，按 🔴/🟠/🟡/💬 排序输出给人类，并在任务卡「进展记录」记一条评审结论。
5. 结论「需修改」：询问人类是否交回开发 Agent 修复（见 `/implement` 第 6 步）。

AI 评审不替代人类批准。
