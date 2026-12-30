"""Long averages of variants of one method. usage: bias.py scene method frames name:{options as JSON} ..."""

import json, sys
import numpy as np, run
from img import load, relmse

scene, method, frames = sys.argv[1:4]
folder = run.ROOT / "results/bias" / scene
transport = "DI" if method.split("@")[0] in ("AREA", "RTXDI", "PT_DI") else "GI"
reference = load(run.ROOT / f"results/ref/{scene}/ref_{transport}.A.output.0.exr")
brightness = reference.mean(-1)
not_bright = brightness < np.percentile(brightness, 99)

print("mean of the reference", reference.mean())
for variant in sys.argv[4:]:
    name, _, options = variant.partition(":")
    tag = f"{method}_{name}".replace("@", "-")
    settings = dict(frames=int(frames), max_s=40, extra=json.loads(options or "{}"))
    code, seconds, log = run.run(run.scene(scene), method, "ref", tag, folder, **settings)
    path = folder / f"{tag}.A.output.0.exr"
    if code or not path.exists():
        print(name, code, log[:400])
        continue
    image = load(path)
    finite = np.isfinite(image).all(-1)
    mean = image[finite].mean() / reference[finite].mean()
    median = np.median((image.mean(-1) / (brightness + 1e-4))[finite & not_bright])
    print(f"{method:22s} {name:10s} mean ratio {mean:.4f}  median pixel ratio {median:.4f}", end="  ")
    print(f"relMSE {relmse(image, reference):.4f}  nonfinite {(~finite).sum()}  {seconds}s", flush=True)
