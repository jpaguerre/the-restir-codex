"""relMSE with different shares of excluded pixels -> results/reval/<scene>.json. usage: reval.py scene"""

import json, sys
import metrics, numpy as np, run

EXCLUDED = (0.001, 0.0001, 0)

scene = sys.argv[1]
folder = run.ROOT / "results/main"
stored = json.loads((folder / "metrics.json").read_text())[scene]


def trimmed_errors(paths, method, reference):
    """Mean over the frames of the error for every share of excluded pixels."""
    results = []
    for path in paths:
        error = (metrics.frame(path, method) - reference) ** 2 / (reference * reference + 0.01)
        error = np.sort(error.mean(-1).ravel())
        results.append([error[: int(len(error) * (1 - share))].mean() for share in EXCLUDED])
    return [float(value) for value in np.mean(results, 0)]


output = {}
for method, values in stored.items():
    still = sorted((folder / scene).glob(f"{method}_s0?.A.output.0.exr"))[::4]
    moving = sorted((folder / scene).glob(f"{method}_m0?.A.output.0.exr"))[:2]
    reference = metrics.ref(scene, method)
    output[method] = dict(
        s=trimmed_errors(still, method, reference),
        m=trimmed_errors(moving, method, reference),
        ratio=values["ratio"],
        bias=values["bias"],
    )
(run.ROOT / "results/reval").mkdir(exist_ok=True)
(run.ROOT / f"results/reval/{scene}.json").write_text(json.dumps(output))
