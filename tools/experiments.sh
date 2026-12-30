#!/bin/bash
# Runs the experiments of the article; finished pairs of scene and method are skipped. Default: all steps.
# usage: tools/experiments.sh [refs main conv studies psms evaluate denoise dynamic figures]

# The timings are valid only if no other program uses the GPU.
set -u
cd "$(dirname "$0")/.."
mkdir -p logs
PY=${PYTHON:-python}

AREA="coffee veach-ajar kitchen bathroom bathroom2 bedroom glass-of-water lamp staircase staircase2 bistro"
ENVIRONMENT="classroom dining-room living-room"

# methods for scenes with area light sources, and those that support environment maps
METHODS=PT_DI,RTXDI,RTXDIU,AREA,PT,GI,FG,FGPLUS,GRPT,AREAPT,SPLATB,COND,BDPT,GDPT,PTE
ENVIRONMENT_METHODS=PT_DI,RTXDI,RTXDIU,AREA,PT,GI,GRPT,AREAPT,SPLATB,COND,BDPT,PTE

# common basis and our six reimplementations
EXTENSIONS=GATHER,MCMC,HIST,PG,SPMIS,CGNS,CV

DENOISING_SCENES=kitchen,veach-ajar,bistro,coffee
DENOISING_METHODS=PT,PTAA,GI,FG,FGPLUS,GRPT,GRPTU,COND,CONDU,SPLATB,AREAPT,GATHER,HIST,BDPT,GDPT
DYNAMIC_METHODS=PT,GI,FG,FGPLUS,GRPT,GRPTU,COND,CONDU,SPLATB,AREAPT,GATHER,HIST,BDPT,GDPT

refs() {
  $PY tools/refs.py 16000 $AREA $ENVIRONMENT
  $PY tools/refs.py aa 16000 $AREA $ENVIRONMENT
  $PY tools/refsrs.py bathroom bathroom2
}

main() {
  local scene
  for scene in $AREA; do
    $PY tools/bench.py main 2000 40 $scene $METHODS,$EXTENSIONS
    $PY tools/motion.py main $scene $METHODS,$EXTENSIONS
  done
  for scene in $ENVIRONMENT; do
    $PY tools/bench.py main 2000 40 $scene $ENVIRONMENT_METHODS,$EXTENSIONS
    $PY tools/motion.py main $scene $ENVIRONMENT_METHODS,$EXTENSIONS
  done
}

conv() {
  $PY tools/converge.py run coffee,kitchen,veach-ajar,staircase $METHODS,EXT0,$EXTENSIONS,GRPTU,CONDU
  $PY tools/converge.py run living-room ${ENVIRONMENT_METHODS%,PTE},$EXTENSIONS
}

studies() {
  $PY tools/extra.py stages kitchen,veach-ajar,bathroom2
  $PY tools/extra.py seq kitchen,staircase,veach-ajar PT,SPLATB,GRPT,GI,FG,FGPLUS,COND,BDPT,GDPT
  $PY tools/extra.py cap kitchen,bistro,staircase
  $PY tools/extra.py neighbors kitchen,staircase
  $PY tools/extra.py equal ${AREA// /,}
  $PY tools/fgrad.py kitchen,bedroom,bistro,veach-ajar
}

psms() {
  $PY tools/psms.py ref slab_plane,slabs,plane,pool 1280 720 2000000 300
  $PY tools/psms.py conv slab_plane,slabs,plane,pool 1280 720 4096 45 PT,PSMS,PSMS_NR
}

# requires tools/denoise/dn.dll
denoise() {
  $PY tools/dnseq.py $DENOISING_SCENES guides,$DENOISING_METHODS
  $PY tools/dn.py $DENOISING_SCENES $DENOISING_METHODS
  $PY tools/dncorr.py
  $PY tools/dndomain.py
}

dynamic() {
  $PY tools/mkanim.py
  $PY tools/dyn.py kitchen,veach-ajar $DYNAMIC_METHODS
  $PY tools/dynm.py kitchen,veach-ajar all
  $PY tools/dynhold.py
  $PY tools/dynrec.py rec
}

evaluate() {
  local scene
  $PY tools/collect.py main
  $PY tools/quality.py
  for scene in $AREA $ENVIRONMENT; do
    $PY tools/reval.py $scene
  done
  $PY tools/gdl1.py ${AREA// /,}
  $PY tools/ci.py
}

figures() {
  $PY tools/report.py
  $PY tools/report2.py
  $PY tools/tables.py
  $PY tools/revtab.py
  $PY tools/figs.py teaser scenes pageA pageB motion basis stages seq conv params heat corrfig psms direct
  $PY tools/dnfigs.py tab_dn f_dn f_dnscatter tab_dyn f_dyn f_rec
}

if [ $# -eq 0 ]; then
  set -- refs main conv studies psms evaluate denoise dynamic figures
fi
for part in "$@"; do
  echo "$(date +%T) == $part"
  $part 2>&1 | tee -a "logs/$part.log"
done
