"""Tables and figures of the denoising study and of the dynamic scenes -> output. usage: dnfigs.py name ...

Names: tab_dn, tab_dyn, f_dn, f_dnscatter, f_dyn, f_rec, and rank, which prints rank correlations."""

import sys
import metrics, numpy as np, results, run
from correlation import partial_correlation
from dynm import brightness_ratio, visible_lights
from figs import crop, exposure
from img import geometric_mean, tonemap
from latex import MIDRULE, bold, number, row, write_table
from names import ALL_LABELS, DENOISING_SCENES, DYNAMIC_SCENES, SCENES, STUDY_METHODS
from plots import *
from scipy.stats import rankdata, spearmanr

FILTERS = {"noisy": "Noisy", "optix": "OptiX", "svgf": "SVGF"}
CONDITIONS = {
    "S": "Static",
    "C": "C",
    "L": "L",
    "O": "O",
    "CL": "C+L",
    "CO": "C+O",
    "LO": "L+O",
    "CLO": "All",
}
UNBIASED = ("GRPTU", "CONDU")
COMPARED = [method for method in STUDY_METHODS if method not in UNBIASED]
TABLE_METHODS = ["PT", "PTAA"] + STUDY_METHODS[1:]  # path tracing with both integration domains
CROP_SIZE = (150, 120)
MAXIMUM = 1000  # larger errors are not stated


def denoised(scene, method, *keys):
    """Value of the denoising study. Keys: filter, then flicker, or s or m and the measure."""
    return results.nested(results.study("dn", scene, method), *keys)


def denoised_mean(method, *keys):
    """Geometric mean over the scenes, or NaN if a scene is missing."""
    values = [denoised(scene, method, *keys) for scene in DENOISING_SCENES]
    return geometric_mean(values) if np.isfinite(values).all() else np.nan


def format_column(values):
    """Set the lowest value in bold and state only the order of magnitude of very large errors."""
    lowest = np.nanmin(values)
    cells = [r"$>\!10^3$" if value > MAXIMUM else number(value) for value in values]
    return [bold(cell) if value == lowest else cell for cell, value in zip(cells, values)]


def table_rows(methods, columns):
    """columns: values of all methods for every column."""
    columns = [format_column(column) for column in columns]
    return [row(ALL_LABELS[method], *cells) for method, *cells in zip(methods, *columns)]


def filter_head(groups):
    """Head with the three filters below every group."""
    spans = row("", *[r"\multicolumn{3}{c}{%s}" % group for group in groups]).strip()
    rules = ""
    for i in range(len(groups)):
        trim = "l" if i == len(groups) - 1 else "lr"
        rules += r"\cmidrule(%s){%d-%d}" % (trim, 3 * i + 2, 3 * i + 4)
    return "\n".join([spans, rules, row("Method", *[*FILTERS.values()] * len(groups))])


def filter_columns(groups):
    return "l" + r"rrr@{\hspace{8pt}}" * (groups - 1) + "rrr"


def write_denoising_means():
    caption = (
        "Error before and after denoising, geometric means over four scenes (Veach, ajar; Kitchen; Bistro "
        "interior; Coffee maker). Noisy, output of the method; OptiX, learned temporal denoiser; SVGF, "
        "spatiotemporal variance-guided filter; flicker, mean relative change between consecutive frames of "
        "a static view; PT (area), path tracing that integrates over the area of a pixel; (u), "
        "configuration with ray-traced weights in the direct illumination stage. The lowest value of each "
        "column is set in bold"
    )
    groups = {
        "relMSE, static": ("s", "relmse"),
        "relMSE, motion": ("m", "relmse"),
        "FLIP, static": ("s", "flip"),
        "FLIP, motion": ("m", "flip"),
        "Flicker, static": ("flicker",),
    }
    columns = [
        [denoised_mean(method, name, *keys) for method in TABLE_METHODS]
        for keys in groups.values()
        for name in FILTERS
    ]
    rows = table_rows(TABLE_METHODS, columns)
    write_table("tab_denoise", caption, "tab:denoise", filter_head(groups), filter_columns(5), rows)


