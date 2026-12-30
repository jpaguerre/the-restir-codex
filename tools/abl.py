"""Single frames of variants of one method. usage: abl.py scene method warm variant ...

A variant is a list of options, for example neighborCount=3,gatherRadius=20.0, or 'default'."""

import sys
import numpy as np, run
from ablation import global_reference
from concurrent.futures import ThreadPoolExecutor
from img import load, relmse

scene, method, warm = sys.argv[1:4]
reference = global_reference(scene)
folder = run.ROOT / "results/test" / scene


def test(variant):
    options = {}
    if variant != "default":
        options = dict(option.split("=") for option in variant.split(","))
        options = {name: run.parse(value) for name, value in options.items()}
    tag = method + "_" + variant.replace("=", "-").replace(",", "_")
    settings = dict(warm=int(warm) - 1, n=1, extra=options, timeout=400)
    result = run.run(run.scene(scene), method, "still", tag, folder, **settings)
    path = folder / f"{tag}_00.A.output.0.exr"
    if not path.exists():
        return f"{variant} {result}"
    image = load(path)
    finite = np.isfinite(image).all(-1)
    mean = image[finite].mean() / reference[finite].mean()
    median = np.nanmedian(image.sum(-1) / np.maximum(reference.sum(-1), 1e-4))
    text = f"{variant} nonfinite {(~finite).sum()} mean ratio {mean:.4f} median ratio {median:.4f}"
    return f"{text} relMSE {relmse(image, reference):.4f}"


with ThreadPoolExecutor(2) as pool:
    for line in pool.map(test, sys.argv[4:]):
        print(line, flush=True)
