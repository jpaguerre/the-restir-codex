"""Which component of ReSTIR BDPT causes a deviation from the reference. usage: bdptabl.py scene frames"""

import sys
import run
from ablation import compare_variants

NO_REUSE = dict(useTemporalReuse=False, spatialReusePasses=0)
VARIANTS = {
    "default": {},
    "noreuse": NO_REUSE,
    "nobpt": dict(useBPT=False),
    "noreuse_nobpt": dict(NO_REUSE, useBPT=False),
    "noreuse_noresampling": dict(NO_REUSE, useResampling=False),
    "plain_pt": dict(NO_REUSE, useResampling=False, useBPT=False),
}

scene, frames = sys.argv[1], int(sys.argv[2])
compare_variants(scene, "BDPT", VARIANTS, frames, run.ROOT / "results/bdptabl" / scene)
