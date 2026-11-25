# <项目名> · 研发控制面

> 本仓库是 <项目名> 的控制面（Control Plane）：存放项目知识、PRD 与 TRD；业务代码在独立的代码仓库中。

## 项目简介

<!-- 一两句话：产品定位、目标用户。详细背景见 docs/project/overview.md -->

## Mac 上第一次使用

在 Codex 或 Claude Code 里打开这个项目文件夹。Codex 可以输入 `$macos-environment`，Claude Code 可以输入 `/macos-environment`，先检查 Python 和 Git。缺工具时，AI 会等你确认后协助安装。装完回原聊天说「装好了」，AI 会重新检查。

产品负责人可以直接说「帮我写一份 PRD」。需要正式批准时，等门禁通过，核对 PRD 编号和版本，再在评审聊天里明确回复批准。详见 [Mac 环境检查与安装](standards/README.md#mac-环境检查与安装)。

## 业务仓库

业务仓库清单登记在 `config/repositories.yaml`（键即仓库名），克隆到 `repos/<仓库名>/`，各自独立提交：

```bash
python3 scripts/vibe.py repos sync     # 批量克隆 / 更新业务仓库
python3 scripts/vibe.py repos status   # 各仓库分支与改动
```

## 常用命令

```bash
python3 scripts/vibe.py status                       # 项目状态与待审批
python3 scripts/vibe.py lint                         # 校验所有文档
python3 scripts/vibe.py gate PRD-001                 # 门禁检查
python3 scripts/vibe.py approve PRD-001 --by 张三     # 审批（仅人类）
python3 scripts/vibe.py gate TRD-001 --ready         # 检查能否开始代码生成
```

AI 工具在本仓库根目录启动。Claude Code 用 `/write-prd <需求>`，Codex 用 `$write-prd <需求>`。PRD 和 TRD 获批后，依次用 `to-task` 和 `implement`。

## 研发框架

本项目使用 VibeCoding 研发协作框架，使用说明见 [standards/README.md](standards/README.md)。

```bash
python3 scripts/vibe.py framework status              # 框架版本、可升级版本、本地改过的框架文件
python3 scripts/vibe.py framework upgrade --dry-run   # 预览升级
```

项目特有规范写在 `standards/local/`；项目补充规则写在 `AGENTS.md` / `CLAUDE.md` 受管区块之外。
