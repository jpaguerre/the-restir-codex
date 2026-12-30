"""Further renderings of dynamic scenes. usage: dynrec.py rec | area [method]

rec: recovery after the light has stopped -> results/dynrec; area: one process per movement in the kitchen."""

import sys, time
import run
from dyn import FOLDER, REPETITIONS, render, stop_if_requested

RECOVERY = run.ROOT / "results/dynrec"
METHODS = "GI FG FGPLUS GRPT SPLATB AREAPT GATHER HIST BDPT GDPT COND".split()


def single_movements(method):
    """The error of AREAPT grows without bound if movements of objects are repeated in one process."""
    folder = FOLDER / "kitchen"
    temporary = folder / "tmp" / method
    conditions = ["O", "CL", "CO", "LO", "CLO"]
    if method != "AREAPT":
        conditions = ["C", "L"] + conditions
    for condition in conditions:
        for i in range(REPETITIONS):
            image = folder / f"{method}_{condition}_{i:02d}.A.output.0.exr"
            if image.exists():
                continue
            stop_if_requested()
            direction = [1, -1][i % 2]
            settings = dict(warm=64 + 4 * i, dirs2=[direction] * 2, conds=[condition], reps=1, timeout=300)
            render("kitchen", method, temporary, method, **settings)
            (temporary / f"{method}_{condition}_00.A.output.0.exr").rename(image)
            print(image.name, flush=True)


def recovery():
    """Single frames up to 128 frames after the movement of the light has ended."""
    settings = dict(warm=64, dirs2=[1, -1], conds=["L"], reps=1, timeout=300)
    settings["after"] = [1, 2, 4, 8, 16, 32, 64, 128]
    for scene in ("kitchen", "veach-ajar"):
        for method in METHODS:
            if (RECOVERY / scene / f"{method}_L_r0128.A.output.0.exr").exists():
                continue
            stop_if_requested()
            code, seconds, _ = render(scene, method, RECOVERY / scene, method, **settings)
            print(time.strftime("%H:%M:%S"), scene, method, code, f"{seconds:.0f}s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "area":
        single_movements(sys.argv[2] if len(sys.argv) > 2 else "AREAPT")
    else:
        recovery()
