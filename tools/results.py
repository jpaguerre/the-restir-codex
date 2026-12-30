"""Access to the measured values of the main experiment and of the denoising and dynamic studies."""

import json
import numpy as np, run
from img import geometric_mean
from names import AREA_LIGHT_SCENES, SCENES

MAIN = run.ROOT / "results/main"
values = json.loads((MAIN / "metrics.json").read_text())
scenes = [scene for scene in SCENES if scene in values]
area_light_scenes = [scene for scene in AREA_LIGHT_SCENES if scene in values]


def get(scene, method, key):
    """One value, or NaN if it was not measured. For the keys, see metrics.measure."""
    return values.get(scene, {}).get(method, {}).get(key, np.nan)


def available(method, key, names=None):
    """The measured values of a method in the given scenes (default: scenes with area lights)."""
    selected = [get(scene, method, key) for scene in names or area_light_scenes]
    return [value for value in selected if np.isfinite(value)]


def mean(method, key, names=None):
    """Geometric mean over the scenes."""
    selected = available(method, key, names)
    return geometric_mean(selected) if selected else np.nan


def median(method, key, names=None):
    selected = available(method, key, names)
    return float(np.median(selected)) if selected else np.nan


def study(folder, scene, method):
    """Measures of the denoising study (folder: dn) or of the dynamic scenes (folder: dyn)."""
    path = run.ROOT / f"results/{folder}/m/{scene}_{method}.json"
    return json.loads(path.read_text()) if path.exists() else {}


def nested(dictionary, *keys):
    """A value in nested dictionaries, or NaN."""
    for key in keys:
        dictionary = dictionary.get(key, {})
    return np.nan if dictionary == {} else dictionary
