"""VibeCoding 介绍视频生成：分镜 → 帧(Chrome) → 配音(say) → 片段(ffmpeg) → 合成 + 双语字幕。
用法：venv/bin/python build.py <输出目录>
"""
import html as H
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).parent
OUT = HERE / "out"
FRAMES, AUDIO, SEGS = OUT / "frames", OUT / "audio", OUT / "seg"
FF = imageio_ffmpeg.get_ffmpeg_exe()
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VOICE, RATE, PAD = "Tingting", 200, 0.45


def t(name):
    return (OUT / f"t_{name}.txt").read_text(encoding="utf-8")


# ------------------------------------------------------------------ 组件

def head(no, title, sub=""):
    s = f'<div class="sub">{sub}</div>' if sub else ""
    return f'<div class="head"><span class="no">{no}</span><div><div class="title">{title}</div>{s}</div></div>'


def cards(items, cols=3, start=0):
    out = []
    for i, it in enumerate(items):
        icon, title, desc = it
        out.append(f'<div class="card" data-i="{start + i}"><div class="ic">{icon}</div>'
                   f'<div class="ct">{title}</div><div class="cd">{desc}</div></div>')
    return f'<div class="grid" style="grid-template-columns:repeat({cols},1fr)">{"".join(out)}</div>'


def term(text, title="Terminal", tag=""):
    lines = []
    for ln in text.rstrip("\n").splitlines():
        e = H.escape(ln)
        cls = ("cmd" if ln.startswith("$") else "bad" if "❌" in ln or "⛔" in ln
               else "ok" if "✅" in ln else "cm" if ln.startswith("#") else "")
        lines.append(f'<div class="{cls}">{e or "&nbsp;"}</div>')
    tg = f'<span class="tag">{tag}</span>' if tag else ""
    return (f'<div class="term"><div class="tbar"><i></i><i></i><i></i><span>{title}</span>{tg}</div>'
            f'<div class="tbody">{"".join(lines)}</div></div>')


def flow(nodes, start=0, small=False):
    parts = []
    for i, (a, b) in enumerate(nodes):
        if i:
            parts.append('<div class="arrow">→</div>')
        parts.append(f'<div class="node{" sm" if small else ""}" data-i="{start + i}"><b>{a}</b><span>{b}</span></div>')
    return f'<div class="flow">{"".join(parts)}</div>'


def table(headers, rows, start=0):
    th = "".join(f"<th>{h}</th>" for h in headers)
    trs = "".join(f'<tr data-i="{start + i}">' + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
                  for i, r in enumerate(rows))
    return f'<table class="tb"><tr>{th}</tr>{trs}</table>'


def code(text, title):
    return f'<div class="doc"><div class="dt">{title}</div><pre>{H.escape(text)}</pre></div>'


# ------------------------------------------------------------------ 分镜（中文字幕即旁白）

S = []


def scene(body, *lines):
    S.append({"body": body, "lines": lines})


scene(
    '<div class="hero"><div class="badge">Claude Code 版 · AI 研发协作框架</div>'
    '<h1>VibeCoding</h1><h2>多 Agent AI 研发协作架构与规范</h2>'
    '<p>介绍与落地指南 · Introduction &amp; Adoption Guide</p></div>',
    ("大家好，这期视频介绍 VibeCoding AI 研发协作框架，以及如何把它落地到真实的业务项目中。",
     "Hi everyone. This video introduces the VibeCoding AI R&D collaboration framework and how to apply it to a real business project."),
    ("视频分为两部分：先讲框架是什么，再用一个员工请假申请的小项目，完整演示落地过程。",
     "It has two parts: what the framework is, then a full walkthrough using a small employee leave-request project."),
)

scene(
    head("01", "为什么需要它", "Why") + cards([
        ("🧭", "上下文不统一", "各角色的 AI 各说各话"),
        ("🔀", "需求理解偏差", "同一需求，不同解读"),
        ("📉", "层层信息丢失", "需求 → 设计 → 代码逐级失真"),
        ("🎲", "AI 臆造规则", "不确定就自行脑补"),
        ("💬", "结论无法沉淀", "散落在各自的对话里"),
        ("🔍", "缺少追踪验收", "做没做完说不清"),
    ]),
    ("把 AI 引入研发全流程，常常会遇到这些问题。",
     "Bringing AI into the whole development process often runs into these problems.", [0, 1, 2, 3, 4, 5]),
    ("不同角色的 AI 缺少统一背景，对需求理解不一致，需求到设计再到代码层层失真。",
     "AIs in different roles lack shared context, read requirements differently, and meaning erodes from requirements to design to code.", [0, 1, 2]),
    ("AI 会自行脑补业务规则，讨论结论散落在各自的对话里，也缺少统一的追踪和验收机制。",
     "AI invents business rules, conclusions scatter across chats, and there is no unified tracking or acceptance.", [3, 4, 5]),
)

