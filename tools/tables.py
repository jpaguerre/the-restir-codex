"""Tables of motion, quality, caustics and equal time -> output. usage: tables.py

The last two tables need the renderings of psms.py and extra.py."""

import json
import metrics, numpy as np, results, run
from img import blocks, finite, load, relmse
from latex import MIDRULE, mark_lowest, number, row, write_table
from names import BASIS_LABELS, CAUSTICS_SCENES, DIRECT, GLOBAL, LABELS, SCENES
from report import write_error_table


def write_motion_table():
    caption = (
        "Relative mean squared error of single frames at the end of a camera motion, averaged over four "
        "translations. The lowest value among the methods for direct illumination and among those for "
        "global illumination is in bold, and a dash denotes a combination that is not supported or did not "
        "complete"
    )
    write_error_table("tab_motion", "tab:motion", caption, "move")


def write_quality_table():
    caption = (
        "Further error measures of single frames, averaged over the scenes with area light sources. "
        "PSNR (dB) and the structural similarity index SSIM are computed after gamma correction; higher "
        "values are better. For the perceptual difference FLIP, the mean absolute error relative to the "
        "mean of the reference (MAE), and the median relative error (MedRE), lower values are better"
    )
    stored = json.loads((results.MAIN / "quality.json").read_text())
    columns = [(key, name) for key in "sm" for name in ("psnr", "ssim", "flip", "mae", "medape")]

    def mean(method, key, name):
        entries = [stored.get(scene, {}).get(method, {}) for scene in results.area_light_scenes]
        available = [entry[key][name] for entry in entries if key in entry]
        return np.mean(available) if available else np.nan

    rows = []
    for group in (DIRECT, [*GLOBAL, *BASIS_LABELS]):
        cells = {method: [] for method in group}
        for key, name in columns:
            form = lambda value: (
                f"{abs(value):.{1 if name == 'psnr' else 3}f}" if np.isfinite(value) else "--"
            )
            sign = -1 if name in ("psnr", "ssim") else 1  # higher values are better
            for method, cell in zip(group, mark_lowest([sign * mean(m, key, name) for m in group], form)):
                cells[method].append(cell)
        for method in group:
            if method in ("PT", "GATHER"):
                rows.append(MIDRULE)
            rows.append(row({**LABELS, **BASIS_LABELS}[method], *cells[method]))
    head = (
        r"& \multicolumn{5}{c}{Static camera} & \multicolumn{5}{c}{Camera motion} \\"
        "\n\\cmidrule(r){2-6}\\cmidrule(l){7-11}\n"
        + row("Method", *["PSNR", "SSIM", "FLIP", "MAE", "MedRE"] * 2)
    )
    style = dict(font="{7.6}{9.2}", gap="5pt")
    columns = r"lrrrrr@{\hspace{14pt}}rrrrr"
    write_table("tab_quality", caption, "tab:quality", head, columns, rows, **style)


def caustics_row(scene, method, label):
    """The path-traced image is noisy in the caustics, so it serves only for the comparison of blocks.

    The error of single frames refers to the long average of the other variant of manifold sampling."""
    folder = run.ROOT / "results/psms" / scene
    average = lambda name: finite(load(sorted(folder.glob(name + "_c?????.B.output.0.exr"))[-1]))
    reference = blocks(finite(load(folder / "ref.A.output.0.exr")))
    image = blocks(average(method))
    other = average("PSMS_NR" if method == "PSMS" else "PSMS")
    time, _ = metrics.gpu(folder, method)
    error = relmse(finite(load(folder / f"{method}_c00064.A.output.0.exr")), other)
    bright = reference > 0.01 * reference.mean()
    deviating = np.mean(np.abs(image[bright] / reference[bright] - 1) > 0.1)
    return row(
        CAUSTICS_SCENES[scene] if method == "PT" else "",
        label,
        f"{time:.1f}",
        number(error),
        number(error * time),
        f"{image.mean() / reference.mean():.3f}",
        f"{100 * deviating:.0f}",
    )


def write_caustics_table():
    caption = (
        "Caustics. Execution time (ms), relMSE of the 64th frame, product of both, ratio of the mean value "
        "of the long-run average to that of a path-traced image, and proportion of image blocks that "
        r"deviate from this image by more than 10\%, for path tracing, for manifold sampling without reuse, "
        "and for PSMS-ReSTIR. The relMSE is computed with respect to the long-run average of the other "
        "variant of manifold sampling, because path tracing does not converge in the caustics"
    )
    rows = []
    for scene in CAUSTICS_SCENES:
        if rows:
            rows.append(MIDRULE)
        for method, label in (("PT", "PT"), ("PSMS_NR", "no reuse"), ("PSMS", "PSMS")):
            rows.append(caustics_row(scene, method, label))
    head = row("Scene", "Method", "Time", "relMSE", "Product", "Ratio", "Blocks")
    style = dict(font="{7.6}{9.2}", gap="2.3pt", wide=False)
    write_table("tab_psms", caption, "tab:psms", head, "llrrrrr", rows, **style)


def path_tracing_error(scene, budget):
    """relMSE of path tracing within a time budget in milliseconds."""
    paths = (run.ROOT / "results/extra/equal" / scene).glob(f"pt{budget:02d}ms_*.A.output.0.exr")
    paths = [path for path in paths if "_half" not in path.name]
    return relmse(np.nan_to_num(load(paths[0])), metrics.ref(scene, "PT")) if paths else np.nan


def write_equal_time_table():
    caption = (
        "Comparison with path tracing at equal time (relMSE, static camera). The columns PT contain as many "
        "samples per pixel as can be computed in 10~ms and 40~ms, respectively. The execution times of the "
        "methods in the left group are between 5 and 12~ms and those of the methods in the right group "
        "approximately 40~ms"
    )
    groups = ((10, ("GRPT", "AREAPT", "SPLATB")), (40, ("BDPT", "GDPT")))
    rows = []
    errors = []
    for scene in results.area_light_scenes:
        values, cells = [], []
        for budget, methods in groups:
            group = [path_tracing_error(scene, budget)]
            group += [results.get(scene, method, "still") for method in methods]
            values += group
            cells += mark_lowest(group)
        errors.append(values)
        rows.append(row(SCENES[scene], *cells))
    means = np.exp(np.nanmean(np.log(errors), 0))
    rows.append(MIDRULE + " " + row("Geometric mean", *map(number, means)))
    head = (
        r"& \multicolumn{4}{c}{10 ms} & \multicolumn{3}{c}{40 ms} \\"
        "\n\\cmidrule(r){2-5}\\cmidrule(l){6-8}\n"
        r"Scene & PT & PT-R & Area-PT & Splat & PT & BDPT & Grad \\"
    )
    style = dict(font="{7.1}{8.8}", gap="1.6pt", wide=False)
    columns = r"lrrrr@{\hspace{5pt}}rrr"
    write_table("tab_equal", caption, "tab:equal", head, columns, rows, **style)


if __name__ == "__main__":
    write_motion_table()
    write_quality_table()
    write_caustics_table()
    write_equal_time_table()
