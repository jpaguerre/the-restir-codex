"""Effect of the options of the reference path tracer. usage: refopt.py scenes(,) frames [variants(,)]"""

import sys
import numpy as np, run
from ablation import average, global_reference
from concurrent.futures import ThreadPoolExecutor
from img import block_error, relmse

LIGHTS_IN_GLASS = {"useLightsInDielectricVolumes": True}
VARIANTS = {
    "base": {},
    "nomis": {"useMIS": False},
    "nonee": {"useNEE": False},
    "nonest": {"useNestedDielectrics": False},
    "power": {"emissiveSampler": "Power"},
    "uniform": {"emissiveSampler": "Uniform"},
    "vol": LIGHTS_IN_GLASS,
    "volnomis": {**LIGHTS_IN_GLASS, "useMIS": False},
    "volnonee": {**LIGHTS_IN_GLASS, "useNEE": False},
}
LAMP_BULB = np.s_[245:285, 545:605]


def compare(task):
    scene, name, frames = task
    folder = run.ROOT / "results/reftest" / scene
    image = average(scene, "PT", "opt_" + name, VARIANTS[name], frames, folder)
    if image is None:
        return f"{scene} {name} failed"
    reference = global_reference(scene)
    deviation = np.abs(block_error(image, reference))
    text = f"{scene:14s}{name:9s} ratio {image.mean() / reference.mean():.4f}"
    text += f" relMSE {relmse(image, reference):.4f} largest block deviation {deviation.max():.3f}"
    text += f" blocks > 10% {(deviation > 0.1).mean():.3f}"
    if scene == "lamp":
        text += f" bulb {image[LAMP_BULB].mean():.3f}"
    return text


if __name__ == "__main__":
    names = sys.argv[3].split(",") if len(sys.argv) > 3 else VARIANTS
    tasks = [(scene, name, int(sys.argv[2])) for scene in sys.argv[1].split(",") for name in names]
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(compare, tasks):
            print(line, flush=True)
