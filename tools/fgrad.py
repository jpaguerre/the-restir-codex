"""Sensitivity of ReSTIR FG to the photon radius -> results/fgrad. usage: fgrad.py scenes(,)"""

import sys, time
import run

FOLDER = run.ROOT / "results/fgrad"
RADII = (0.001, 0.0025, 0.005, 0.01, 0.02, 0.04)  # global photons, world units


def render(scene, radius):
    """Four single frames and a long average. The radius of caustic photons is a quarter."""
    tag = f"r{radius}"
    folder = FOLDER / scene
    average = folder / f"{tag}_long.A.output.0.exr"
    if average.exists():
        return
    options = {"PhotonRadiusGlobal": radius, "PhotonRadiusCaustic": radius / 4}
    settings = dict(extra=options, timeout=200)
    path = run.scene(scene)
    code, seconds, log = run.run(path, "FG", "still", tag, folder, warm=64, n=4, gap=64, **settings)
    print(time.strftime("%H:%M:%S"), scene, tag, code, seconds, run.exception(log), flush=True)
    code, seconds, log = run.run(path, "FG", "ref", tag + "_long", folder, frames=1500, **settings)
    if not average.exists():
        print("no average", log[-300:], flush=True)


if __name__ == "__main__":
    for scene in sys.argv[1].split(","):
        for radius in RADII:
            render(scene, radius)