scene(
    head("02", "五条核心理念", "Core ideas") + cards([
        ("⚙️", "规范即代码", "Agent · Skill · 门禁脚本 · Hook"),
        ("📐", "规格驱动", "BRD → PRD → UXD → TRD → TASK"),
        ("🧑‍⚖️", "审批权在人", "AI 起草自检，人类批准"),
        ("🔗", "一切可追踪", "FR → TD → TASK → PR → TC"),
        ("✂️", "按需裁剪", "五条轨道，小改动走轻流程"),
    ], cols=5),
    ("这个框架的核心理念有五条。", "The framework rests on five core ideas.", [0, 1, 2, 3, 4]),
    ("第一，规范即代码：规范不只是文档，还落成 Agent、技能、门禁脚本和钩子，AI 必须照做。",
     "One, standards as code: rules become agents, skills, gate scripts and hooks that AI must follow.", [0]),
    ("第二，规格驱动：每一步都有正式文档，下游只依据已批准的上游。",
     "Two, spec-driven: every step has a formal document, and downstream relies only on approved upstream.", [1]),
    ("第三，审批权在人：AI 负责起草和自检，只有人类能批准文档。",
     "Three, humans approve: AI drafts and self-checks; only humans can approve documents.", [2]),
    ("第四，一切可追踪；第五，按需裁剪，小改动不走重流程。",
     "Four, everything is traceable; five, the process scales, so small changes skip heavy ceremony.", [3, 4]),
)

scene(
    head("03", "三层架构", "Architecture") +
    '<div class="layers">'
    '<div class="layer" data-i="0"><div class="ln">规范层 <em>工具无关</em></div><div class="lc">'
    '<code>AGENTS.md</code> 项目宪法 · <code>standards/</code> 20 份规范 · <code>templates/</code> 15 个模板</div></div>'
    '<div class="layer" data-i="1"><div class="ln">执行层 <em>Claude Code</em></div><div class="lc">'
    '<code>CLAUDE.md</code> · <code>.claude/agents</code> 9 个子 Agent · <code>.claude/skills</code> 17 个斜杠命令</div></div>'
    '<div class="layer" data-i="2"><div class="ln">门禁层 <em>机器强制</em></div><div class="lc">'
    '<code>scripts/vibe.py</code> 校验 · 门禁 · 追踪 · 审批 ｜ <code>.claude/hooks/guard.py</code> 审批拦截</div></div>'
    '<div class="layer ghost" data-i="3"><div class="ln">适配层 <em>未来</em></div><div class="lc">Codex 等其他 AI 工具：只替换执行层</div></div>'
    '</div>',
    ("整个仓库分为三层。", "The repository has three layers.", [0, 1, 2]),
    ("规范层与工具无关，包括项目宪法 AGENTS 文件、二十份规范和十五个模板，是唯一的事实来源。",
     "The standards layer is tool-agnostic: the AGENTS constitution, twenty standards and fifteen templates, the single source of truth.", [0]),
    ("执行层面向 Claude Code，包括九个专业子 Agent 和十七个斜杠命令技能。",
     "The execution layer targets Claude Code: nine specialist sub-agents and seventeen slash-command skills.", [1]),
    ("门禁层由 vibe 脚本和审批钩子组成，负责校验、追踪和拦截。",
     "The gate layer, the vibe script plus an approval hook, validates, traces and blocks.", [2]),
    ("以后要支持 Codex 等其他工具，只需要替换执行层。",
     "To support other tools such as Codex later, only the execution layer is swapped.", [3]),
)

LIFE = [("P0 立项", "BRD"), ("P1 需求", "PRD"), ("P2 设计", "UXD"), ("P3 方案", "TRD·ADR·API"),
        ("P4 拆解", "TASK"), ("P5 开发", "PR"), ("P6 验证", "TEST"), ("P7 发布", "REL"),
        ("P8 运维", "INC·SLO"), ("P9 复盘", "RETRO")]
scene(
    head("04", "全生命周期 · 十个阶段", "Lifecycle") + flow(LIFE[:5], 0, True) + flow(LIFE[5:], 5, True) +
    '<div class="note">每个阶段：负责 Agent ＋ 标准产物 ＋ 人类审批门禁（G0–G7）　｜　复盘结论回灌到规范、模板与 Agent</div>',
    ("框架覆盖软件全生命周期的十个阶段，从立项、需求、体验设计、技术方案，到任务拆解、开发、验证、发布、运维和复盘。",
     "It covers ten stages: initiation, requirements, UX, technical design, task breakdown, development, verification, release, operations and retro.",
     list(range(10))),
    ("每个阶段都有负责的 Agent、标准产物，以及一道由人类把关的门禁。",
     "Each stage has an owning agent, a standard deliverable, and a human-approved gate.", []),
    ("复盘的结论会回灌到规范、模板和 Agent 中，形成持续改进的闭环。",
     "Retro findings feed back into standards, templates and agents, closing the improvement loop.", [9]),
)

