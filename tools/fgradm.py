"""Measures the images of fgrad.py. usage: fgradm.py scenes(,)"""

import json, sys
import metrics, numpy as np, run
from fgrad import FOLDER, RADII
from img import block_error, load, relmse

results = json.loads((run.ROOT / "results/main/metrics.json").read_text())
line = "{:10s} relMSE {:.3f} long {:.4f} ratio {:.3f} deviation {:.3f}"

for scene in sys.argv[1].split(","):
    reference = metrics.ref(scene, "FG")
    stored = results[scene]["FG"]
    print(scene)
    print(line.format("default", *[stored[key] for key in ("still", "long", "ratio", "bias")]))
    for radius in RADII:
        frames = [load(path) for path in sorted((FOLDER / scene).glob(f"r{radius}_0?.A.output.0.exr"))]
        average = np.nan_to_num(load(FOLDER / scene / f"r{radius}_long.A.output.0.exr"))
        error = np.mean([relmse(frame, reference) for frame in frames])
        deviation = np.median(np.abs(block_error(average, reference)))
        ratio = average.mean() / reference.mean()
        print(line.format(f"r{radius}", error, relmse(average, reference), ratio, deviation), flush=True)
