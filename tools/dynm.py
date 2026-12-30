"""Measures the images of dyn.py -> results/dyn/m/<scene>_<method>.json. usage: dynm.py scenes(,) methods(,)|all"""

import json, sys
import metrics, numpy as np, run
from concurrent.futures import ProcessPoolExecutor
from dyn import CONDITIONS, FOLDER, REPETITIONS
from img import block_error, load, psnr, relmse
from names import STUDY_METHODS

MAXIMUM = 50  # brighter values are clamped in the ratios


def visible_lights(scene):
    """Mask of the directly visible light sources, which are excluded from the ratios."""
    return load(run.ROOT / f"results/dn/{scene}/guide1/x_a00.VB.emissive.0.exr").max(-1) > 0


def brightness_ratio(image, reference, mask):
    """Quotient of the mean values within the mask."""
    return float(np.minimum(image, MAXIMUM)[mask].mean() / np.minimum(reference, MAXIMUM)[mask].mean())


def measure(task):
    scene, method = task
    reference = metrics.ref(scene, method)
    lights = visible_lights(scene)
    results = {}
    for condition in CONDITIONS:
        name = condition or "S"
        paths = sorted((FOLDER / scene).glob(f"{method}_{name}_0?.A.output.0.exr"))[:REPETITIONS]
        if len(paths) < REPETITIONS:
            return task, None
        images = [metrics.frame(path, method) for path in paths]
        average = np.mean([np.minimum(image, MAXIMUM) for image in images], 0)
        deviation = block_error(average, np.minimum(reference, MAXIMUM))
        results[name] = dict(
            relmse=float(np.mean([relmse(image, reference) for image in images])),
            psnr=float(np.mean([psnr(image, reference) for image in images])),
            dev=float(np.median(np.abs(deviation))),
            ratio=brightness_ratio(average, reference, ~lights),
            emit=brightness_ratio(average, reference, lights) if lights.mean() > 0.005 else None,
        )
    return task, results


def main():
    folder = FOLDER / "m"
    folder.mkdir(parents=True, exist_ok=True)
    methods = STUDY_METHODS if sys.argv[2] == "all" else sys.argv[2].split(",")
    tasks = []
    for scene in sys.argv[1].split(","):
        for method in methods:
            is_rendered = (FOLDER / scene / f"{method}_CLO_03.A.output.0.exr").exists()
            if is_rendered and not (folder / f"{scene}_{method}.json").exists():
                tasks.append((scene, method))
    with ProcessPoolExecutor(3) as pool:
        for (scene, method), results in pool.map(measure, tasks):
            if results:
                (folder / f"{scene}_{method}.json").write_text(json.dumps(results))
                values = [f"{name}:{r['relmse']:.3f}/{r['ratio']:.2f}" for name, r in results.items()]
                print(scene, f"{method:7s}", *values, flush=True)


if __name__ == "__main__":
    main()
