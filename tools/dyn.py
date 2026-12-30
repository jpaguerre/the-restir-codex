"""Moving camera (C), light (L) and objects (O) in all combinations -> results/dyn.

usage: dyn.py scenes(,) methods(,)   Resumable; to stop between two pairs, create results/dyn/STOP."""

import sys, time
import bench, run

FOLDER = run.ROOT / "results/dyn"
CONDITIONS = ["", "C", "L", "O", "CL", "CO", "LO", "CLO"]  # empty: static scene
REPETITIONS = 4


def stop_if_requested():
    if (FOLDER / "STOP").exists():
        print("STOPPED", flush=True)
        sys.exit(0)


def render(scene, method, folder, tag, **settings):
    """Render movements with the animated version of a scene."""
    settings["step"] = bench.step(scene)[0]
    return run.run(run.animated_scene(scene), method, "dyn", tag, folder, **settings)


def render_all(scene, method):
    folder = FOLDER / scene
    last = REPETITIONS - 1
    image = lambda condition: folder / f"{method}_{condition or 'S'}_{last:02d}.A.output.0.exr"
    settings = dict(warm=64, dirs2=bench.two_directions(scene), reps=REPETITIONS, timeout=600)
    total = 0
    code = 0
    for _ in range(4):  # programs that crash during a movement continue with the remaining combinations
        missing = [condition for condition in CONDITIONS if not image(condition).exists()]
        if not missing:
            break
        stop_if_requested()
        code, seconds, log = render(scene, method, folder, method, conds=missing, **settings)
        total += seconds
        if "EXC" in log:
            print(run.exception(log, 600))
            break
    for unused in folder.glob(method + "_*.M.color.0.exr"):
        unused.unlink()
    if total:
        complete = all(image(condition).exists() for condition in CONDITIONS)
        status = "complete" if complete else f"INCOMPLETE code={code}"
        print(time.strftime("%H:%M:%S"), scene, method, f"{total:.0f}s", status, flush=True)


if __name__ == "__main__":
    FOLDER.mkdir(exist_ok=True)
    for scene in sys.argv[1].split(","):
        for method in sys.argv[2].split(","):
            render_all(scene, method)
