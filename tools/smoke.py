"""Runs methods at a tiny resolution to expose shader errors. usage: smoke.py scene methods(,) [width height frames]

Environment variables: EXTRA, options of the pass as JSON; SUF, suffix of the file names; MAXS, time limit."""

import json, os, re, sys
import numpy as np, run
from img import load

scene, methods = sys.argv[1:3]
width, height, frames = map(int, sys.argv[3:6]) if len(sys.argv) > 5 else (64, 36, 8)
options = json.loads(os.environ.get("EXTRA", "{}"))
suffix = os.environ.get("SUF", "")
max_seconds = float(os.environ.get("MAXS", "45"))
folder = run.ROOT / "results/smoke" / scene


def error_lines(log, limit=14):
    """The lines with errors, each with the following line."""
    lines = log.splitlines()
    found = [i for i, line in enumerate(lines) if re.search(r"error|fatal|Exception", line, re.I)]
    return [line[:260] for i in found for line in lines[i : i + 2]][:limit]


for method in methods.split(","):
    tag = method + suffix
    settings = dict(timeout=170, frames=frames, max_s=max_seconds, extra=options, w=width, h=height)
    code, seconds, log = run.run(run.scene(scene), method, "conv", tag, folder, **settings)
    falcor_log = folder / f"{tag}.log"
    log += falcor_log.read_text(errors="ignore") if falcor_log.exists() else "\nno log"
    images = sorted(folder.glob(tag + "_c?????.B.output.0.exr"))
    image = load(images[-1]) if images else np.array([np.nan])
    nonfinite = int((~np.isfinite(image)).sum())
    mean = float(np.nan_to_num(image).mean())
    print(scene, method, "code", code, f"{seconds}s mean {mean} nonfinite {nonfinite}", flush=True)
    print("\n".join(error_lines(log)), flush=True)