scene(
    head("05", "五条流程轨道", "Tracks") + table(
        ["轨道", "适用场景", "必经产物"],
        [["full 完整", "新功能 · 跨仓库 · 新业务规则", "PRD → UXD → TRD → TASK → TEST → REL → RETRO"],
         ["lite 轻量", "单仓库 · ≤3 人日 · 不改契约", "需求卡 → 设计卡 → TASK → TEST"],
         ["bugfix 缺陷", "已上线功能与文档不符", "BUG → TASK → 回归测试"],
         ["hotfix 热修", "线上紧急故障", "INC → TASK → REL → 48h 内复盘"],
         ["spike 预研", "技术可行性验证", "探索结论 → ADR（代码不合入）"]]),
    ("并不是每个需求都要走完整流程，框架提供五条轨道。",
     "Not every request needs the full process; there are five tracks.", [0, 1, 2, 3, 4]),
    ("完整轨道用于新功能和跨仓库改动；轻量轨道用于单仓库的小改动，只需一张需求卡和一张设计卡。",
     "Full is for new features and cross-repo work; lite, for small single-repo changes, needs just a requirement card and a design card.", [0, 1]),
    ("另外还有缺陷修复、线上热修和技术预研三条轨道，由入口命令自动判定。",
     "Bugfix, hotfix and spike tracks complete the set, chosen automatically by the entry command.", [2, 3, 4]),
)

scene(
    head("06", "角色与协作", "Agents") +
    '<div class="orch" data-i="0">🎯 orchestrator（Claude Code 主会话）· 判定轨道 · 拆任务 · 分派 · 汇总</div>' +
    cards([("📝", "product", "BRD / PRD"), ("🎨", "ux-designer", "UXD"), ("🏗️", "architect", "TRD / ADR / API"),
           ("🛡️", "security", "威胁建模 · 安全评审"), ("🖥️", "frontend-dev", "前端实现"), ("🗄️", "backend-dev", "后端实现"),
           ("🔎", "code-reviewer", "代码评审"), ("🧪", "qa", "测试与签收"), ("🚀", "sre", "发布 · 运维")],
          cols=5, start=1) +
    '<div class="note" data-i="10">子 Agent 不直接对话 → 通过文件交接 → 只回传 ≤200 字摘要</div>',
    ("Claude Code 的主会话担任编排者，负责判定轨道、拆分任务和分派工作。",
     "Claude Code's main session is the orchestrator: it picks the track, splits tasks and dispatches work.", [0]),
    ("九个专业子 Agent 各司其职：产品、体验设计、架构、安全、前端、后端、代码评审、测试和运维。",
     "Nine specialist sub-agents: product, UX, architecture, security, frontend, backend, code review, QA and SRE.",
     list(range(1, 10))),
    ("子 Agent 之间不直接对话，而是通过文件交接，只把简短摘要回传给编排者，避免上下文污染。",
     "Sub-agents never talk directly; they hand off through files and return only a short summary, keeping context clean.", [10]),
)

scene(
    head("07", "门禁与审批", "Gates") +
    '<div class="two"><div>' + cards([
        ("📋", "vibe.py gate", "元数据 · 必填章节 · 上游已批准 · TBD 已关闭 · 需求被设计覆盖"),
        ("🛑", "guard.py Hook", "拦截 AI 改为 Approved / 修改审批人 / 执行 approve"),
    ], cols=1) + '</div>' + term(t("guard"), "PreToolUse Hook · 真实输出", "real") + '</div>',
    ("门禁是框架最关键的部分。", "Gates are the heart of the framework.", []),
    ("vibe 脚本会检查文档元数据、必填章节、上游是否已批准、待确认事项是否关闭，以及每条需求是否被设计覆盖。",
     "The vibe script checks metadata, required sections, upstream approval, open questions, and requirement coverage by design.", [0]),
    ("审批钩子则保证审批权在人：AI 一旦尝试把文档改成已批准，或执行审批命令，就会被直接拦截。",
     "The approval hook keeps approval human: any AI attempt to mark a doc approved or run approve is blocked.", [1]),
    ("右边是真实的拦截输出，制作这个框架时，我自己的 AI 也被它拦了下来。",
     "On the right is real output; even the AI that built this framework was stopped by it.", []),
)

