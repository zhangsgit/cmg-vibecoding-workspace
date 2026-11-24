# AGENTS.md · 项目宪法
<!-- vibe:begin 框架内容，升级时自动替换，请勿在区块内修改 -->

## 工作范围

本仓库维护项目上下文、研发规范、PRD、TRD 和本地任务卡。业务仓库登记在 `config/repositories.yaml`，默认位于 `repos/<仓库名>/`，各自管理 Git。单仓模式的业务代码位于 `apps/`。

## 默认流程

1. `$write-prd <需求>`。先澄清需求，再写规则、页面行为和验收标准。由产品负责人批准。
2. `$write-trd <PRD-ID>`。调研实际代码，写明改动方案、实施顺序和验证要点。由技术负责人批准。
3. `$to-tickets <TRD-ID>`。提出分工与依赖，确认后写入 `tasks/`。
4. `$implement <TASK-ID 或 TRD-ID>`。按任务和依赖实现、测试、评审并提交到目标仓库的当前开发分支。

## 工作规则

- 会话开始运行 `python3 scripts/vibe.py status --brief`。开始工作前读 `docs/project/overview.md` 和当前阶段的规范，查代码前读目标仓库的 `AGENTS.md`。
- 业务规则由人类确认，代码事实从实际仓库核对。遇到会影响交付的未决问题，直接确认后写入对应 PRD 或 TRD。
- `vibe.py gate <ID>` 检查文档能否送审，`vibe.py gate <ID> --ready` 检查能否进入下一阶段。审批和 reopen 由人类执行。Agent 不改已批准文档、审批状态或审批人字段。
- 遇到需求、设计或代码冲突时，停止受影响的工作，明确冲突位置和影响。只改当前范围内的文件。
- 用 FR、TD 和 TASK 关联需求、设计和代码。提交关联 TASK 与 TRD，任务卡记录实际验证及提交号。
- 文档、注释和提交说明使用中文。ID、目录名和代码标识符使用英文。

## 执行层

- 主会话负责协调，按阶段 Skill 委派给对应子 Agent。子 Agent 由主会话派生，分派格式见 `standards/01-Agent协作规范.md`。
- Claude Code 使用 `/write-prd`、`/write-trd`、`/to-tickets`、`/implement`。Codex 用相同名称，前缀换成美元符号。
- Agent 和 Skill 的来源在 `.claude/`。更改后运行 `python3 scripts/codex_sync.py`，生成 `.codex/agents/` 和 `.agents/skills/`。

<!-- vibe:end -->

## 9. 项目补充规则

项目特有规范见 `standards/local/`，与通用规范冲突时以项目补充为准。

### 整份 TRD 的任务文档与提交

`$to-tickets` 把已批准 TRD 的任务写入 `tasks/<TRD-ID>.md`。启动 `$implement` 时确认采用对应的任务清单。任务文档记录每项任务的依赖、状态、实际验证和各仓库提交号，用提交号追踪 TASK、TRD 和代码。

自动提交前用 `$git-commit-message` 根据对应仓库的暂存 diff 生成单行提交信息。格式和类型见 [Git 提交规范](standards/33-Git协作规范.md#3-提交规范)。

### PRD 和 TRD 的聊天审批

`$prd-review` 和 `$trd-review` 可以在评审及门禁通过后，接收项目配置中对应负责人的明确批准。负责人须确认当前展示的文档编号和版本。主会话可通过 `vibe.py review-approve` 登记这次决定，沿用现有审批字段。脚本核对审批人和评审指纹，同一个指纹只适用于当时评审的内容。

原有终端审批和 `reopen` 继续由人类执行。Agent 通过上述入口记录决定，正文修改和审批字段的直接写入仍受原有规则约束。
