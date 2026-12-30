"""Control for dyn.py: 64 static frames before the light starts to move -> results/dynhold.

Resumable; to stop between two pairs, create results/dyn/STOP."""

import time
import run
from dyn import render, stop_if_requested

FOLDER = run.ROOT / "results/dynhold"
METHODS = "GI FG FGPLUS GRPT GRPTU COND SPLATB GATHER BDPT HIST GDPT".split()

if __name__ == "__main__":
    for scene in ("kitchen", "veach-ajar"):
        for method in METHODS:
            if (FOLDER / scene / f"{method}_L_01.A.output.0.exr").exists():
                continue
            stop_if_requested()
            settings = dict(warm=64, hold=64, dirs2=[1, -1], conds=["L"], reps=2, timeout=300)
            code, seconds, log = render(scene, method, FOLDER / scene, method, **settings)
            now = time.strftime("%H:%M:%S")
            print(now, scene, method, code, f"{seconds:.0f}s", run.exception(log), flush=True)
