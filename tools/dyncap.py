"""Confidence limit of ReSTIR BDPT: static error, and lag behind a moving light. usage: dyncap.py scene"""

import sys
import metrics, numpy as np, run
from dyn import render
from dynm import brightness_ratio, visible_lights
from img import relmse

scene = sys.argv[1]
folder = run.ROOT / "results/dyncap" / scene
reference = metrics.ref(scene, "BDPT")
lights = visible_lights(scene)

for limit in (1, 2, 5, 10, 20):
    tag = f"h{limit:02d}"
    image = lambda condition, i: folder / f"{tag}_{condition}_0{i}.A.output.0.exr"
    if not image("L", 1).exists():
        settings = dict(warm=64, hold=64, dirs2=[1, -1], conds=["", "L"], reps=2, timeout=100)
        code, _, log = render(scene, "BDPT", folder, tag, extra={"Mcap": limit}, **settings)
        if code:
            print(limit, code, log[-300:])
    for condition, label in (("S", "static"), ("L", "moving light")):
        frames = [metrics.frame(image(condition, i), "BDPT") for i in (0, 1)]
        error = np.mean([relmse(frame, reference) for frame in frames])
        ratio = np.mean([brightness_ratio(frame, reference, ~lights) for frame in frames])
        print(f"{scene} limit {limit}, {label}: relMSE {error:.3f}, ratio {ratio:.2f}", flush=True)