scene(
    head("08", "端到端追踪链", "Traceability") +
    flow([("FR-001", "需求"), ("TD-001-01", "设计项"), ("TASK-002", "任务"), ("PR / commit", "代码"),
          ("TC-003", "用例"), ("REL-001", "发布")]) +
    table(["需求", "设计项", "任务", "用例", "缺口"],
          [["FR-001", "TD-001-01", "TASK-001(Done)", "TC-001(通过)", "✅"],
           ["FR-002", "—", "—", "—", "无设计、无任务、无用例"]], start=6),
    ("所有制品通过编号串成一条追踪链：需求、设计项、任务、代码提交、测试用例和发布。",
     "Every artifact links by ID into one chain: requirement, design item, task, commit, test case and release.",
     [0, 1, 2, 3, 4, 5]),
    ("脚本可以自动生成追踪矩阵，哪条需求没有设计、没有任务、没有测试，一眼就能看出来。",
     "The script builds a traceability matrix, so missing design, tasks or tests stand out at a glance.", [7]),
)

scene(
    '<div class="hero"><div class="badge">实战 · Hands-on</div><h2 style="font-size:84px">员工请假申请系统</h2>'
    '<p>Employee Leave Request · 前端 + 后端两个仓库</p>' +
    code("workspace/\n├── leave-hub/   ← 控制面仓库（本框架）\n├── leave-web/   ← 前端仓库\n└── leave-api/   ← 后端仓库",
         "本地工作区 · 同级目录") + '</div>',
    ("接下来进入实战，我们用一个员工请假申请系统来演示落地过程。",
     "Now the hands-on part: an employee leave-request system."),
    ("它有一个前端仓库和一个后端仓库，我们再新建一个控制面仓库，三者放在同级目录。",
     "It has a frontend and a backend repo; we add a control-plane hub repo, all three side by side."),
)

scene(
    head("步骤 1", "引入框架并配置", "Step 1 · Adopt & configure") + '<div class="two">' +
    code("# config/project.yaml\nproject: leave\nname: 员工请假申请\ntopology: multi-repo\napprover_G1: 产品负责人\napprover_G3: 技术负责人\n\n"
         "# config/repositories.yaml\nrepositories:\n  frontend:\n    name: leave-web\n    local_path: ../leave-web\n  backend:\n    name: leave-api\n    local_path: ../leave-api",
         "配置文件") +
    cards([("📦", "① 复制为 leave-hub", "删除 examples 与 docs/superpowers"),
           ("🛠️", "② 填写配置", "project.yaml · repositories.yaml"),
           ("📖", "③ 项目概览", "docs/project/overview.md：业务、术语、技术约定"),
           ("📄", "④ 代码仓库 CLAUDE.md", "技术栈 · 命令 · 约定（templates/repo）")], cols=1) + '</div>',
    ("第一步，把本框架复制为控制面仓库，命名为 leave hub。",
     "Step one: copy this framework as the control-plane repo, named leave-hub.", [0]),
    ("然后填写三份配置：项目配置写清项目名和各门禁审批人，仓库清单登记前后端仓库，项目概览写下业务背景和技术约定。",
     "Then fill three configs: project settings with gate approvers, the repo list with frontend and backend, and the overview with business context and conventions.", [1, 2]),
    ("最后在每个代码仓库放一份 CLAUDE 文件，补充技术栈和常用命令。",
     "Finally, add a CLAUDE file to each code repo with its stack and commands.", [3]),
    ("项目概览是所有 Agent 的共同上下文，一定要认真写。",
     "The overview is every agent's shared context, so write it carefully.", [2]),
)

ROUTE = """> /vibe-start 员工在线提交请假，直属主管在线审批

轨道：full（理由：跨前后端仓库 + 新增业务规则）
路线：
P1 需求   PRD   product      → 审批人：产品负责人
P2 设计   UXD   ux-designer  → 审批人：设计负责人
P3 方案   TRD   architect    → 审批人：技术负责人
P4 拆解   TASK  orchestrator → 审批人：技术负责人
P5 开发   PR    *-dev        → 代码 Owner
P6 验证   TEST  qa           → QA 负责人
P7 发布   REL   sre          → 发布负责人
下一步：/prd-write"""
scene(
    head("步骤 2", "/vibe-start 判定轨道", "Step 2 · Intake & route") + term(ROUTE, "Claude Code · leave-hub"),
    ("第二步，在控制面仓库启动 Claude Code，输入 vibe start 命令，描述需求。",
     "Step two: start Claude Code in the hub and run vibe-start with the requirement."),
    ("编排者判断这是跨前后端、新增业务规则的需求，选择完整轨道，并给出分阶段路线图和每一步的审批人。",
     "The orchestrator sees frontend plus backend and new business rules, picks the full track, and lays out a staged roadmap with approvers."),
)

