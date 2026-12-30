"""Path-traced references of global (GI) and direct illumination (DI). usage: refs.py [aa] samples [scenes]

aa: integrate over the pixel area, for methods that resample the position on the film."""

import sys
import numpy as np, run
from img import load, relmse
from names import SCENES

PIXEL_AREA = {"vbuffer": {"samplePattern": "Stratified", "sampleCount": 1024}}


def load_with_noise(folder, tag):
    """The reference and the relMSE due to its own noise, estimated from its two halves."""
    image = load(folder / f"{tag}.A.output.0.exr")
    first_half = load(folder / f"{tag}_half.A.output.0.exr")
    second_half = 2 * image - first_half
    return image, relmse(first_half, second_half) / 4


def reference(scene, method, samples, folder, **settings):
    """Render one reference unless it exists, and print its noise."""
    tag = "ref_DI" if method.startswith("PT_DI") else "ref_GI"
    if (folder / f"{tag}.A.output.0.exr").exists():
        return
    settings.update(frames=samples, half=samples // 2, timeout=1500)
    code, seconds, log = run.run(run.scene(scene), method, "ref", tag, folder, **settings)
    try:
        image, noise = load_with_noise(folder, tag)
    except Exception as error:
        print(scene, tag, code, repr(error), log[:300], flush=True)
        return
    nonfinite = (~np.isfinite(image)).sum()
    print(f"{scene:16s} {tag} {samples} spp {seconds}s mean {image.mean():.4f}", end=" ")
    print(f"noise {noise:.5f} nonfinite {nonfinite}", flush=True)


def main():
    arguments = sys.argv[1:]
    pixel_area = arguments[0] == "aa"
    if pixel_area:
        arguments = arguments[1:]
    samples = int(arguments[0])
    folder = run.ROOT / ("results/refaa" if pixel_area else "results/ref")
    settings = PIXEL_AREA if pixel_area else {}
    for scene in arguments[1:] or [name for name in SCENES if name != "bistro"]:
        reference(scene, "PT", samples, folder / scene, **settings)
        reference(scene, "PT_DI", samples // 2, folder / scene, **settings)


if __name__ == "__main__":
    main()
