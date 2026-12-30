"""Detects camera paths that leave the room. usage: pathcheck.py scenes(,)

Prints for every direction and distance: pixels without a surface / median depth / 5th percentile of the depth.
"""

import sys
import bench, numpy as np, run
from img import load

DISTANCES = (24, 16, 8, 1)  # frames before the end of the path


def visible_depth(scene, camera, target, up, tag):
    """Depth of the visible surfaces and the share of pixels without a surface."""
    folder = run.ROOT / "results/path" / scene
    view = dict(position=camera.tolist(), target=target.tolist(), up=up.tolist())
    run.run(run.scene(scene), "PT", "pos", tag, folder, cam=view)
    points = load(folder / f"{tag}.G.posW.0.exr")
    is_surface = np.abs(points).sum(-1) > 0
    forward = (target - camera) / np.linalg.norm(target - camera)
    return ((points - camera) @ forward)[is_surface], (~is_surface).mean()


for scene in sys.argv[1].split(","):
    translation, depth = bench.step(scene)
    camera, target, up, _ = bench.read_camera(run.ROOT / "results/ref" / scene / "pos.txt")
    for direction in (1, -1):
        texts = []
        for distance in DISTANCES:
            offset = direction * distance * np.array(translation)
            tag = f"p{direction}_{distance}"
            depths, empty = visible_depth(scene, camera - offset, target - offset, up, tag)
            near = np.percentile(depths, 5)
            texts.append(f"{100 * empty:.0f}%/{np.median(depths) / depth:.2f}/{near / depth:.2f}")
        print(f"{scene:15s} {direction:+d}: ", "  ".join(texts), flush=True)
