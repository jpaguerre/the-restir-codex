"""Searches for diverging pixels after a camera motion in the bistro. usage: boom.py options|motion|warm|long"""

import sys
import bench, numpy as np, run
from concurrent.futures import ThreadPoolExecutor
from img import load

SCENE = "bistro"
folder = run.ROOT / "results/boom"
translation, _ = bench.step(SCENE)

# tag: (method, frames of the motion, options, static frames before the motion)
TESTS = {
    "motion": {
        **{f"cgns_mv{frames}": ("CGNS", frames, {}, 32) for frames in (1, 4, 8, 16)},
        "gather_mv16": ("GATHER", 16, {}, 32),
        "spmis_mv4": ("SPMIS", 4, {}, 32),
    },
    "options": {
        "cgns_notemp": ("CGNS", 16, {"enableTemporalResampling": False}, 32),
        "cgns_r10": ("CGNS", 16, {"gatherRadius": 10.0}, 32),
        "cgns_n4": ("CGNS", 16, {"neighborCount": 4}, 32),
        "cgns_robust": ("CGNS", 16, {"gatherOption": "Robust"}, 32),
        "hist16": ("HIST", 16, {}, 32),
        "ext0_16": ("EXT0", 16, {}, 32),
    },
    "warm": {
        **{f"cgns_w{warm}": ("CGNS", 16, {}, warm) for warm in (500, 1000, 2000)},
        **{f"{method.lower()}_w2000": (method, 16, {}, 2000) for method in ("SPMIS", "GATHER", "HIST")},
    },
    "long": {
        f"{method.lower()}_long{warm}": (method, 16, {}, warm)
        for warm in (2000, 4000)
        for method in ("CGNS", "SPMIS", "CV")
    },
}


def test(item):
    tag, (method, frames, options, warm) = item
    settings = dict(reps=1, warm=warm, step=translation, move=frames, dirs=[1], timeout=250, extra=options)
    log = run.run(run.scene(SCENE), method, "moves", tag, folder, **settings)[2]
    path = folder / f"{tag}_m00.A.output.0.exr"
    if not path.exists():
        return f"{tag} no image {log[-100:]}"
    image = load(path).max(-1)
    values = image[np.isfinite(image)]
    text = f"{tag:22s} max {values.max():10.1f}  >100: {(values > 100).sum():7d}"
    return f"{text}  nonfinite {image.size - values.size:7d}  mean {np.clip(values, 0, 100).mean():.4f}"


with ThreadPoolExecutor(3) as pool:
    for line in pool.map(test, TESTS[sys.argv[1]].items()):
        print(line, flush=True)