def write_denoising_scenes():
    rows = []
    for key, title in (("s", "Static camera"), ("m", "Moving camera")):
        if rows:
            rows.append(MIDRULE)
        columns = [
            [denoised(scene, method, name, key, "relmse") for method in TABLE_METHODS]
            for scene in DENOISING_SCENES
            for name in FILTERS
        ]
        rows.append(r"\multicolumn{13}{@{}l}{\textit{%s}} \\" % title)
        rows += table_rows(TABLE_METHODS, columns)
    caption = "relMSE before and after denoising for each scene"
    head = filter_head([SCENES[scene] for scene in DENOISING_SCENES])
    label = "tab:denoisescenes"
    write_table("tab_denoise_scenes", caption, label, head, filter_columns(4), rows, gap="3.4pt")


def tab_dn():
    write_denoising_means()
    write_denoising_scenes()


def tab_dyn():
    head = "\n".join(
        [
            r"& \multicolumn{8}{c}{%s} & \multicolumn{8}{c}{%s} \\"
            % tuple(SCENES[s] for s in DYNAMIC_SCENES),
            r"\cmidrule(lr){2-9}\cmidrule(l){10-17}",
            row("Method", *[*CONDITIONS.values()] * 2),
        ]
    )
    style = dict(font="{7.2}{9}", gap="2.5pt")
    alignment = "l" + "r" * 8 + r"@{\hspace{8pt}}" + "r" * 8
    pairs = [(scene, condition) for scene in DYNAMIC_SCENES for condition in CONDITIONS]
    value = lambda scene, method, *keys: results.nested(results.study("dyn", scene, method), *keys)

    caption = (
        "relMSE in scenes with moving camera (C), light source (L), and objects (O), and their "
        "combinations. All movements last 24 frames and end in the configuration of the reference. The "
        "lowest value of each column is set in bold"
    )
    columns = [[value(scene, m, condition, "relmse") for m in STUDY_METHODS] for scene, condition in pairs]
    rows = table_rows(STUDY_METHODS, columns)
    write_table("tab_dynamic", caption, "tab:dynamic", head, alignment, rows, **style)

    caption = (
        "Mean value of the image, without directly visible light sources, divided by that of the reference "
        r"at the end of the movements of Table~\ref{tab:dynamic}. Values below one indicate illumination "
        "that lags behind the brightening scene"
    )
    rows = []
    for method in STUDY_METHODS:
        ratios = [value(scene, method, condition, "ratio") for scene, condition in pairs]
        cells = [f"{ratio:.2f}" if np.isfinite(ratio) else "--" for ratio in ratios]
        rows.append(row(ALL_LABELS[method], *cells))
    write_table("tab_dynratio", caption, "tab:dynratio", head, alignment, rows, **style)


def rank():
    """Order of the methods before and after denoising, and relation of correlation and gain."""
    errors = lambda scene, name, key, methods: np.array(
        [denoised(scene, method, name, key, "relmse") for method in methods]
    )
    for key, camera in (("s", "static"), ("m", "motion")):
        for name in ("optix", "svgf"):
            values = []
            for scene in DENOISING_SCENES:
                noisy, filtered = (errors(scene, n, key, STUDY_METHODS) for n in ("noisy", name))
                values.append(round(float(spearmanr(noisy, filtered)[0]), 2))
            means = [[denoised_mean(m, n, key, "relmse") for m in STUDY_METHODS] for n in ("noisy", name)]
            print(f"{camera}, order before and after {name}: {values}, means {spearmanr(*means)[0]:.2f}")

    # Area-PT and Splat are identical to Gather for a static camera
    distinct = [method for method in COMPARED if method not in ("AREAPT", "SPLATB")]
    for methods in (COMPARED, distinct, [method for method in distinct if method != "GDPT"]):
        for name in ("optix", "svgf"):
            values = []
            for scene in DENOISING_SCENES:
                noise = np.log(errors(scene, "noisy", "s", methods))
                gain = rankdata(np.log(errors(scene, name, "s", methods)) - noise)
                correlation = rankdata([results.get(scene, method, "scorr") for method in methods])
                noise = rankdata(noise)
                pairs = partial_correlation(correlation, gain), partial_correlation(noise, gain)
                values.append((*pairs, partial_correlation(correlation, gain, noise)))
            print(f"{len(methods)} methods, {name}: (correlation~gain, noise~gain, partial) {values}")


