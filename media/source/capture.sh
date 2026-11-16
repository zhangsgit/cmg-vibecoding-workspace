#!/bin/bash
# 在演示项目上真实运行框架命令，捕获输出作为视频素材
set -u
H=$1; O=$2; cd "$H"
P=docs/prd/PRD-001-leave-request.md
rm -f docs/trd/TRD-*.md "$O"/t_*.txt
sed -i '' 's/| 产品负责人 | Closed | 企业 IM |/| 产品负责人 | Open | |/; s/^status: InReview/status: Draft/' $P
run(){ echo "\$ python3 scripts/vibe.py $*"; python3 scripts/vibe.py "$@"; }
run lint > $O/t_lint.txt
run gate PRD-001 > $O/t_gate1.txt
sed -i '' 's/| 产品负责人 | Open | |/| 产品负责人 | Closed | 企业 IM |/; s/^status: Draft/status: InReview/' $P
run gate PRD-001 > $O/t_gate2.txt
{ run new TRD --title "请假申请技术方案" --refs PRD-001; run gate TRD-001; } > $O/t_trd.txt
{ echo '$ python3 scripts/vibe.py trace'; python3 scripts/vibe.py trace | sed -n '5,20p'; } > $O/t_trace.txt
run status > $O/t_status.txt