PRD = """### FR-001：提交请假申请
当员工填写请假类型、起止日期、事由并提交时，
系统应创建「待审批」申请并通知直属主管。

#### AC-001（FR-001）：成功提交
- Given：员工有直属主管
- When：填写完整信息并提交
- Then：生成「待审批」申请，主管收到通知

| BR-002 | 只有直属主管可以审批 |
| TBD-001 | 通知渠道是邮件还是企业 IM？ | 产品负责人 | Open |"""
scene(
    head("步骤 3", "/prd-write 起草需求", "Step 3 · PRD") + '<div class="two">' +
    code(PRD, "docs/prd/PRD-001-leave-request.md（节选）") +
    cards([("🔢", "唯一编号", "FR / BR / AC / TBD"), ("🗣️", "EARS 句式", "当…时，系统应…"),
           ("✅", "Given / When / Then", "每个 FR 至少一条 AC"), ("❓", "不确定 → TBD", "AI 不猜，交给人类决定")], cols=1) +
    '</div>',
    ("第三步，执行 prd write，由产品 Agent 起草需求文档。", "Step three: run prd-write; the product agent drafts the PRD.", []),
    ("每条功能需求都有编号，用 EARS 句式描述行为，并配有给定、当、那么格式的验收标准。",
     "Each requirement has an ID, EARS phrasing and Given-When-Then acceptance criteria.", [0, 1, 2]),
    ("通知渠道是邮件还是企业 IM，产品 Agent 不会自己猜，而是登记为待确认事项。",
     "Email or chat notifications? The agent doesn't guess; it logs an open question.", [3]),
)

scene(
    head("步骤 3", "门禁检查", "Gate check · real output") +
    term(t("gate1") + "\n# 产品负责人答复：使用企业 IM → TBD-001 关闭\n\n" + t("gate2"), "leave-hub", "real"),
    ("运行门禁检查，因为待确认事项还没关闭，门禁不通过。",
     "Running the gate: it fails because the open question isn't closed."),
    ("产品负责人回答使用企业 IM 后，产品 Agent 写回结论，再次检查，门禁通过。",
     "Once the product owner answers \"enterprise chat\", the agent records it and the gate passes."),
)

APPROVE = """# 由产品负责人在自己的终端执行（AI 执行会被 Hook 拦截）
$ python3 scripts/vibe.py approve PRD-001 --by 王产品
✅ PRD-001 已批准（审批人：王产品）

# front matter 自动更新
status: Approved
approvers: [王产品(2026-11-16)]"""
scene(
    head("步骤 4", "人工审批", "Step 4 · Human approval") + term(APPROVE, "产品负责人的终端", "human"),
    ("第四步是人工审批。产品负责人评审文档后，在自己的终端执行审批命令。",
     "Step four is human approval: the product owner reviews, then runs approve in their own terminal."),
    ("注意，这一步只能由人来做，AI 执行会被钩子拦截。",
     "This step is human-only; the hook blocks the AI from doing it."),
)

scene(
    head("步骤 5", "/trd-write 技术方案", "Step 5 · TRD") + term(t("trd"), "leave-hub", "real"),
    ("第五步，执行 trd write，架构 Agent 先调研真实的代码仓库，再编写技术方案。",
     "Step five: run trd-write; the architect agent studies the real repos before writing the design."),
    ("门禁会检查每条需求是否被设计项覆盖。这是在需求文档批准之前运行的真实输出：上游未批准、两条需求还没有设计，都被准确指出。",
     "The gate checks coverage. This real run, before PRD approval, flags the unapproved upstream and two uncovered requirements."),
)

scene(
    head("步骤 6", "拆解与并行开发", "Step 6 · Tasks & build") +
    flow([("TASK-001", "后端 · leave-api"), ("TASK-002", "前端 · leave-web"), ("code-reviewer", "AI 预审"),
          ("代码 Owner", "人工评审 · 合并")]) +
    cards([("🧩", "/task-breakdown", "一个任务 = 一个仓库 + 一个 PR"), ("⚡", "/implement", "前后端 Agent 并行 · 测试先行"),
           ("🔎", "/code-review", "对照 TRD 分级意见"), ("👤", "人类合并", "Agent 无合并权限")], cols=4, start=4),
    ("第六步，技术方案批准后，用 task breakdown 拆成任务卡，每个任务对应一个仓库、一个 PR。",
     "Step six: once the design is approved, task-breakdown creates task cards, one repo and one PR each.", [0, 1, 4]),
    ("接着用 implement 命令，前端和后端 Agent 并行开发，测试先行，完成后由代码评审 Agent 预审，最后由人类合并。",
     "Then implement runs frontend and backend agents in parallel, test-first; the review agent pre-reviews and a human merges.",
     [2, 3, 5, 6, 7]),
)

