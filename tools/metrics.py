"""Error measures of one benchmark folder. usage: metrics.py scene folder

All errors are computed with respect to the path-traced reference of the same transport (direct or global)."""

import json, re, sys
import numpy as np, run
from img import LUMINANCE, block_error, finite, load, relmse, tonemap
from scipy.fft import dctn, idctn
from scipy.ndimage import uniform_filter

DIRECT = {"PT_DI", "RTXDI", "RTXDIU", "AREA"}

# methods that integrate over the pixel area; the second group also lacks perfectly specular reflection
PIXEL_AREA = {"GDPT", "PTAA"}
NO_MIRRORS = set("AREA AREAPT SPLATB SPLAT GATHER EXT0 SPMIS CGNS HIST MCMC CV PG".split())
# scenes that need the references of tools/refsrs.py for the second group
MIRROR_SCENES = {"bathroom", "bathroom2"}


def ref(scene, method):
    """The reference that matches the light transport and the pixel filter of the method."""
    method = method.split("-")[0]
    if method in NO_MIRRORS and scene in MIRROR_SCENES:
        folder = "refrs"
    elif method in PIXEL_AREA | NO_MIRRORS:
        folder = "refaa"
    else:
        folder = "ref"
    transport = "DI" if method in DIRECT else "GI"
    return load(run.ROOT / f"results/{folder}/{scene}/ref_{transport}.A.output.0.exr")


def median_time(events, render_pass):
    """Median GPU time of a render pass in milliseconds."""
    pattern = re.compile(rf"/{render_pass}/gpu_?time$", re.I)
    for name, event in events.items():
        if pattern.search(name):
            return float(np.median(event.get("records") or [event["stats"]["mean"]]))
    return np.nan


def gpu(folder, method):
    """Execution time of the method and of the visibility buffer."""
    path = folder / f"{method}_prof.json"
    if not path.exists():
        return np.nan, np.nan
    events = json.loads(path.read_text())
    events = events.get("events", events)
    return median_time(events, "M"), median_time(events, "VB")


def corr(error, radius=4):
    """Mean normalized covariance between a pixel and its neighbors; zero for independent pixels."""
    variance = (error * error).mean()
    box = uniform_filter(error, 2 * radius + 1, mode="reflect")
    count = (2 * radius + 1) ** 2
    return float(((box * error).mean() * count / variance - 1) / (count - 1))


def laplacian(height, width, alpha=0.2):
    """Eigenvalues of the screened Poisson equation for the cosine transform."""
    rows = 2 - 2 * np.cos(np.pi * np.arange(height) / height)
    columns = 2 - 2 * np.cos(np.pi * np.arange(width) / width)
    return alpha * alpha + rows[:, None] + columns[None]


def poisson(primal, dx, dy, alpha=0.2):
    """Screened Poisson reconstruction (L2, forward differences, Neumann boundaries).

    The program for gradient-domain ReSTIR outputs only the primal image and the gradients."""
    result = np.empty_like(primal)
    eigenvalues = laplacian(*primal.shape[:2], alpha)
    for c in range(3):
        gx = dx[..., c].astype(np.float64).copy()
        gy = dy[..., c].astype(np.float64).copy()
        gx[:, -1] = 0
        gy[-1] = 0
        right = alpha * alpha * primal[..., c] - gx - gy
        right[:, 1:] += gx[:, :-1]
        right[1:] += gy[:-1]
        solution = dctn(right, type=2, norm="ortho") / eigenvalues
        result[..., c] = idctn(solution, type=2, norm="ortho")
    return result


def frame(path, method):
    """Load a frame and, for gradient-domain ReSTIR, reconstruct it."""
    path = str(path)
    image = finite(load(path))
    if method != "GDPT":
        return image
    dx, dy = (finite(load(path.replace(".A.output.", f".M.{name}."))) for name in ("DX", "DY"))
    return poisson(image, dx, dy)


def clip_outliers(error):
    return np.clip(error, *np.percentile(error, [0.5, 99.5]))


def relative_error(image, reference):
    """Relative error of the luminance without outliers."""
    reference = reference @ LUMINANCE
    return clip_outliers((image @ LUMINANCE - reference) * (1 / (reference + 0.01)))


def frame_correlation(errors):
    """Mean correlation between consecutive frames."""
    pairs = zip(errors, errors[1:])
    return np.mean([(a * b).mean() / np.sqrt((a * a).mean() * (b * b).mean()) for a, b in pairs])


def measure(scene, method, folder):
    """All measures of one method in one scene."""
    reference = ref(scene, method)
    still = [frame(path, method) for path in sorted(folder.glob(f"{method}_s??.A.output.0.exr"))]
    moving = [frame(path, method) for path in sorted(folder.glob(f"{method}_m??.A.output.0.exr"))]
    if not still:
        return None

    errors = [relative_error(image, reference) for image in still]
    errors = [error - uniform_filter(error, 65) for error in errors]  # remove systematic deviations
    average = finite(load(folder / f"{method}_long.B.output.0.exr"))
    first = load(folder / f"{method}_s00.A.output.0.exr")
    time, time_visibility = gpu(folder, method)
    return {
        "still": float(np.mean([relmse(image, reference) for image in still])),
        "move": float(np.mean([relmse(image, reference) for image in moving])) if moving else np.nan,
        "scorr": float(np.mean([corr(error) for error in errors])),
        "tcorr": float(frame_correlation(errors)),
        "bias": float(np.median(np.abs(block_error(average, reference)))),
        "ratio": float(average.mean() / reference.mean()),
        "long": relmse(average, reference),
        "nonfinite": int((~np.isfinite(first).all(-1)).sum()),
        "ms": time,
        "vb": time_visibility,
    }


def contact_sheet(images, path, columns=6):
    """Save labeled images side by side."""
    from PIL import Image, ImageDraw

    height, width = images[0][1].shape[:2]
    rows = -(-len(images) // columns)
    sheet = Image.new("RGB", (columns * width, rows * height))
    for i, (label, pixels) in enumerate(images):
        image = Image.fromarray(pixels)
        ImageDraw.Draw(image).text((4, 2), label, fill=(255, 0, 0))
        sheet.paste(image, (i % columns * width, i // columns * height))
    sheet.save(path)


def main():
    scene, name = sys.argv[1:3]
    folder = run.ROOT / "results" / name / scene
    ending = "_long.B.output.0.exr"
    thumbnail = lambda image: tonemap(image)[::3, ::3]
    images = []
    for path in sorted(folder.glob("*" + ending)):
        method = path.name[: -len(ending)]
        result = measure(scene, method, folder)
        print(f"{method:8s}", {key: round(value, 4) for key, value in result.items()})
        images.append((method, thumbnail(load(folder / f"{method}_s00.A.output.0.exr"))))
        images.append((method + " long", thumbnail(load(path))))
    images.append(("ref GI", thumbnail(ref(scene, "PT"))))
    images.append(("ref DI", thumbnail(ref(scene, "RTXDI"))))
    contact_sheet(images, folder / "sheet.png")


if __name__ == "__main__":
    main()
