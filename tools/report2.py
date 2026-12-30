"""Tables of the methods on the common basis and of the convergence test -> output. usage: report2.py"""

import json
import converge, numpy as np, results, run
from img import geometric_mean
from latex import MIDRULE, mark_lowest, number, row, write_table
from names import BASIS_LABELS, DIRECT, LABELS, SCENES


def write_basis_table():
    caption = (
        "Methods that modify a single component of the common basis Gather. The upper part lists the relMSE "
        "of single frames for a static camera. The lower part lists geometric means over the scenes and, "
        "for the last three rows, medians"
    )
    scenes = [scene for scene in results.scenes if np.isfinite(results.get(scene, "GATHER", "still"))]

    def product(method):
        """Geometric mean of relMSE times execution time."""
        both = [results.get(s, method, "still") * results.get(s, method, "ms") for s in scenes]
        return geometric_mean([value for value in both if np.isfinite(value)])

    means = lambda key: [number(results.mean(method, key, scenes)) for method in BASIS_LABELS]
    medians = lambda key, digits: [
        f"{results.median(method, key, scenes):.{digits}f}" for method in BASIS_LABELS
    ]
    rows = []
    for scene in scenes:
        errors = [results.get(scene, method, "still") for method in BASIS_LABELS]
        rows.append(row(SCENES[scene], *mark_lowest(errors)))
    rows += [
        MIDRULE,
        row("relMSE, static", *means("still")),
        row("relMSE, motion", *means("move")),
        row("Time (ms)", *means("ms")),
        row(r"relMSE $\times$ time", *[number(product(method)) for method in BASIS_LABELS]),
        row(r"$\rho_t$", *medians("tcorr", 2)),
        row(r"$\rho_s$", *medians("scorr", 3)),
        row("Ratio", *medians("ratio", 3)),
    ]
    head = row("Scene", *BASIS_LABELS.values())
    columns = "l" + "r" * len(BASIS_LABELS)
    style = dict(font="{7.4}{9.2}", gap="1.25pt", wide=False)
    write_table("tab_basis", caption, "tab:basis", head, columns, rows, **style)


def convergence_row(method, verdicts):
    """verdicts: (slope, measures of the longest average, classification) for every scene."""
    slopes, last, classes = zip(*verdicts)
    median = lambda key: float(np.median([measures[key] for measures in last]))
    slope = float(np.nanmedian(slopes))
    worst = max((measures["mean"] for measures in last), key=lambda ratio: abs(ratio - 1))
    error = median("relmse")
    return row(
        {**LABELS, **BASIS_LABELS}[method],
        f"{'$-$' if slope < 0 else ''}{abs(slope):.2f}",
        f"{median('mean'):.3f}",
        f"{worst:.3f}",
        f"{100 * median('block'):.2f}",
        f"{error:.4f}" if error < 0.01 else f"{error:.3f}",
        f"{median('mape'):.3f}",
        f"{median('psnr'):.1f}",
        f"{median('flip'):.3f}",
        f"{classes.count('CONVERGES')}/{len(classes)}",
    )


def write_convergence_table(stored):
    caption = (
        "Convergence test. The running average is compared with the converged reference; medians over the "
        "test scenes are listed for the longest average. Slope, exponent of the decrease of the relMSE with "
        "the number of frames, for which $-1$ is ideal; ratio, quotient of the mean values; worst, ratio "
        "with the largest deviation from one; deviation, median absolute deviation of image blocks; passed, "
        "number of scenes in which the method is classified as convergent. The scene Veach, ajar is omitted "
        "for direct illumination, because it receives almost no direct light"
    )
    rows = []
    for method in {**LABELS, **BASIS_LABELS}:
        verdicts = []
        for scene, methods in stored.items():
            if method in methods and not (scene == "veach-ajar" and method in DIRECT):
                errors = {int(frames): values for frames, values in methods[method].items()}
                verdicts.append(converge.verdict(errors))
        if not verdicts:
            continue
        if method in ("PT", "GATHER"):
            rows.append(MIDRULE)
        rows.append(convergence_row(method, verdicts))
    head = row(*r"Method,Slope,Ratio,Worst,Deviation (\%),relMSE,MAPE,PSNR (dB),FLIP,Passed".split(","))
    style = dict(font="{7.8}{9.6}", gap="5pt")
    write_table("tab_verify", caption, "tab:verify", head, "l" + "r" * 9, rows, **style)


if __name__ == "__main__":
    write_basis_table()
    file = run.ROOT / "results/conv/conv.json"
    if file.exists():
        write_convergence_table(json.loads(file.read_text()))