scene(
    head("步骤 7", "测试与追踪", "Step 7 · Test & trace") + term(t("trace"), "leave-hub", "real"),
    ("第七步，测试 Agent 依据验收标准设计并执行用例，失败的用例会自动登记缺陷。",
     "Step seven: the QA agent designs and runs cases from the acceptance criteria; failures become bugs."),
    ("追踪矩阵会实时显示每条需求的设计、任务和测试进度，所有缺口清零后才能签收。",
     "The matrix shows design, task and test progress per requirement; sign-off waits until every gap closes."),
)

scene(
    head("步骤 8", "发布与复盘", "Step 8 · Release & retro") +
    flow([("/release-plan", "发布步骤 · 回滚方案"), ("人类发布", "灰度 · 观察指标"), ("/retro", "无责复盘"),
          ("知识回灌", "规范 · 模板 · Agent")]),
    ("第八步，运维 Agent 编写发布计划和回滚方案，发布由人执行。",
     "Step eight: the SRE agent writes the release and rollback plan; humans execute the release.", [0, 1]),
    ("上线一两周后执行复盘，把发现的问题回灌到规范、模板和 Agent 里，下一次 AI 就不会再犯同样的错。",
     "A week or two later, run a retro and feed lessons back into standards, templates and agents so AI won't repeat them.", [2, 3]),
)

scene(
    head("09", "日常命令速查", "Cheat sheet") + '<div class="two">' +
    code("/vibe-start <需求>   入口：判定轨道、建任务卡\n/vibe-status         进度 · 待审批 · TBD\n/prd-write  /trd-write  /ux-write\n"
         "/task-breakdown      拆任务\n/implement TASK-xxx  开发\n/code-review         评审\n/test-plan  /test-run\n"
         "/release-plan  /retro\n/gate-check <ID>     门禁检查", "AI 侧 · Claude Code 斜杠命令") +
    code("python3 scripts/vibe.py status\npython3 scripts/vibe.py gate PRD-001\npython3 scripts/vibe.py trace --write\n\n"
         "# 仅人类\npython3 scripts/vibe.py approve PRD-001 --by 张三\npython3 scripts/vibe.py reopen PRD-001 --reason \"…\"",
         "人类侧 · 终端") + '</div>',
    ("最后总结一下日常最常用的命令。", "Finally, the commands you'll use most."),
    ("AI 侧用 vibe start 开始、vibe status 看进度、gate check 查门禁；人类侧用 approve 审批，用 reopen 重新打开已批准的文档。",
     "AI side: vibe-start to begin, vibe-status for progress, gate-check for gates. Human side: approve, and reopen for approved docs."),
)

scene(
    '<div class="hero"><h1 style="font-size:120px">VibeCoding</h1>'
    '<h2>统一的知识 · 统一的规范 · 统一的交付协议</h2><p>Shared knowledge · Shared standards · Shared delivery protocol</p></div>',
    ("让多个 AI 在统一的知识、统一的规范和统一的交付协议下协同工作，这就是 VibeCoding 框架的目标。感谢观看。",
     "Many AIs working together under shared knowledge, shared standards and a shared delivery protocol: that is VibeCoding's goal. Thanks for watching."),
)

# ------------------------------------------------------------------ 样式

