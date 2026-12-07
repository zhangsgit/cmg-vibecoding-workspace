# 规范索引

- 开始工作时读 [流程总纲](00-流程总纲.md) 和 [Agent 协作规范](01-Agent协作规范.md)。
- 起草文档时读 [文档通用规范](02-文档通用规范.md)、[PRD 规范](11-PRD规范.md) 或 [TRD 规范](20-TRD规范.md)。
- 预审、正式评审和复审共同遵循[文档评审原则](12-文档评审原则.md)。PRD 使用[轻量评审记录](../.claude/skills/prd-review/references/review-record.md)，TRD 沿用现有记录；记录由技能核对，不新增机器门禁。
- 实现时读 [编码规范](31-编码规范.md) 和 [Git 协作规范](33-Git协作规范.md)，按改动需要查阅接口、数据库、安全和评审规范。
- 项目补充写在 [standards/local/](local/README.md)，优先于通用规范。

---

# 框架使用说明

> 以下是 VibeCoding 研发协作框架的使用说明（框架拥有，随框架升级更新）。项目自己的介绍见根目录 `README.md`。

VibeCoding 的默认流程为 PRD → TRD → 任务编排 → 代码生成。PRD 写需求与验收，TRD 写方案与验证，任务文档写该 TRD 下各项任务的交付、依赖和进度。PRD 和 TRD 分别由产品负责人和技术负责人批准。

## 目录

```
├── AGENTS.md                 项目宪法（工具无关，所有 AI 的最高规则；Codex 入口；受管区块 + 项目补充）
├── CLAUDE.md                 Claude Code 入口（主会话 = orchestrator；受管区块 + 项目补充）
├── README.md                 项目首页（初始化时生成一次，归项目所有）
├── standards/                研发规范（按需读）
│   └── local/                项目补充规范（项目层，升级不触碰）
├── templates/                当前文档、任务和项目入口模板
├── .claude/
│   ├── agents/               项目子 Agent
│   ├── skills/               项目 Skills（斜杠命令）
│   ├── hooks/guard.py        审批门禁 Hook
│   └── settings.json         Hook 与权限配置
├── .codex/                   Codex 执行层
│   ├── agents/               项目子 Agent（由 .claude/agents 生成）
│   ├── hooks.json            审批门禁 Hook（复用 guard.py）
│   └── rules/vibe.rules      禁止命令规则
├── .agents/skills/           项目 Codex Skills（由 .claude/skills 生成）
├── .vibe/framework.lock      框架版本登记（由 vibe.py framework 维护，随项目提交）
├── scripts/vibe.py           新建 / 校验 / 门禁 / 追踪 / 状态 / 审批 / 框架升级 CLI（零依赖）
├── scripts/codex_sync.py     从 .claude/ 生成 Codex 执行层
├── config/                   项目配置、代码仓库清单
├── docs/                     项目概览、PRD、TRD
├── tasks/                    每份 TRD 一份本地任务文档
├── repos/                    业务仓库（按仓库名，hub 不跟踪）
├── adapters/                 多工具适配说明（Claude Code ↔ Codex 映射）
├── tests/                    框架自测
└── .github/                  PR 模板、CODEOWNERS、CI
```

## 默认流程

1. `/write-prd <需求>` 借助项目内的 `grill-me` 澄清并起草 PRD，由产品负责人批准。
2. `/write-trd <PRD-ID>` 调研代码并起草 TRD，由技术负责人批准。
3. `/to-task <TRD-ID>` 生成 `tasks/<TRD-ID>-tasks.md`，列出任务及依赖。
4. `/implement <TRD-ID>` 确认采用任务清单及各项验收方式后按依赖连续执行，也可指定单项。拆任务时写场景、预期、方式、按需数据及证据要求；代码评审、单元测试、浏览器自动化、人工、内部集成与 Python 可按需组合，不强制脚本。选脚本的任务在实施中准备、实际验收前可执行。人工提前准备环境凭证，AI 依据 TRD 的公共环境与 Java/Python 变量映射检查并按授权启动服务。环境同根因最多 3 次不同假设且累计 15 分钟，先到即停，后续任务复用阻塞记录，有新证据再检查。完成后按所选方式验收，记录 workspace 材料版本、业务版本及实际证据。实现与验收分开，独立任务继续，依赖验收结论的任务暂停；必需验收未通过不记整体验证通过。详见[任务拆解规范](30-任务拆解规范.md)。

Codex 中把 `/` 替换为美元符号。历史文档可继续读取和校验。

## Mac 环境检查与安装

在框架目录或项目工作区根目录执行。已有 Git 和可用的 Python 3.9+ 时，直接复用。

| 场景 | 检查 |
|---|---|
| 会话启动时读取项目状态 | 检查 Python |
| 初始化工作区、初始化业务仓库或同步仓库 | 检查 Python 和 Git |
| 想单独确认当前 Mac 的环境 | Codex 用 `$macos-environment`，Claude Code 用 `/macos-environment` |

