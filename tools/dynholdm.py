"""Measures the images of dynhold.py -> results/dynhold/m.json. usage: dynholdm.py scenes(,) [methods]"""

import json, sys
import metrics, run
from concurrent.futures import ProcessPoolExecutor
from dynhold import FOLDER, METHODS
from dynm import brightness_ratio, visible_lights
from img import relmse


def measure(task):
    scene, method = task
    paths = [FOLDER / scene / f"{method}_L_0{i}.A.output.0.exr" for i in (0, 1)]
    if not all(path.exists() for path in paths):
        return task, None
    reference = metrics.ref(scene, method)
    images = [metrics.frame(path, method) for path in paths]
    lights = visible_lights(scene)
    errors = [relmse(image, reference) for image in images]
    return task, (errors, [brightness_ratio(image, reference, ~lights) for image in images])


def main():
    file = FOLDER / "m.json"
    results = json.loads(file.read_text()) if file.exists() else {}
    tasks = [(scene, method) for scene in sys.argv[1].split(",") for method in sys.argv[2:] or METHODS]
    print("two repetitions with a settled start | dyn.py, which starts from the final configuration")
    with ProcessPoolExecutor(3) as pool:
        for (scene, method), result in pool.map(measure, tasks):
            if result is None:
                print(scene, method, "missing")
                continue
            results[f"{scene}/{method}"] = result
            stored = json.loads((run.ROOT / f"results/dyn/m/{scene}_{method}.json").read_text())["L"]
            errors, ratios = result
            print(f"{scene:10s} {method:7s} relMSE {errors[0]:.3f} {errors[1]:.3f}", end=" ")
            print(f"| {stored['relmse']:.3f}   ratio {ratios[0]:.2f} {ratios[1]:.2f}", end=" ")
            print(f"| {stored['ratio']:.2f}", flush=True)
    file.write_text(json.dumps(results))


if __name__ == "__main__":
    main()
