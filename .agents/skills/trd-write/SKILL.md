---
name: trd-write
description: 起草或修改 TRD（技术方案 / 轻量设计卡），含代码调研、API 契约、数据设计、安全评审。PRD 批准后进入技术方案阶段（P3）时使用。
---

<!-- 由 scripts/codex_sync.py 从 .claude/skills/trd-write/SKILL.md 生成，请勿手改 -->

> **Codex 用法**：`$trd-write <参数>` 显式调用，或描述任务由 Codex 自动匹配。
> 文中「调用 `xxx` 子 Agent」= 派生（spawn）`.codex/agents/xxx.toml` 定义的自定义 Agent，分派消息按 `standards/01-Agent协作规范.md` 第 4 节格式；由主会话（orchestrator）派生，子 Agent 不再派生。

# $trd-write：技术方案（P3）

输入：调用时附带的参数（格式：<PRD-ID | TRD-ID> [--lite]）

1. `python3 scripts/vibe.py gate <PRD-ID>`：PRD 必须 Approved。
2. 读 `config/repositories.yaml`，确认相关代码仓库已在本地（否则先 `$repo-sync`）。
3. 调用 `architect` 子 Agent：
   - 【必读】`standards/20-TRD规范.md`（及 22/23/24 按需）、PRD、UXD（如有）、相关 ADR、各仓库 `AGENTS.md`
   - 【边界】只写 `docs/trd/`、`docs/api/`、`docs/adr/`；不改代码；不改 PRD
4. 若 TRD 涉及鉴权、个人信息、资金、上传、第三方、新依赖：调用 `security` 子 Agent 评审 TRD，把意见交 architect 写入「安全设计」章节。
5. `vibe.py lint`、`vibe.py gate <TRD-ID>`（检查 FR 覆盖、TBD、上游状态）。
6. 有"需回退 product"的问题：转 `$prd-write` 处理，由人类 reopen PRD。
7. 门禁通过：提示技术负责人评审 TRD（及 API / ADR），执行 `python3 scripts/vibe.py approve TRD-xxx --by <姓名>`。