也可以在终端做只读检查。脚本本身用系统 Shell 运行，缺 Python 或 Git 时也能报告。

```sh
/bin/sh scripts/check_macos_environment.sh all     # 检查 Python 和 Git
/bin/sh scripts/check_macos_environment.sh python  # 仅检查 Python
```

- 缺 Git 时，AI 在取得同意后打开 Apple 的命令行工具安装窗口。按窗口提示完成后回到原聊天。安装包可能一并提供可用的 Python，AI 会重新检查。
- 仍缺 Python 时，AI 可在已有 Homebrew 的电脑上经确认安装 Python。没有 Homebrew 时，按引导使用 [Python 官网的 macOS 安装包](https://www.python.org/downloads/macos/)。
- 检查通过后继续原操作。如果首次提交提示缺少 Git 身份，按提示配置后重试。正式门禁和审批登记须由可运行框架脚本的环境完成。

## 引入到新项目

通过 `npx skills add` 安装用户级 `init-workspace`，在 Codex 打开新项目的空目录后调用 `$init-workspace <业务描述>`。入口自带启动脚本，自动获取固定发布版本，确认项目资料后原地生成并提交，继续在当前目录写 PRD。无需手工 clone 框架和切换项目。

安装需要 Node.js 22.20+ 和可用的 Git；初始化需要 Python 3.9+ 与 Git。发布 `v2.3.1` 标签后执行：

```sh
npx skills add \
  https://github.com/zhangsgit/cmg-vibecoding-workspace/tree/v2.3.1/.agents/skills/init-workspace \
  -g -a codex
```

`-g` 安装到用户级，`-a codex` 指定 Codex，安装范围只包含该 Skill 目录及随附脚本。已有同名入口时先检查来源，备份自行修改的内容后再确认安装。未发现 Skill 时重新打开聊天，必要时重启 Codex。私有仓库需已配置 Git 认证。Claude Code 使用 `.claude/skills/init-workspace` 源目录和 `-a claude-code`。详见 [Skills CLI 安装说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add)。

本地验证时，可将命令中的远程 URL 换成本仓库 `.agents/skills/init-workspace` 的绝对路径。发布前核对启动脚本默认版本与 `framework.yaml` 一致；即使从本地安装，默认初始化使用的框架标签也必须已发布。使用自定义团队框架源或版本时，初始化阶段显式传入 `--source` 和 `--version`，不用 HEAD 替代发布版本。

缓存位于 `${XDG_CACHE_HOME:-~/.cache}/vibecoding/framework/`，按源地址和版本隔离，下载失败不留已发布缓存。初始化保留当前目录，普通复制异常会清理本次创建项；进程被强制终止时可能留下未完成目录，应先检查内容再处理。

以下保留底层命令，供需要手工引导的场景使用。

**方式一：`framework init`（推荐）**

```bash
mkdir <project>-hub && cd <project>-hub && git init
# 先从框架源取得引导脚本（新目录里还没有 scripts/）：
git clone --depth 1 --branch v1.1.0 <框架源地址> /tmp/vibe-src
mkdir -p scripts && cp /tmp/vibe-src/scripts/vibe.py /tmp/vibe-src/scripts/vibe_framework.py scripts/
python3 scripts/vibe.py framework init --source <框架源地址> [--version 1.1.0]
```

引导脚本只是临时入口：`init` 会按所选版本写入该版本自带的 `scripts/vibe.py` 与 `scripts/vibe_framework.py`（覆盖引导副本）。

`init` 按框架清单（`framework.yaml`）写入框架文件与 seed 文件（项目配置、项目概览、`README.md` 等，已存在的不覆盖），并生成 `.vibe/framework.lock` 记录版本；不指定 `--version` 时取最新版本。

**方式二：复制后 `adopt`**

已经手工复制框架源（删除了 `examples/`、`media/`、`docs/superpowers/` 等只属于框架源的内容）的项目，补登记基线版本：

旧版本（如 v1.0.0）自带的 `scripts/vibe.py` 没有 `framework` 命令，需先用新版脚本引导（演练验证过的做法）：

```bash
git clone --depth 1 --branch v1.1.0 <框架源地址> /tmp/vibe-src
cp /tmp/vibe-src/scripts/vibe.py /tmp/vibe-src/scripts/vibe_framework.py scripts/
git add scripts && git commit -m "chore: 引入 framework 命令"   # 升级要求工作区干净
python3 scripts/vibe.py framework adopt --version 1.0.0 --source <框架源地址>
```

adopt 会生成 `.vibe/` 目录：其中的框架源缓存 `.vibe/cache/` 自带 `.gitignore` 会自我忽略（旧版 `.gitignore` 无需改动），只需提交 `.vibe/framework.lock`。

`adopt` 只写锁定文件，并列出与该版本不同的框架文件（本地改过的文件升级时会三方合并）。

**之后的配置（两种方式相同）**：

1. **配置**：
   - `config/project.yaml`：项目名、拓扑（nested / sibling / monorepo，默认 nested）、各门禁审批人；
   - `config/repositories.yaml`：业务仓库清单，键即仓库名（地址、默认分支、负责的开发 Agent），克隆到 `repos/<仓库名>`；
   - `docs/project/overview.md`：项目背景、术语、系统概览、全局技术约定（**所有 Agent 的共同上下文，务必认真写**）。
2. **代码仓库**：已有业务仓库用 `/repo-sync <仓库名>` 同步。每个仓库维护自己的 `AGENTS.md`，可从 `templates/repo/AGENTS.md` 开始补充技术栈、命令和约定。新增的独立业务仓库先在 Git 平台建空仓，再在获批的 TRD 中登记并用 `/init-project` 初始化。生成流程与模板约定见 [TRD 规范](20-TRD规范.md)。
3. **GitHub**：替换 `.github/CODEOWNERS` 中的账号，开启 main 分支保护（PR + CI + 人类批准），AI 使用的凭证不授予合并权限。
4. **开始**：在控制面仓库**根目录**启动 AI 工具（业务代码都在 `repos/` 下，处于 AI 工作目录之内，无需额外授权目录）。

   Claude Code：

   ```
   /write-prd 栏目支持接入第三方推荐数据源，推荐栏目由前端独立渲染
   ```

   Codex（首次启动需信任项目，并用 `/hooks` 审核门禁 Hook，详见 `adapters/README.md`）：

   ```
   $write-prd 栏目支持接入第三方推荐数据源，推荐栏目由前端独立渲染
   ```

5. **只用一种工具时**：只用 Codex 也要保留 `.claude/`，因为它是 Agent / Skill 的来源，`guard.py` 也在那里；只用 Claude Code 时可以删除 `.codex/` 与 `.agents/`。

## 升级框架

框架文件分三类（见框架源的 `framework.yaml`）：

| 类别 | 示例 | 升级时 |
|---|---|---|
| 框架拥有 | `standards/`、`templates/`、`scripts/`、`.claude/`、`.codex/` 等 | 本地没改过直接更新；本地改过则三方合并，冲突列入报告 |
| 受管区块 | `AGENTS.md`、`CLAUDE.md`、`.gitignore` | 只替换 `vibe:begin` 与 `vibe:end` 之间的内容，区块外原样保留 |
| 项目层 / seed | `docs/`、`tasks/`、`config/`、`README.md`、`standards/local/` | 永不触碰 |

```bash
python3 scripts/vibe.py framework status                  # 当前版本、可升级版本、本地改过的框架文件
git switch -c chore/vibe-upgrade-1.2.0                     # 建议在单独分支升级（工作区须干净）
python3 scripts/vibe.py framework upgrade --dry-run        # 预览：将替换 / 合并 / 冲突的文件与 CHANGELOG 条目
python3 scripts/vibe.py framework upgrade [--to 1.2.0]     # 执行升级（默认升到最新）
```

升级完成后自动同步 Codex 执行层、运行框架自测与 `vibe.py lint`、更新 `.vibe/framework.lock`，并输出报告。报告中的「需人工迁移」条目必须逐条处理；有冲突的文件解决冲突标记后再提交，升级通过 PR 由人评审合入。

项目特有约定写在 `standards/local/` 或 `AGENTS.md` / `CLAUDE.md` 受管区块之外，**不要直接改框架文件**，否则每次升级都要合并。

## 人类常用命令

```bash
python3 scripts/vibe.py status                       # 项目状态和待审批
python3 scripts/vibe.py gate PRD-001                 # 门禁检查
python3 scripts/vibe.py approve PRD-001 --by 张三     # 审批（仅人类）
python3 scripts/vibe.py reopen PRD-001 --reason "…"  # 重新打开已批准文档（仅人类）
python3 scripts/vibe.py reopen-info PRD-001 --reason "原因" # 聊天确认前展示负责人、版本和指纹
python3 scripts/vibe.py review-reopen PRD-001 --by 张三 --version 1.0 --reason "原因" --snapshot <指纹> # 负责人明确确认后由 AI 登记
python3 scripts/vibe.py gate TRD-001 --ready         # 检查能否开始编排任务
python3 scripts/vibe.py init-project TRD-001 --check # 预检新建仓库
python3 scripts/vibe.py tickets TRD-001               # 检查任务覆盖、依赖和验收状态
python3 scripts/vibe.py task-check TASK-001 --phase plan # 核对验收计划
python3 scripts/vibe.py task-check TASK-001 --phase prepared # 按需核对可执行脚本与数据入口
python3 scripts/vibe.py task-check TASK-001 --phase delivery # 核对交付证据
python3 scripts/vibe.py task-acceptance TASK-001 --result "补验结果" # Done 后补验
python3 scripts/vibe.py trace                       # 查看需求、设计与任务关联
python3 scripts/vibe.py framework status             # 框架版本与本地改动
python3 -m unittest discover tests                   # 框架自测
python3 scripts/codex_sync.py                        # 修改 .claude/ 后同步 Codex 版
```
