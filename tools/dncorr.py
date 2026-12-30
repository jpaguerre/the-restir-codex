"""Correlation of the error of the noisy frames after the camera motion -> results/dn/corr_motion.json.

Also prints its rank correlation with the gain of the denoisers."""

import json
import metrics, numpy as np
from concurrent.futures import ProcessPoolExecutor
from correlation import partial_correlation
from dnlib import FOLDER
from names import DENOISING_SCENES, STUDY_METHODS
from scipy.ndimage import uniform_filter
from scipy.stats import rankdata


def measure(task):
    """Mean over both motions of the correlation within 9 x 9 and 3 x 3 pixels."""
    scene, method = task
    reference = metrics.ref(scene, method)
    correlations = []
    for sequence in "bc":
        last = sorted((FOLDER / scene / method).glob(f"x_{sequence}??.A.output.0.exr"))[-1]
        error = metrics.relative_error(metrics.frame(last, method), reference)
        error = error - uniform_filter(error, 65)
        correlations.append((metrics.corr(error), metrics.corr(error, 1)))
    return task, np.mean(correlations, 0).tolist()


def motion_errors(scene, methods, name):
    """relMSE after the motion of the noisy (name: noisy) or filtered images (optix, svgf)."""
    files = [FOLDER / "m" / f"{scene}_{method}.json" for method in methods]
    return np.array([json.loads(file.read_text())[name]["m"]["relmse"] for file in files])


def main():
    results = {scene: {} for scene in DENOISING_SCENES}
    with ProcessPoolExecutor(5) as pool:
        tasks = [(scene, method) for scene in DENOISING_SCENES for method in STUDY_METHODS]
        for (scene, method), value in pool.map(measure, tasks):
            results[scene][method] = value
    (FOLDER / "corr_motion.json").write_text(json.dumps(results))
    for method in STUDY_METHODS:
        print(f"{method:7s}", *["{:.3f}/{:.3f}".format(*results[s][method]) for s in DENOISING_SCENES])

    methods = [method for method in STUDY_METHODS if method not in ("GRPTU", "CONDU")]
    for name in ("optix", "svgf"):
        for k, window in enumerate(("9x9", "3x3")):
            values = []
            for scene in DENOISING_SCENES:
                noise = np.log(motion_errors(scene, methods, "noisy"))
                gain = rankdata(np.log(motion_errors(scene, methods, name)) - noise)
                correlation = rankdata([results[scene][method][k] for method in methods])
                partial = partial_correlation(correlation, gain, rankdata(noise))
                values.append((partial_correlation(correlation, gain), partial))
            print(name, window, "(rank correlation with the gain, partial)", values)


if __name__ == "__main__":
    main()
