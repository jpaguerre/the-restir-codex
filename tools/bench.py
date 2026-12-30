"""Main experiment. usage: bench.py folder frames max_seconds scenes(,) methods(,)

Finished pairs of scene and method are skipped, so an interrupted run can be resumed."""

import re, sys, time
import numpy as np, run
from img import load

# directions along which the camera stays inside the room (tools/pathcheck.py), and shorter paths
DIRECTIONS = {"staircase2": [1], "classroom": [1], "bathroom": [-1], "living-room": [-1], "bedroom": [-1]}
PATH_FRAMES = {"bistro": 16}
SPEED = 8  # pixels per frame at the median visible distance
FILM_HEIGHT = 24.0  # millimeters, constant in Falcor


def directions(scene):
    return DIRECTIONS.get(scene, [1, -1])


def two_directions(scene):
    return (directions(scene) * 2)[:2]


def path_frames(scene):
    return PATH_FRAMES.get(scene, 24)


def read_camera(log):
    """Position, target, up vector and focal length, as written by tools/harness.py."""
    vectors = r"camera \[(.*?)\] \[(.*?)\] \[(.*?)\] (\S+)"
    found = re.search(vectors, log.read_text())
    position, target, up = [np.array([float(x) for x in found[i].split(",")]) for i in (1, 2, 3)]
    return position, target, up, float(found[4])


def step(scene):
    """Sideways camera translation per frame, and the median visible depth."""
    folder = run.ROOT / "results/ref" / scene
    positions = folder / "pos.G.posW.0.exr"
    if not positions.exists():
        print(run.run(run.scene(scene), "PT", "pos", "pos", folder))
    camera, target, up, focal_length = read_camera(folder / "pos.txt")
    points = load(positions).reshape(-1, 3)
    points = points[np.abs(points).sum(1) > 0]
    forward = (target - camera) / np.linalg.norm(target - camera)
    depth = float(np.median((points - camera) @ forward))
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    pixel_size = depth * FILM_HEIGHT / focal_length / 720
    return (right * pixel_size * SPEED).tolist(), depth


def bench(scene, method, folder, frames, max_seconds, translation):
    tag = method.replace("@", "-")
    last_image = folder / f"{tag}_m03.A.output.0.exr"
    if last_image.exists():
        return
    settings = dict(warm=64, n=8, timing=64, frames=frames, max_s=max_seconds, reps=4)
    settings.update(step=translation, move=path_frames(scene), dirs=directions(scene))
    for attempt in range(3):  # some programs crash sporadically; every attempt is logged
        code, seconds, log = run.run(run.scene(scene), method, "bench", tag, folder, timeout=900, **settings)
        if code == 0 and last_image.exists():
            break
        print("RETRY", scene, method, attempt, code, flush=True)
        if "EXC" in log or code == "timeout" or method == "GDPT":
            break  # the camera motions of GDPT are rendered by motion.py
    for pattern in ("_[sm]??.B.output.0.exr", "_long.A.output.0.exr", "_*.M.color.0.exr", "_long.M.*.exr"):
        for unused in folder.glob(tag + pattern):
            unused.unlink(missing_ok=True)
    message = run.exception(log) or log[log.find("long") :][:60]
    now = time.strftime("%H:%M:%S")
    print(now, scene, method, code, f"{seconds}s", " ".join(message.split()), flush=True)


def main():
    name, frames, max_seconds, scenes, methods = sys.argv[1:6]
    for scene in scenes.split(","):
        translation, _ = step(scene)
        folder = run.ROOT / "results" / name / scene
        for method in methods.split(","):
            bench(scene, method, folder, int(frames), float(max_seconds), translation)


if __name__ == "__main__":
    main()
