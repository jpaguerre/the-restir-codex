"""Which component of ReSTIR PT Enhanced causes its excess energy. usage: pteabl.py scene frames"""

import sys
import run
from ablation import compare_variants

NO_REUSE = dict(enableTemporalReuse=False, enableSpatialReuse=False)
VARIANTS = {
    "default": {},
    "noreuse": NO_REUSE,
    "temporal": dict(enableSpatialReuse=False),
    "spatial": dict(enableTemporalReuse=False),
    "nodup": dict(enableDuplicationMap=False),
    "norr": dict(enableRussianRoulette=False),
    "novec": dict(enableVectorWeights=False),
    "nodual": dict(enableDualMotion=False),
    "noforced": dict(enableForcedNEEReconnect=False),
    "nopre": dict(enablePresampledLights=False),
    "noreuse_nopre": dict(NO_REUSE, enablePresampledLights=False),
    "noreuse_norr": dict(NO_REUSE, enableRussianRoulette=False),
    "noreuse_nonee": dict(NO_REUSE, enableNEE=False),
    "noreuse_nobsdf": dict(NO_REUSE, enableMIS=False, enableBSDFSampling=True),
}

scene, frames = sys.argv[1], int(sys.argv[2])
compare_variants(scene, "PTE", VARIANTS, frames, run.ROOT / "results/pteabl" / scene)
