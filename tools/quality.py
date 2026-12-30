"""Perceptual and signal measures of the single frames -> results/main/quality.json. usage: quality.py [scenes(,)]

Pairs of scene and method that are already contained in the file are skipped."""

import json, sys, warnings
import metrics, numpy as np, run
from concurrent.futures import ProcessPoolExecutor
from img import LUMINANCE, flip, psnr, srgb
from scipy.ndimage import gaussian_filter

warnings.filterwarnings("ignore")
FOLDER = run.ROOT / "results/main"


def ssim(image, reference):
    """Structural similarity of the gamma-corrected luminance (Wang et al. 2004, data range 1)."""
    a, b = ((srgb(x) @ LUMINANCE).astype(np.float64) for x in (image, reference))
    blur = lambda x: gaussian_filter(x, 1.5, truncate=3.5)
    mean_a, mean_b = blur(a), blur(b)
    variance_a = blur(a * a) - mean_a * mean_a
    variance_b = blur(b * b) - mean_b * mean_b
    covariance = blur(a * b) - mean_a * mean_b
    similarity = (2 * mean_a * mean_b + 1e-4) * (2 * covariance + 9e-4)
    normalization = (mean_a * mean_a + mean_b * mean_b + 1e-4) * (variance_a + variance_b + 9e-4)
    return float((similarity / normalization).mean())


def measure_frame(image, reference):
    error = np.abs(image - reference)
    return dict(
        psnr=psnr(image, reference),
        medape=float(np.median(error / (reference + 0.01))),
        mae=float(error.sum() / reference.sum()),
        ssim=ssim(image, reference),
        flip=flip(image, reference),
    )


def measure(task):
    """Mean over two static frames (s) and over two frames after a camera motion (m)."""
    scene, method = task
    reference = metrics.ref(scene, method)
    result = {}
    for key in "sm":
        paths = sorted((FOLDER / scene).glob(f"{method}_{key}0[0-3].A.output.0.exr"))[:2]
        frames = [measure_frame(np.maximum(metrics.frame(p, method), 0), reference) for p in paths]
        if frames:
            result[key] = {name: float(np.mean([f[name] for f in frames])) for name in frames[0]}
    return task, result


def main():
    file = FOLDER / "quality.json"
    results = json.loads(file.read_text()) if file.exists() else {}
    scenes = sys.argv[1].split(",") if len(sys.argv) > 1 else [f.name for f in FOLDER.iterdir() if f.is_dir()]
    tasks = []
    for scene in scenes:
        for path in sorted((FOLDER / scene).glob("*_m03.A.output.0.exr")):
            method = path.name.split("_m03")[0]
            if "m" not in results.get(scene, {}).get(method, {}):
                tasks.append((scene, method))
    with ProcessPoolExecutor(4) as pool:
        for (scene, method), result in pool.map(measure, tasks):
            results.setdefault(scene, {})[method] = result
    file.write_text(json.dumps(results, indent=1))
    print(len(tasks), "new")


if __name__ == "__main__":
    main()
