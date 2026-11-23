# VibeCoding · AI 研发协作框架（Claude Code / Codex）

一套可复用的**多 Agent AI 研发协作控制面模板**：引入到任何产品项目后，Claude Code 或 Codex 中的多个角色 Agent 会在统一的项目上下文、统一的阶段规范、统一的交付协议与门禁下，按软件全生命周期一步步完成项目；人类在每个关键节点审批把关。

本仓库是**框架源仓库**：按语义化版本打 tag（`v1.1.0`）发布，产品项目通过 `vibe.py framework` 命令初始化与升级。

## 文档入口

- **框架使用说明**（核心理念、目录、生命周期、引入到新项目、升级框架、常用命令）：[standards/README.md](standards/README.md)
- 版本变更与迁移步骤：[CHANGELOG.md](CHANGELOG.md)
- 多工具适配（Claude Code ↔ Codex）：[adapters/README.md](adapters/README.md)
- 端到端示例：[examples/channel-recommendation/README.md](examples/channel-recommendation/README.md)

## 快速开始

```bash
# 新项目：从框架源初始化控制面仓库
python3 scripts/vibe.py framework init --source <框架源地址>

# 已复制框架的项目：登记基线版本，再升级
python3 scripts/vibe.py framework adopt --version 1.0.0 --source <框架源地址>
python3 scripts/vibe.py framework upgrade --dry-run
```

## 框架源仓库的维护

- `framework.yaml`：框架清单，声明框架拥有（owned）、受管区块（managed_blocks）与仅初始化一次（seed）的文件；未列出的路径属于项目层，不分发（如 `examples/`、`media/`、`docs/superpowers/`）。
- `AGENTS.md`、`CLAUDE.md`、`.gitignore` 中的框架内容放在 `vibe:begin` / `vibe:end` 受管区块内。
- 发布规则：补丁版本修正错误；次版本新增规范 / Skill / 命令且向下兼容；主版本包含不兼容变化。每次发布在 `CHANGELOG.md` 按「新增 / 变更 / 修复 / 需人工迁移」记录，并打 `v<版本>` tag。
- 改 Agent / Skill 只改 `.claude/`，再运行 `python3 scripts/codex_sync.py`；复盘中发现的问题按 `standards/60-复盘与度量规范.md` 第 5 节回灌。
- 框架自测：`python3 -m unittest discover tests`。
