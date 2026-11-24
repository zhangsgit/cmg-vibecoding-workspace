# CLAUDE.md · Claude Code 执行层入口

@AGENTS.md

<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->

主会话负责协调并派生子 Agent。分派包含目标、必读文档和工作边界，详见 `standards/01-Agent协作规范.md`。

- `/write-prd <需求>` 澄清需求并起草 PRD，由产品负责人批准。
- `/write-trd <PRD-ID>` 基于已批准的 PRD 起草 TRD，由技术负责人批准。
- `/to-tickets <TRD-ID>` 提出任务和依赖，确认后写入 `tasks/`。
- `/implement <TASK-ID 或 TRD-ID>` 实现任务，自测、评审并提交代码。

`/vibe-status` 查看进度，`/gate-check <ID>` 检查门禁，`/repo-sync` 准备代码仓库。人工审批命令由门禁输出。

<!-- vibe:end -->

## 项目补充

（本项目对 Claude Code 执行层的补充约定写在这里，位于受管区块之外，框架升级不会覆盖。暂无。）