def comparison(name, scenes, methods, variants, read, error):
    """Enlarged regions of the methods (columns) for several variants (rows) in two scenes.

    scenes: corner of the region; read(scene, method): images; error(scene, method, variant): relMSE."""
    ratio = CROP_SIZE[1] / CROP_SIZE[0]
    figure = plt.figure(figsize=(WIDTH, 6 * WIDTH / 10 * ratio + 0.95))
    margins = dict(left=0.022, right=0.998, top=0.972, bottom=0.02)
    outer = figure.add_gridspec(2, 1, hspace=0.085, **margins)
    for area, (scene, corner) in zip(outer, scenes.items()):
        grid = area.subgridspec(3, len(methods) + 1, wspace=0.03, hspace=0.2)
        for j, method in enumerate([*methods, "REF"]):
            is_reference = method == "REF"
            images = [metrics.ref(scene, "PT")] * 3 if is_reference else read(scene, method)
            for i, (image, (variant, label)) in enumerate(zip(images, variants.items())):
                axes = figure.add_subplot(grid[i, j])
                pixels = crop(tonemap(image, exposure(scene)), corner, CROP_SIZE)
                show(axes, pixels, interpolation="nearest")
                if i == 0:
                    title = "Reference" if is_reference else ALL_LABELS[method]
                    axes.set_title(title, fontsize=6.8, pad=2)
                if j == 0:
                    axes.set_ylabel(label, fontsize=6.6, labelpad=1.5)
                if not is_reference:
                    style = dict(transform=axes.transAxes, ha="center", va="top", fontsize=6)
                    axes.text(0.5, -0.03, number(error(scene, method, variant)), **style)
    save(figure, name)


def f_dn():
    """Images after the camera motion before and after denoising."""

    def read(scene, method):
        images = np.load(run.ROOT / f"results/dn/out/{scene}/{method}_b.npz")
        return [images[name].astype(np.float32) for name in FILTERS]

    scenes = {"kitchen": (372, 392), "bistro": (600, 330)}
    methods = ["PT", "FGPLUS", "COND", "GRPT", "AREAPT", "GATHER", "HIST", "BDPT", "GDPT"]
    error = lambda scene, method, name: denoised(scene, method, name, "m", "relmse")
    comparison("f_denoise", scenes, methods, FILTERS, read, error)


def f_dyn():
    """Images at the end of the movements."""
    variants = {"S": "Static", "L": "Light", "CLO": "All"}

    def read(scene, method):
        folder = run.ROOT / "results/dyn" / scene
        return [metrics.frame(folder / f"{method}_{name}_00.A.output.0.exr", method) for name in variants]

    scenes = {"veach-ajar": (600, 360), "kitchen": (372, 392)}
    methods = ["PT", "GI", "FGPLUS", "COND", "GRPT", "SPLATB", "GATHER", "BDPT", "GDPT"]
    error = lambda scene, method, name: results.nested(results.study("dyn", scene, method), name, "relmse")
    comparison("f_dynamic", scenes, methods, variants, read, error)


# x, y and alignment of the labels of f_dnscatter for the moving camera, in points
SCATTER_LABELS = {
    "HIST": (3, -2, "left", "center"),
    "BDPT": (-2, -3, "left", "top"),
    "GRPT": (3, 1, "left", "center"),
    "SPLATB": (3, -1, "left", "center"),
    "COND": (3, 1, "left", "center"),
    "GATHER": (0, -3, "center", "top"),
}


