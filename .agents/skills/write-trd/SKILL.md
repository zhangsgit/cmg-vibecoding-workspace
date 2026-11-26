---
name: write-trd
description: 基于已批准的 PRD 起草新建、迭代或混合 TRD，明确各仓库的实施与验证。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/write-trd/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$write-trd <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $write-trd

输入：调用时附带的参数（格式：<PRD-ID 或 TRD-ID>）

1. **确定文档。** PRD-ID 用于起草；若该 PRD 已有待续写的 TRD，先定位并复用，有多个候选才确认目标。TRD-ID 用于修订原文档，从 `refs` 找到唯一上游 PRD。统一运行 `python3 scripts/vibe.py gate <PRD-ID> --ready`。只修订 `Draft` 或 `InReview`；已批准的 TRD 先由人类 reopen。
2. **核对仓库。** 读取项目概览、项目补充规范、[TRD 规范](../../../standards/20-TRD规范.md)、`config/project.yaml` 和 `config/repositories.yaml`，按实际拓扑逐仓确认。
   - 单仓业务代码走 `hub` 的 `apps/`。独立迭代仓按配置定位，缺少本地代码时用 `$repo-sync <仓库名>` 准备，只作调研；读仓库的 `AGENTS.md` 后核对代码、技术栈和验证命令。
   - 独立新仓只用用户明确指定的示例。Git 示例记录实际引用的提交；若要纳入未提交内容，先确认并写清范围。没有示例时，自主拟定技术栈、版本、结构、关键依赖和验证方式。核实可访问的目标空仓，区分空仓与访问失败。由用户提供目标远端，初始化和实际构建留给获批后的 `$init-project`。
   - 新工程方案尚未确认，或确需新增、修改仓库登记时，先展示仓库名、URL、类型、技术方案、默认分支、安装和构建命令、示例来源（如有），等用户确认方案。确有登记变更时再写入配置，展示实际差异并等第二次确认后继续。已经确认且内容相符的登记直接复用。
3. **起草与澄清。** 仓库准备条件明确后，由主会话为新稿运行 `python3 scripts/vibe.py new TRD --title "<标题>" --refs <PRD-ID>`，或定位要修订的原文件。调用 `architect` 子 Agent，给出 PRD 与 TRD 路径、目标仓库、已确认方案、适用规范和工作边界。按 TRD 规范的设计原则与复杂度控制复用现有能力，新增机制须有当前需求、契约或实际风险依据；按需说明有实际影响的局限，不要求固定方案数量或穷举风险。按 TRD 规范记录 `repos`、`init_repos`、代码或工程来源、设计项、实施顺序和验证要点。
   - 按正式评审问题修订时，先读取同目录的 `review-<TRD-ID>.md`。默认修订待处理的 `P0`、`P1`，`P2`、`P3` 由用户明确选入。把问题编号、证据和关闭条件交给架构师，修改范围限于待修问题及受影响章节。方案调整仍按现有确认流程办理。把实际改动按编号追加到[评审记录](../trd-review/references/review-record.md)的修订交接中，可将相应问题标为 `RESOLVED`。关闭问题和更新评审基线由 `$trd-review` 在复审时执行。
   - 按 TRD 规范将 PRD 的业务要求落实为必要的技术设计和验证，不要求 PRD 先补技术清单。保留业务含义、用户操作、可观察结果和已确认约束，具体设计内容按当前实施需要确定。
   - 涉及 API、数据或安全时，分别按接口、数据库和安全规范设计。常规细节就地查证。对会改变契约、业务行为、实施方案或验收范围的待定事项，按 [$grill-me](../grill-me/SKILL.md) 集中向负责人确认。PRD 规则需要改动时交回 PRD 流程。仅符合 TRD 规范后置条件的事项可以留待后续，写清负责人、受影响的 TD、最晚确认节点和当前可执行的验证。
   - 涉及鉴权、个人信息、资金、上传、第三方集成或新依赖时，调用 `security` 子 Agent 检查实际草稿。由主会话核对意见，交回架构师修订。修订旧草稿时补上缺失的 `version: 1.0`；保留已有版本，版本升级沿用 reopen 流程。
4. **预审后送审。** 主会话按 [$doc-review](../doc-review/SKILL.md) 对实际草稿执行预审，纳入 `python3 scripts/vibe.py gate <TRD-ID>` 的结果。定位到本稿的阻塞项交回修订或确认，随后复查受影响内容和门禁。预审与门禁均通过后，由主会话把文档状态设置为 `InReview`，交技术负责人用 `$trd-review <TRD-ID>` 正式评审。仍有阻塞时，报告位置、影响和所需决定。获批后可用 `$to-task <TRD-ID>`；新建仓库在实现其任务前用 `$init-project <TRD-ID>` 准备。
