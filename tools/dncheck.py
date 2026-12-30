"""Compares the port of SVGF with Falcor's own pass on one continuous sequence."""

import numpy as np
from dn import load_signed
from dnlib import FOLDER, load_png, svgf
from img import load

PRINTED = (0, 1, 5, 6, 7, 12, 30, 31, 40, 55)
folder = FOLDER / "kitchen/svgfcheck"
frames = [f"x_{name}{i:02d}" for name, count in (("a", 6), ("b", 25), ("c", 25)) for i in range(count)]

for k, frame in enumerate(frames):
    layer = lambda name: folder / f"{frame}.{name}"
    noisy = load(layer("M.color.0.exr"))
    port, milliseconds = svgf(
        noisy,
        load_png(layer("M.albedo.0.png")),
        load_signed(layer("VB.emissive.0.exr")),
        load_signed(layer("VB.guideNormalW.0.exr")),
        np.load(layer("linearZ.npy")),
        np.load(layer("mvec.npy")),
        load_signed(layer("VR.pnFwidth.0.exr")),
        k == 0,
    )
    if k not in PRINTED:
        continue
    falcor = load(layer("S.Filtered image.0.exr"))
    error = np.abs(port - falcor)
    different = (error > 0.01 * np.abs(falcor) + 1e-3).any(-1).mean()
    noise = np.abs(noisy - falcor).mean() / falcor.mean()
    print(
        f"{frame} relative MAE {error.mean() / falcor.mean():.5f}, pixels off >1%: {different:.4f}", end=", "
    )
    print(f"noisy image {noise:.3f}, {milliseconds:.2f} ms,", end=" ")
    print("NaN", np.isnan(port).sum(), np.isnan(falcor).sum(), flush=True)