def f_dnscatter():
    """relMSE before and after the denoiser of OptiX."""
    figure, panels = plt.subplots(1, 2, figsize=(3.35, 1.95), sharey=True)
    for axes, key, title in zip(panels, "sm", ("static camera", "moving camera")):
        points = {
            method: [denoised_mean(method, name, key, "relmse") for name in ("noisy", "optix")]
            for method in COMPARED
        }
        axes.scatter(*zip(*points.values()), s=13, color=BLUE, zorder=3, lw=0)
        axes.set_xscale("log")
        axes.set_yscale("log")
        axes.set_title(title, fontsize=7.5, pad=2)
        axes.set_xlabel("relMSE, noisy", fontsize=7, labelpad=1)
        axes.tick_params(labelsize=6.3, pad=1.5)
        for method, point in points.items():
            label = ALL_LABELS[method]
            if key == "s" and method in ("AREAPT", "SPLATB"):
                continue  # they coincide with Gather
            if key == "s" and method == "GATHER":
                label = "Gather, Splat, Area-PT"
            is_right = np.log10(point[0]) > -0.35
            position = (-3, -1, "right", "center") if is_right else (3, -1, "left", "center")
            if key == "m":
                position = SCATTER_LABELS.get(method, position)
            dx, dy, horizontal, vertical = position
            style = dict(textcoords="offset points", fontsize=5.4, ha=horizontal, va=vertical)
            axes.annotate(label, point, xytext=(dx, dy), **style)
    panels[0].set_ylabel("relMSE after OptiX", fontsize=7, labelpad=1)
    figure.tight_layout(pad=0.25, w_pad=0.5)
    save(figure, "f_dnscatter")


RECOVERY_CURVES = [
    ("GI", LIGHT_GRAY, ":"),
    ("FG", LIGHT_GRAY, "--"),
    ("FGPLUS", ORANGE, "-"),
    ("COND", LIGHT_GRAY, "-."),
    ("GRPT", BLUE, "--"),
    ("SPLATB", GREEN, "--"),
    ("GATHER", BLUE, "-"),
    ("BDPT", GREEN, "-"),
    ("GDPT", ORANGE, "--"),
]


def f_rec():
    """Brightness after the light has stopped."""
    frames = [0, 1, 2, 4, 8, 16, 32, 64, 128]
    figure, panels = plt.subplots(1, 2, figsize=(WIDTH, 1.95), sharey=True)
    for axes, scene in zip(panels, DYNAMIC_SCENES):
        folder = run.ROOT / "results/dynrec" / scene
        mask = ~visible_lights(scene)
        for method, color, line in RECOVERY_CURVES:
            reference = metrics.ref(scene, method)
            ratios = []
            for frame in frames:
                name = f"r{frame:04d}" if frame else "00"
                image = metrics.frame(folder / f"{method}_L_{name}.A.output.0.exr", method)
                ratios.append(brightness_ratio(image, reference, mask))
            axes.plot(range(len(frames)), ratios, color=color, ls=line, lw=1.3, label=ALL_LABELS[method])
            print(scene, method, np.round(ratios, 2))
        axes.axhline(1, color="#bbbbbb", lw=0.6, zorder=0)
        axes.set_xticks(range(len(frames)), frames)
        axes.set_title(SCENES[scene], fontsize=8, pad=3)
        axes.set_xlabel("frames after the light has stopped", fontsize=7.5, labelpad=1)
        axes.tick_params(labelsize=7)
        axes.set_ylim(0, 1.15)
    panels[0].set_ylabel("mean value / reference", fontsize=7.5)
    handles, labels = panels[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper center", handlelength=1.9, **COMPACT_LEGEND)
    figure.tight_layout(pad=0.3, rect=(0, 0, 1, 0.91))
    save(figure, "f_recovery")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        globals()[name]()