CSS = """
:root{--bg:#0B1020;--panel:#141B2E;--line:#26304A;--ac:#7C9BFF;--ac2:#B78CFF;--ok:#3DDC97;--bad:#FF6B6B;--am:#FFC857;--tx:#E8ECF8;--mu:#8A94B0}
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:radial-gradient(1200px 700px at 85% -10%,#1B2550 0%,transparent 60%),var(--bg);
 color:var(--tx);font-family:"PingFang SC","Hiragino Sans GB",sans-serif}
.stage{position:absolute;left:0;top:0;width:1920px;height:850px;padding:56px 96px 0}
.head{display:flex;gap:28px;align-items:center;margin-bottom:40px}
.no{font:700 30px/1 "SF Mono",Menlo,monospace;color:var(--bg);background:linear-gradient(90deg,var(--ac),var(--ac2));padding:14px 18px;border-radius:12px}
.title{font-size:56px;font-weight:700}.sub{font-size:24px;color:var(--mu);margin-top:6px;letter-spacing:2px;text-transform:uppercase}
.grid{display:grid;gap:22px}
.card{background:var(--panel);border:2px solid var(--line);border-radius:18px;padding:26px 26px;transition:none}
.ic{font-size:44px}.ct{font-size:31px;font-weight:700;margin:10px 0 8px}.cd{font-size:22px;color:var(--mu);line-height:1.45}
.on{border-color:var(--ac)!important;box-shadow:0 0 0 4px rgba(124,155,255,.25),0 12px 40px rgba(124,155,255,.18);background:#1A2342!important}
.hero{display:flex;flex-direction:column;align-items:center;justify-content:center;height:780px;text-align:center;gap:22px}
.hero h1{font-size:150px;letter-spacing:4px;background:linear-gradient(90deg,var(--ac),var(--ac2));-webkit-background-clip:text;color:transparent}
.hero h2{font-size:56px;font-weight:600}.hero p{font-size:30px;color:var(--mu)}
.badge{font-size:26px;color:var(--ac);border:2px solid var(--ac);padding:8px 22px;border-radius:999px}
.layers{display:flex;flex-direction:column;gap:20px}
.layer{display:flex;align-items:center;gap:30px;background:var(--panel);border:2px solid var(--line);border-radius:18px;padding:30px 36px}
.layer.ghost{border-style:dashed;opacity:.8}
.ln{font-size:36px;font-weight:700;width:330px}.ln em{display:block;font-style:normal;font-size:20px;color:var(--mu);font-weight:400}
.lc{font-size:28px;color:#C9D1EA}code{font-family:"SF Mono",Menlo,monospace;color:var(--am);font-size:.92em}
.flow{display:flex;align-items:stretch;gap:14px;margin:18px 0 26px}
.node{flex:1;background:var(--panel);border:2px solid var(--line);border-radius:16px;padding:24px 18px;text-align:center}
.node b{display:block;font-size:30px}.node span{display:block;margin-top:8px;font-size:22px;color:var(--mu)}
.node.sm b{font-size:27px}.arrow{display:flex;align-items:center;font-size:36px;color:var(--ac)}
.note{margin-top:26px;font-size:27px;color:#C9D1EA;background:rgba(124,155,255,.08);border-left:5px solid var(--ac);padding:18px 24px;border-radius:8px}
.tb{width:100%;border-collapse:separate;border-spacing:0 10px;font-size:27px}
.tb th{text-align:left;color:var(--mu);font-weight:500;padding:0 22px;font-size:22px}
.tb td{background:var(--panel);padding:18px 22px;border-top:2px solid var(--line);border-bottom:2px solid var(--line)}
.tb td:first-child{border-left:2px solid var(--line);border-radius:12px 0 0 12px;font-weight:700;white-space:nowrap}
.tb td:last-child{border-right:2px solid var(--line);border-radius:0 12px 12px 0}
.tb tr.on td{border-color:var(--ac);background:#1A2342}
.orch{font-size:30px;font-weight:700;text-align:center;padding:22px;border-radius:16px;margin-bottom:24px;
 background:linear-gradient(90deg,rgba(124,155,255,.18),rgba(183,140,255,.18));border:2px solid var(--line)}
.term{background:#070A14;border:2px solid var(--line);border-radius:16px;overflow:hidden;flex:1}
.tbar{display:flex;align-items:center;gap:10px;background:#11172A;padding:14px 20px;font-size:20px;color:var(--mu)}
.tbar i{width:14px;height:14px;border-radius:50%;background:#FF5F57}.tbar i:nth-child(2){background:#FEBC2E}.tbar i:nth-child(3){background:#28C840}
.tbar span{margin-left:12px}.tag{margin-left:auto!important;color:var(--bg);background:var(--ok);padding:2px 12px;border-radius:6px;font-weight:700}
.tbody{padding:22px 28px;font:24px/1.55 "SF Mono",Menlo,"PingFang SC",monospace;white-space:pre-wrap}
.cmd{color:#7FD4FF}.bad{color:var(--bad)}.ok{color:var(--ok)}.cm{color:var(--mu)}
.two{display:grid;grid-template-columns:1.25fr 1fr;gap:30px;align-items:start}
.doc{background:#070A14;border:2px solid var(--line);border-radius:16px;overflow:hidden}
.dt{background:#11172A;padding:14px 22px;font-size:21px;color:var(--mu)}
.doc pre{padding:22px 26px;font:23px/1.55 "SF Mono",Menlo,"PingFang SC",monospace;white-space:pre-wrap;color:#D6DDF2}
.hero .doc{text-align:left;margin-top:20px;width:900px}
.two .grid{gap:16px}.two .card{padding:18px 24px;display:grid;grid-template-columns:56px 1fr;column-gap:14px;align-items:center}
.two .ic{font-size:38px;grid-row:span 2}.two .ct{font-size:28px;margin:0 0 4px}.two .cd{font-size:21px}
.orch+.grid .card{padding:18px 22px}.orch+.grid .ic{font-size:36px}.orch+.grid .ct{font-size:27px;margin:6px 0 4px}
.subs{position:absolute;left:0;right:0;bottom:0;height:230px;display:flex;flex-direction:column;align-items:center;justify-content:center;
 background:linear-gradient(180deg,rgba(5,8,18,0) 0%,rgba(5,8,18,.88) 28%,rgba(5,8,18,.96) 100%);padding:0 120px;text-align:center}
.zh{font-size:40px;font-weight:600;line-height:1.35;text-shadow:0 2px 6px #000}
.en{font-size:27px;color:#BFC8E6;margin-top:10px;line-height:1.35;text-shadow:0 2px 6px #000}
.prog{position:absolute;left:0;bottom:0;height:6px;background:linear-gradient(90deg,var(--ac),var(--ac2))}
"""


