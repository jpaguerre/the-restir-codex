"""Rank correlation of the error correlation with the denoising gain in every scene.

The controls are the noisy error and the integration domain (pixel area or center)."""

import json
import metrics, numpy as np, run
from correlation import partial_correlation
from dnlib import FOLDER
from names import DENOISING_SCENES, STUDY_METHODS
from scipy.stats import rankdata

METHODS = [method for method in STUDY_METHODS if method not in ("GRPTU", "CONDU")]
main_results = json.loads((run.ROOT / "results/main/metrics.json").read_text())
motion_results = json.loads((FOLDER / "corr_motion.json").read_text())
domain = np.array([method in metrics.PIXEL_AREA | metrics.NO_MIRRORS for method in METHODS], float)


def errors(scene, name, key):
    files = [FOLDER / "m" / f"{scene}_{method}.json" for method in METHODS]
    return np.log([json.loads(file.read_text())[name][key]["relmse"] for file in files])


def error_correlation(scene, method, key):
    return main_results[scene][method]["scorr"] if key == "s" else motion_results[scene][method][0]


print("pixel area:", [method for method, is_area in zip(METHODS, domain) if is_area])
for key, camera in (("s", "static"), ("m", "motion")):
    for name in ("optix", "svgf"):
        values = []
        for scene in DENOISING_SCENES:
            noise = errors(scene, "noisy", key)
            gain = rankdata(errors(scene, name, key) - noise)
            correlation = rankdata([error_correlation(scene, method, key) for method in METHODS])
            controls = [(), (rankdata(noise),), (domain,), (rankdata(noise), domain)]
            values.append(tuple(partial_correlation(correlation, gain, *control) for control in controls))
        print(camera, name, "correlation; control: noise, domain, both", values)
