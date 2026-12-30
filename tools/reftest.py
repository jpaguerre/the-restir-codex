"""Compares the path tracers of the programs in one scene. usage: reftest.py scene frames [programs(,)]"""

import sys
import run
from ablation import average, global_reference
from img import relmse

PROGRAMS = [
    "ReSTIR-PT-Enhanced",
    "ReSTIR-FG",
    "ReSTIR-BDPT",
    "gradient-restir",
    "Reservoir-Splatting",
    "conditional-restir",
    "Guided-ReSTIR-FG-Plus",
    "Area-ReSTIR",
]

scene, frames = sys.argv[1], int(sys.argv[2])
folder = run.ROOT / "results/reftest" / scene
reference = global_reference(scene)
for program in sys.argv[3].split(",") if len(sys.argv) > 3 else PROGRAMS:
    image = average(scene, f"PT@{program}", f"PT_{program}", {}, frames, folder)
    if image is not None:
        ratio = image.mean() / reference.mean()
        print(f"{program:24s} ratio {ratio:.4f} relMSE {relmse(image, reference):.5f}", flush=True)
