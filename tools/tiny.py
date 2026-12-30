"""Bias test with the renderings of smoke.py. usage: tiny.py scene width height reference methods(,)"""

import sys
import numpy as np, run
from img import LUMINANCE, load

scene, width, height, reference_method = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
folder = run.ROOT / "results/smoke" / scene


def longest_average(method):
    path = sorted(folder.glob(method + "_c?????.B.output.0.exr"))[-1]
    image = np.nan_to_num(load(path)[:height, :width].astype(float))
    return image, path.name.split("_c")[-1][:5]


def small_blocks(image):
    """Mean value of blocks of 4 x 4 pixels, separately for every color channel."""
    return image.reshape(height // 4, 4, width // 4, 4, 3).mean((1, 3))


reference, frames = longest_average(reference_method)
print(scene, "reference", reference_method, frames, "mean", reference.mean())
for method in sys.argv[5].split(","):
    image, frames = longest_average(method)
    deviation = small_blocks(image) / np.maximum(small_blocks(reference), 1e-3) - 1
    luminance, expected = image @ LUMINANCE, reference @ LUMINANCE
    mape = np.mean(np.abs(luminance - expected) / (expected + 0.01))
    absolute = np.abs(deviation)
    print(f"{method:7s} n={frames} mean/ref={image.mean() / reference.mean():.4f}", end=" ")
    print(f"median|block|={np.median(absolute):.4f} signed={np.median(deviation):+.4f}", end=" ")
    print(f"p95={np.percentile(absolute, 95):.3f} mape={mape:.4f}")
