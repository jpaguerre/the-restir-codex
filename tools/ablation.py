"""Long averages of variants of one method, compared with the reference. Used by bdptabl.py, pteabl.py and refopt.py."""

import numpy as np, run
from img import blocks, finite, load, relmse


def average(scene, method, name, options, frames, folder):
    """Render the average of a variant. Returns None if the program fails."""
    settings = dict(frames=frames, half=frames // 2, timeout=200, extra=options)
    code, _, log = run.run(run.scene(scene), method, "ref", name, folder, **settings)
    path = folder / f"{name}.A.output.0.exr"
    if path.exists():
        return finite(load(path))
    print(scene, name, code, log[-150:], flush=True)
    return None


def global_reference(scene):
    return load(run.ROOT / f"results/ref/{scene}/ref_GI.A.output.0.exr")


def compare_variants(scene, method, variants, frames, folder):
    reference = global_reference(scene)
    for name, options in variants.items():
        image = average(scene, method, name, options, frames, folder)
        if image is None:
            continue
        ratio = image.mean() / reference.mean()
        block = np.median(blocks(image) / np.maximum(blocks(reference), 1e-3))
        error = relmse(image, reference)
        print(f"{scene} {name:20s} ratio {ratio:.4f} median block {block:.4f} relMSE {error:.4f}", flush=True)
