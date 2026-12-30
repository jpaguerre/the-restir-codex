"""Convergence test: error of the running average for an increasing number of frames.

usage: converge.py run|report scenes(,) [methods(,)]"""

import json, sys, warnings
import metrics, numpy as np, run
from img import block_error, finite, flip, load, psnr, relmse

warnings.filterwarnings("ignore")
OUT = run.ROOT / "results/conv"


def errors(image, reference):
    image = finite(image)
    deviation = block_error(image, reference)
    return dict(
        relmse=relmse(image, reference),
        mape=float((np.abs(image - reference) / (reference + 0.01)).mean()),
        psnr=psnr(image, reference),
        block=float(np.median(np.abs(deviation))),
        signed=float(np.median(deviation)),
        mean=float(image.mean() / reference.mean()),
        flip=flip(image, reference),
    )


def verdict(results):
    """Slope of the error, measures of the longest average, and classification."""
    frames = np.array(sorted(results))
    error = np.array([results[count]["relmse"] for count in frames])
    late = frames >= 32
    slope = np.nan
    if late.sum() > 2:
        slope = float(np.polyfit(np.log2(frames[late]), np.log2(error[late]), 1)[0])
    last = results[frames[-1]]
    bias = max(last["block"], abs(last["mean"] - 1))
    if error[-1] > 2 * error.min():
        return slope, last, "DIVERGES"
    if bias < 0.02 and last["relmse"] < 0.05:
        return slope, last, "CONVERGES"
    return slope, last, "SMALL BIAS" if bias < 0.1 else "BIASED"


def render(scene, method, folder):
    """Render the running averages and return whether images were written."""
    settings = dict(timeout=400, frames=4096, max_s=60)
    code, _, log = run.run(run.scene(scene), method, "conv", method, folder, **settings)
    for unused in folder.glob(method + "_c*.A.output.0.exr"):
        unused.unlink(missing_ok=True)
    if list(folder.glob(method + "_c*.B.output.0.exr")):
        return True
    print(scene, method, "FAILED", code, log[-200:], flush=True)
    return False


def evaluate(scene, method, folder):
    reference = metrics.ref(scene, method)
    results = {}
    for path in folder.glob(method + "_c?????.B.output.0.exr"):
        frames = int(path.name.split("_c")[-1][:5])
        results[frames] = errors(load(path), reference)
    slope, last, label = verdict(results)
    values = " ".join(f"{key}={value:.4g}" for key, value in last.items())
    print(f"{scene:15s}{method:8s}{label:11s} n={max(results):5d} slope={slope:5.2f} {values}", flush=True)
    return results


def main():
    mode, scenes = sys.argv[1:3]
    file = OUT / "conv.json"
    results = json.loads(file.read_text()) if file.exists() else {}
    for scene in scenes.split(","):
        folder = OUT / scene
        rendered = sorted({path.name.split("_c0")[0] for path in folder.glob("*_c00001.B.*")})
        for method in sys.argv[3].split(",") if len(sys.argv) > 3 else rendered:
            if mode == "report" or render(scene, method, folder):
                results.setdefault(scene, {})[method] = evaluate(scene, method, folder)
    OUT.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(results))


if __name__ == "__main__":
    main()
