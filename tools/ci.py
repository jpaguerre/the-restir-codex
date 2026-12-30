"""95% confidence intervals of the relMSE from the frames of the main experiment -> results/ci.json.

They use the delta method and Student's t distribution with Welch-Satterthwaite degrees of freedom."""

import json
import metrics, numpy as np, run
from concurrent.futures import ProcessPoolExecutor
from img import geometric_mean, relmse
from names import AREA_LIGHT_SCENES, LABELS
from scipy.stats import t

FOLDER = run.ROOT / "results/main"


def measure(task):
    """relMSE of every static frame (s) and of every frame after a camera motion (m)."""
    scene, method = task
    reference = metrics.ref(scene, method)
    errors = {}
    for key in "sm":
        paths = sorted((FOLDER / scene).glob(f"{method}_{key}[0-9][0-9].A.output.0.exr"))
        errors[key] = [relmse(metrics.frame(path, method), reference) for path in paths]
    return task, errors


def interval(errors):
    """Geometric mean over the scenes of the mean error, half-width of its interval, degrees of freedom."""
    errors = [np.array(values) for values in errors]
    variances = np.array([v.var(ddof=1) / len(v) / v.mean() ** 2 for v in errors])
    total = variances.sum()
    mean = geometric_mean([v.mean() for v in errors])
    freedom = 1
    if total:
        freedom = total**2 / sum(x**2 / (len(v) - 1) for x, v in zip(variances, errors))
    return mean, float(mean * t.ppf(0.975, freedom) * total**0.5 / len(errors)), float(freedom)


def describe(errors):
    errors = [values for values in errors if len(values) > 1]
    mean, width, freedom = interval(errors)
    count = min(map(len, errors))
    share = 100 * width / mean
    return f"{mean:.4g} +- {width:.2g} ({share:.1f}%, n={count}, scenes={len(errors)}, df={freedom:.0f})"


def print_differences(results, stored):
    """List the pairs whose mean differs from the value in metrics.json."""
    for method, scenes in results.items():
        for scene, errors in scenes.items():
            for key, name in (("s", "still"), ("m", "move")):
                old = stored[scene].get(method, {}).get(name, np.nan)
                if errors[key] and abs(np.mean(errors[key]) / old - 1) > 0.002:
                    print("differs from metrics.json:", scene, method, name, np.mean(errors[key]), old)


def print_outliers(results, count=6):
    """List the motions with the largest errors relative to the median of their pair."""
    ratios = []
    for method, scenes in results.items():
        for scene, errors in scenes.items():
            if errors["m"]:
                ratio = max(errors["m"]) / np.median(errors["m"])
                ratios.append((ratio, scene, LABELS[method], np.round(errors["m"], 3).tolist()))
    print("largest motion outliers", sorted(ratios, reverse=True)[:count])


def main():
    stored = json.loads((FOLDER / "metrics.json").read_text())
    scenes = [scene for scene in stored if scene in AREA_LIGHT_SCENES]
    results = {method: {} for method in LABELS}
    with ProcessPoolExecutor(6) as pool:
        for (scene, method), errors in pool.map(measure, [(s, m) for s in scenes for m in LABELS]):
            results[method][scene] = errors
    (run.ROOT / "results/ci.json").write_text(json.dumps(results))
    print_differences(results, stored)
    for method, label in LABELS.items():
        moving, still = ([errors[key] for errors in results[method].values()] for key in "ms")
        print(f"{label:8s} motion {describe(moving):52s} static(consecutive) {describe(still)}")
    print_outliers(results)


if __name__ == "__main__":
    main()
