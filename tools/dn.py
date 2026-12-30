"""Denoises the stored sequences with OptiX and SVGF and measures them -> results/dn/m.

usage: dn.py scenes(,) methods(,)|all [part/parts]   Several processes may run at once, one for each part."""

import json, sys, time, warnings
import metrics, numpy as np, OpenEXR
from dnlib import FOLDER, load_png, optix, svgf, view_matrix
from img import LUMINANCE, flip, load, psnr, relmse
from names import STUDY_METHODS
from quality import ssim

warnings.filterwarnings("ignore")
SEQUENCES = "abc"  # static view and two camera motions
MEASURES = ("relmse", "psnr", "ssim", "flip")


def load_signed(path):
    """Read an EXR file whose values are stored in a single RGB channel."""
    return OpenEXR.File(str(path)).channels()["RGB"].pixels.astype(np.float32)


def load_guides(scene, sequence, i, pixel_area):
    """Guide layers of one frame. Albedo is the sum of the diffuse and the specular albedo."""
    center = FOLDER / scene / "guide1"
    area = FOLDER / scene / "guide16"
    name = "x_a00" if sequence == "a" else f"x_{sequence}{i:02d}"
    if pixel_area:
        albedo = load(area / f"{name}.Aalbedo.output.0.exr") + load(area / f"{name}.Aspec.output.0.exr")
        normal = load_signed(area / f"{name}.Anormal.output.0.exr")
        emission = load(area / f"{name}.Aemissive.output.0.exr")
    else:
        albedo = load_png(center / f"{name}.M.albedo.0.png")
        albedo = albedo + load_png(center / f"{name}.M.specularAlbedo.0.png")
        normal = load_signed(center / f"{name}.VB.guideNormalW.0.exr")
        emission = load(center / f"{name}.VB.emissive.0.exr")
    length = np.linalg.norm(normal, axis=-1, keepdims=True)
    motion = np.load(center / f"{name}.mvec.npy")[..., :2]
    return dict(
        albedo=np.clip(albedo, 0, 1),
        normal=np.where(length > 1e-3, normal / np.maximum(length, 1e-6), 0),
        emission=emission,
        depth=np.load(center / f"{name}.linearZ.npy")[..., :2],
        motion=motion * (0 if sequence == "a" else 1),
        fwidth=load_signed(center / f"{name}.VR.pnFwidth.0.exr")[..., :2],
        background=load(center / f"{name}.VB.mask.0.exr")[..., 0] < 0.5,
    )


def denoise(color, guides, view, is_first):
    """The noisy frame with both filtered versions, and the execution times."""
    background = guides["background"]
    learned, time_optix = optix(color, guides["albedo"], guides["normal"], guides["motion"], view, is_first)
    # SVGF multiplies by the albedo at the end, so an undefined albedo would turn surfaces black
    filtered, time_svgf = svgf(
        color,
        np.maximum(guides["albedo"], 0.02),
        np.minimum(guides["emission"], 1e6),
        np.where(background[..., None], np.float32([0, 0, 1]), guides["normal"]),
        guides["depth"],
        guides["motion"],
        guides["fwidth"],
        is_first,
    )
    filtered[background] = color[background]
    images = {"noisy": color, "optix": learned, "svgf": filtered}
    return images, {"optix": time_optix, "svgf": time_svgf}


def measure_image(image, reference, with_flip=True):
    positive = np.maximum(image, 0)
    result = dict(
        relmse=relmse(image, reference), psnr=psnr(positive, reference), ssim=ssim(positive, reference)
    )
    if with_flip:
        result["flip"] = flip(positive, reference)
    return result


def average(results, flicker, times):
    """Mean measures for static frames (s) and motions (m) of every filter."""
    summary = {}
    for name in results["s"]:
        summary[name] = {"flicker": float(np.mean(flicker[name]))}
        for key in "sm":
            summary[name][key] = {
                measure: float(np.mean([r[measure] for r in results[key][name] if measure in r]))
                for measure in MEASURES
            }
        if name in times:
            summary[name]["ms"] = float(np.median(times[name]))
    return summary


def save_images(scene, method, sequence, images):
    folder = FOLDER / "out" / scene
    folder.mkdir(parents=True, exist_ok=True)
    halves = {name: np.clip(image, 0, 65000).astype(np.float16) for name, image in images.items()}
    np.savez_compressed(folder / f"{method}_{sequence}.npz", **halves)


def evaluate(scene, method):
    """Denoise all sequences of one method in one scene."""
    reference = metrics.ref(scene, method)
    brightness = reference @ LUMINANCE + 0.01
    pixel_area = method in metrics.PIXEL_AREA | metrics.NO_MIRRORS
    view = view_matrix(scene)
    static_guides = load_guides(scene, "a", 0, pixel_area)
    names = ("noisy", "optix", "svgf")
    results = {key: {name: [] for name in names} for key in "sm"}
    flicker = {name: [] for name in names}
    times = {"optix": [], "svgf": []}

    for sequence in SEQUENCES:
        paths = sorted((FOLDER / scene / method).glob(f"x_{sequence}??.A.output.0.exr"))
        previous = None
        for i, path in enumerate(paths):
            is_static = sequence == "a"
            guides = static_guides if is_static else load_guides(scene, sequence, i, pixel_area)
            images, frame_times = denoise(metrics.frame(path, method), guides, view, i == 0)
            for name, milliseconds in frame_times.items():
                times[name].append(milliseconds)

            remaining = len(paths) - 1 - i
            if is_static and remaining < 8:
                for name, image in images.items():
                    if previous:
                        change = np.abs((image - previous[name]) @ LUMINANCE) / brightness
                        flicker[name].append(float(change.clip(0, 10).mean()))
                    if remaining in (0, 4):
                        results["s"][name].append(measure_image(image, reference, remaining == 0))
                previous = images
            if remaining == 0:
                save_images(scene, method, sequence, images)
                if not is_static:
                    for name, image in images.items():
                        results["m"][name].append(measure_image(image, reference))
    return average(results, flicker, times)


def describe(result):
    parts = []
    for name, values in result.items():
        still, moving = values["s"], values["m"]
        parts.append(
            f"{name}: relMSE {still['relmse']:.4f}/{moving['relmse']:.4f}"
            f" PSNR {still['psnr']:.1f}/{moving['psnr']:.1f}"
            f" FLIP {still['flip']:.3f} flicker {values['flicker']:.3f}"
        )
    return " | ".join(parts)


def main():
    folder = FOLDER / "m"
    folder.mkdir(exist_ok=True)
    methods = STUDY_METHODS if sys.argv[2] == "all" else sys.argv[2].split(",")
    part, parts = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/"))
    tasks = [(scene, method) for scene in sys.argv[1].split(",") for method in methods][part::parts]
    result_file = lambda task: folder / "{}_{}.json".format(*task)
    is_rendered = lambda scene, method: all((FOLDER / scene / f).exists() for f in (method, "guide16"))

    while not (FOLDER / "STOP").exists():
        tasks = [task for task in tasks if not result_file(task).exists()]
        if not tasks:
            break
        ready = [task for task in tasks if is_rendered(*task)]
        if not ready:
            time.sleep(5)  # wait for the renderings of dnseq.py
            continue
        start = time.time()
        result = evaluate(*ready[0])
        result_file(ready[0]).write_text(json.dumps(result, indent=1))
        print(*ready[0], f"{time.time() - start:.0f}s", describe(result), flush=True)
    print("DN_PART_END", len(tasks), "left", flush=True)


if __name__ == "__main__":
    main()
