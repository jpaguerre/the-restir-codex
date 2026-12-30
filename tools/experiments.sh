#!/bin/bash
# Runs the experiments of the article. usage: tools/experiments.sh [refs|main|conv|studies|psms|denoise|dynamic|evaluate|figures ...]   (default: all, in this order)
# The timings are valid only if no other program uses the GPU. Finished pairs of scene and method are skipped, so an interrupted run can be resumed.
set -u; cd "$(dirname "$0")/.."; mkdir -p logs; PY=${PYTHON:-python}
AREA="coffee veach-ajar kitchen bathroom bathroom2 bedroom glass-of-water lamp staircase staircase2 bistro"; ENV="classroom dining-room living-room"
ALL=PT_DI,RTXDI,RTXDIU,AREA,PT,GI,FG,FGPLUS,GRPT,AREAPT,SPLATB,COND,BDPT,GDPT,PTE           # scenes with area light sources
SKY=PT_DI,RTXDI,RTXDIU,AREA,PT,GI,GRPT,AREAPT,SPLATB,COND,BDPT,PTE                          # programs that support environment maps
NEW=GATHER,MCMC,HIST,PG,SPMIS,CGNS,CV                                                       # common basis and the six reimplementations
DN=kitchen,veach-ajar,bistro,coffee; SEQ=PT,PTAA,GI,FG,FGPLUS,GRPT,GRPTU,COND,CONDU,SPLATB,AREAPT,GATHER,HIST,BDPT,GDPT
refs() { $PY tools/refs.py 16000 $AREA $ENV; $PY tools/refs.py aa 16000 $AREA $ENV; $PY tools/refsrs.py bathroom bathroom2; }
main() {
  for s in $AREA; do $PY tools/bench.py main 2000 40 $s $ALL,$NEW; $PY tools/motion.py main $s $ALL,$NEW; done
  for s in $ENV; do $PY tools/bench.py main 2000 40 $s $SKY,$NEW; $PY tools/motion.py main $s $SKY,$NEW; done; }
conv() { for s in coffee kitchen veach-ajar staircase; do $PY tools/converge.py run $s $ALL,EXT0,$NEW,GRPTU,CONDU; done; $PY tools/converge.py run living-room PT,$NEW,GI,GRPT,AREAPT,SPLATB,COND,BDPT,PT_DI,RTXDI,RTXDIU,AREA; }
studies() {
  $PY tools/extra.py stages kitchen,veach-ajar,bathroom2; $PY tools/extra.py seq kitchen,staircase,veach-ajar PT,SPLATB,GRPT,GI,FG,FGPLUS,COND,BDPT,GDPT
  $PY tools/extra.py cap kitchen,bistro,staircase; $PY tools/extra.py neighbors kitchen,staircase; $PY tools/extra.py equal ${AREA// /,}
  $PY tools/fgrad.py kitchen,bedroom,bistro,veach-ajar; }
psms() { $PY tools/psms.py ref slab_plane,slabs,plane,pool 1280 720 2000000 300; $PY tools/psms.py conv slab_plane,slabs,plane,pool 1280 720 4096 45 PT,PSMS,PSMS_NR; }
denoise() { $PY tools/dnseq.py $DN guides,$SEQ; $PY tools/dn.py $DN $SEQ; $PY tools/dncorr.py; $PY tools/dndomain.py; }   # requires tools/denoise/dn.dll
dynamic() { $PY tools/mkanim.py; $PY tools/dyn.py kitchen,veach-ajar ${SEQ/PTAA,/}; $PY tools/dynm.py kitchen,veach-ajar all; $PY tools/dynhold.py; $PY tools/dynrec.py rec; }
evaluate() { $PY tools/collect.py main; $PY tools/quality.py; mkdir -p results/reval; for s in $AREA $ENV; do $PY tools/reval.py $s; done; $PY tools/gdl1.py ${AREA// /,}; $PY tools/ci.py; }
figures() { $PY tools/report.py; $PY tools/report2.py; $PY tools/tables.py; $PY tools/revtab.py; $PY tools/figs.py teaser scenes pageA pageB motion basis stages seq conv params heat corrfig psms direct; $PY tools/dnfigs.py tab_dn f_dn f_dnscatter tab_dyn f_dyn f_rec; }
[ $# -gt 0 ] || set -- refs main conv studies psms evaluate denoise dynamic figures
for k in "$@"; do echo "$(date +%T) == $k"; $k 2>&1 | tee -a logs/$k.log; done
