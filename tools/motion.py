"""Renders missing camera motions of the main experiment. usage: motion.py folder scenes(,) methods(,)

Every process renders 64 static frames, and then translations that end at the reference view."""

import sys
import bench, run


def motions(scene, method, folder, translation):
    settings = dict(warm=64, step=translation, move=bench.path_frames(scene), dirs=bench.directions(scene))
    image = lambda i: folder / f"{method}_m{i:02d}.A.output.0.exr"
    total = 0
    log = ""

    def render(**repetitions):
        nonlocal total, log
        tag = method + "_mv"
        _, seconds, log = run.run(run.scene(scene), method, "moves", tag, folder, **repetitions, **settings)
        total += seconds
        for path in folder.glob(tag + "_m??.*.exr"):
            path.replace(folder / path.name.replace(tag + "_m", method + "_m"))

    if not all(image(i).exists() for i in range(4)):
        render(reps=4)
    for i in range(4):  # programs that crash during the sequence: one process per translation
        for attempt in range(3):
            if not image(i).exists():
                render(reps=1, first=i)
    for unused in folder.glob(method + "_m??.B.output.0.exr"):
        unused.unlink()
    count = sum(image(i).exists() for i in range(4))
    print(scene, method, round(total, 1), "images", count, "" if count == 4 else log[-200:], flush=True)


def main():
    name, scenes, methods = sys.argv[1:4]
    for scene in scenes.split(","):
        translation, _ = bench.step(scene)
        for method in methods.split(","):
            motions(scene, method, run.ROOT / "results" / name / scene, translation)


if __name__ == "__main__":
    main()