def frame_html(body, zh, en, hl, progress):
    rule = "".join(f'[data-i="{i}"]' + ("," if k < len(hl) - 1 else "") for k, i in enumerate(hl))
    on = f"{rule}{{border-color:var(--ac)!important;box-shadow:0 0 0 4px rgba(124,155,255,.25),0 12px 40px rgba(124,155,255,.18);background:#1A2342!important}}" if hl else ""
    on += "".join(f'tr[data-i="{i}"] td{{border-color:var(--ac)!important;background:#1A2342!important}}' for i in hl)
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{on}</style></head><body>'
            f'<div class="stage">{body}</div><div class="subs"><div class="zh">{H.escape(zh)}</div>'
            f'<div class="en">{H.escape(en)}</div></div><div class="prog" style="width:{progress * 100:.2f}%"></div></body></html>')


def speech(zh):
    return zh.replace("vibe start", "vibe start").replace("、", "，")


def duration(path):
    r = subprocess.run([FF, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(dest: Path):
    for d in (FRAMES, AUDIO, SEGS):
        d.mkdir(parents=True, exist_ok=True)
    items = [(si, li, ln) for si, sc in enumerate(S) for li, ln in enumerate(sc["lines"])]
    # 1. 配音
    durs = []
    for n, (si, li, ln) in enumerate(items):
        a = AUDIO / f"{n:03d}.aiff"
        if not a.exists():
            subprocess.run(["say", "-v", VOICE, "-r", str(RATE), "-o", str(a), speech(ln[0])], check=True)
        durs.append(duration(a) + PAD + (0.5 if li == len(S[si]["lines"]) - 1 else 0))
    total = sum(durs)
    # 2. 画面
    elapsed = 0.0
    for n, (si, li, ln) in enumerate(items):
        zh, en = ln[0], ln[1]
        hl = ln[2] if len(ln) > 2 else []
        elapsed += durs[n]
        hp = FRAMES / f"{n:03d}.html"
        hp.write_text(frame_html(S[si]["body"], zh, en, hl, elapsed / total), encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=1920,1080", f"--screenshot={FRAMES / f'{n:03d}.png'}", hp.as_uri()],
                       check=True, capture_output=True)
    # 3. 片段
    for n, d in enumerate(durs):
        subprocess.run([FF, "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(FRAMES / f"{n:03d}.png"),
                        "-i", str(AUDIO / f"{n:03d}.aiff"), "-filter_complex", "[1:a]aresample=48000,apad[a]",
                        "-map", "0:v", "-map", "[a]", "-t", f"{d:.3f}", "-c:v", "libx264", "-preset", "medium",
                        "-tune", "stillimage", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                        "-c:a", "aac", "-b:a", "160k", "-ac", "2", str(SEGS / f"{n:03d}.mp4")], check=True)
    # 4. 合成
    lst = OUT / "list.txt"
    lst.write_text("".join(f"file '{SEGS / f'{n:03d}.mp4'}'\n" for n in range(len(durs))), encoding="utf-8")
    dest.mkdir(parents=True, exist_ok=True)
    mp4 = dest / "VibeCoding-介绍与落地指南.mp4"
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    # 5. 字幕文件
    zh_srt, en_srt, bi_srt, t0 = [], [], [], 0.0
    for n, (si, li, ln) in enumerate(items):
        span = f"{srt_time(t0)} --> {srt_time(t0 + durs[n] - 0.15)}"
        zh_srt.append(f"{n + 1}\n{span}\n{ln[0]}\n")
        en_srt.append(f"{n + 1}\n{span}\n{ln[1]}\n")
        bi_srt.append(f"{n + 1}\n{span}\n{ln[0]}\n{ln[1]}\n")
        t0 += durs[n]
    for name, body in (("zh", zh_srt), ("en", en_srt), ("zh-en", bi_srt)):
        (dest / f"VibeCoding-介绍与落地指南.{name}.srt").write_text("\n".join(body), encoding="utf-8")
    print(f"完成：{mp4}  时长 {total / 60:.1f} 分钟，{len(items)} 句")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
