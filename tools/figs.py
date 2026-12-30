"""Figures that are computed from renderings and measurements -> output/figures. usage: figs.py name ...

The names are those of the functions without an underscore, for example teaser, pageA or seq."""

import json, sys
import metrics, numpy as np, results, run
from img import LUMINANCE, blocks, finite, load, relmse, tonemap
from latex import number
from names import ALL_LABELS, BASIS_LABELS, CAUSTICS_SCENES, GLOBAL, SCENES
from plots import *

EXTRA = run.ROOT / "results/extra"
EXPOSURE = {
    "veach-ajar": 1.6,
    "kitchen": 1.6,
    "bathroom": 1.3,
    "bedroom": 1.3,
    "staircase": 1.6,
    "bistro": 1.6,
    "classroom": 2.5,
    "dining-room": 1.2,
    "lamp": 2.2,
}
# upper left corner of the enlarged region
CROPS = {
    "coffee": (560, 330),
    "veach-ajar": (560, 380),
    "kitchen": (560, 440),
    "bathroom": (700, 180),
    "bathroom2": (180, 300),
    "bedroom": (560, 480),
    "glass-of-water": (520, 360),
    "lamp": (700, 130),
    "staircase": (640, 420),
    "staircase2": (560, 420),
    "bistro": (560, 330),
    "classroom": (330, 470),
    "dining-room": (520, 400),
    "living-room": (560, 420),
}
CROP_SIZE = (192, 114)
CURVES = [
    ("PT", GRAY, "-"),
    ("GI", "#7fb3f0", "-"),
    ("GRPT", BLUE, "-"),
    ("SPLATB", GREEN, "-"),
    ("COND", DARK_BLUE, "--"),
    ("FG", "#f9b48f", "-"),
    ("FGPLUS", ORANGE, "-"),
    ("BDPT", DARK_ORANGE, "--"),
    ("GDPT", VIOLET, "-"),
]
BASIS_CURVES = [
    ("GATHER", GRAY, "-"),
    ("MCMC", BLUE, "-"),
    ("HIST", ORANGE, "-"),
    ("PG", GREEN, "-"),
    ("SPMIS", VIOLET, "-"),
    ("CGNS", DARK_BLUE, "--"),
    ("CV", DARK_ORANGE, "--"),
]


def exposure(scene):
    return EXPOSURE.get(scene, 1.0)


def single_frame(scene, method, suffix="s00"):
    """One frame of the main experiment, the reference (REF), or None if there is no image."""
    if method == "REF":
        return metrics.ref(scene, "PT")
    path = results.MAIN / scene / f"{method}_{suffix}.A.output.0.exr"
    return metrics.frame(path, method) if path.exists() else None


def long_average(scene, method):
    return load(results.MAIN / scene / f"{method}_long.B.output.0.exr")


def crop(image, corner, size):
    return image[corner[1] : corner[1] + size[1], corner[0] : corner[0] + size[0]]


def add_frame(axes, corner, size):
    axes.add_patch(plt.Rectangle(corner, *size, fill=False, ec=ORANGE, lw=1.1))


def add_grid(axes, **options):
    axes.grid(True, lw=0.35, color=GRID, **options)
    axes.tick_params(labelsize=7)


# Pages with a large reference on the left and enlarged regions of the methods on the right

REFERENCE_WIDTH = 2.42  # relative to the width of one enlarged region
METHOD_ROWS = [
    ["PT", "GI", "FG", "FGPLUS", "GRPT", "COND"],
    ["AREAPT", "SPLATB", "BDPT", "GDPT", "PTE", "REF"],
]


def scene_block(figure, area, scene, rows, suffix, key, aspect):
    """One scene of a page. aspect: width of the large image divided by its height."""
    count = len(rows[0])
    widths = [REFERENCE_WIDTH] + [1] * count
    grid = area.subgridspec(len(rows), count + 1, width_ratios=widths, wspace=0.025, hspace=0.17)
    x, y = CROPS[scene]

    axes = figure.add_subplot(grid[:, 0])
    width = min(1280, int(720 * aspect))
    left = int(np.clip(x + CROP_SIZE[0] / 2 - width / 2, 0, 1280 - width))
    reference = tonemap(metrics.ref(scene, "PT"), exposure(scene))
    show(axes, reference[:, left : left + width], interpolation="antialiased", aspect="auto")
    add_frame(axes, (x - left, y), CROP_SIZE)
    style = dict(va="top", color="white", fontsize=7.5, fontweight="bold", path_effects=OUTLINE)
    axes.text(0.02, 0.975, SCENES[scene], transform=axes.transAxes, **style)

    for i, row in enumerate(rows):
        for j, method in enumerate(row):
            axes = figure.add_subplot(grid[i, j + 1])
            hide_axes(axes)
            label = "Reference" if method == "REF" else ALL_LABELS[method]
            image = single_frame(scene, method, suffix)
            if image is None:
                axes.set_facecolor("#eeeeee")
                axes.set_box_aspect(CROP_SIZE[1] / CROP_SIZE[0])
                style = dict(ha="center", va="center", fontsize=6, color="#777777")
                axes.text(0.5, 0.5, "not\nsupported", transform=axes.transAxes, **style)
            else:
                pixels = crop(tonemap(image, exposure(scene)), (x, y), CROP_SIZE)
                axes.imshow(pixels, interpolation="nearest")
                if method != "REF":
                    label += f"  {number(results.get(scene, method, key))}"
            style = dict(ha="center", va="top", fontsize=6.4)
            axes.text(0.5, -0.035, label, transform=axes.transAxes, **style)


def page(name, scenes, rows, suffix="s00", key="still"):
    scenes = [scene for scene in scenes if scene in results.values]
    columns = len(rows[0])
    width = WIDTH / (columns + REFERENCE_WIDTH + 0.02 * columns)
    height = len(rows) * (width * CROP_SIZE[1] / CROP_SIZE[0] + 0.135)
    figure = plt.figure(figsize=(WIDTH, len(scenes) * (height + 0.03)))
    bottom = 0.018 * 7 / len(scenes) / len(rows)
    grid = figure.add_gridspec(
        len(scenes), 1, left=0.001, right=0.999, top=0.999, bottom=bottom, hspace=0.045
    )
    for area, scene in zip(grid, scenes):
        aspect = REFERENCE_WIDTH * width / (height - 0.12)
        scene_block(figure, area, scene, rows, suffix, key, aspect)
    save(figure, name)


def pageA():
    scenes = ["coffee", "kitchen", "bathroom2", "bedroom", "glass-of-water", "staircase", "bistro"]
    page("f_pageA", scenes, METHOD_ROWS)


def pageB():
    scenes = ["veach-ajar", "bathroom", "lamp", "staircase2", "classroom", "dining-room", "living-room"]
    page("f_pageB", scenes, METHOD_ROWS)


def motion():
    page("f_motion", ["kitchen", "staircase", "bistro"], METHOD_ROWS, "m00", "move")


def basis():
    rows = [["PT", "GATHER", "MCMC", "HIST", "PG"], ["SPMIS", "CGNS", "CV", "BDPT", "REF"]]
    page("f_basis", ["kitchen", "bathroom2", "staircase"], rows)


def teaser():
    """Vertical strips of one image, each rendered by a different method."""
    scene = "kitchen"
    methods = ["PT", "GI", "GRPT", "SPLATB", "BDPT", "REF"]
    width = 1280 / len(methods)
    image = np.zeros((720, 1280, 3), np.uint8)
    for i, method in enumerate(methods):
        strip = np.s_[:, round(i * width) : round((i + 1) * width)]
        image[strip] = tonemap(single_frame(scene, method), 1.7)[strip]
    figure, axes = plt.subplots(figsize=(WIDTH, WIDTH * 0.5625 * 0.72))
    show(axes, image[110:628], interpolation="antialiased")
    for i, method in enumerate(methods):
        title, details = "Reference", "16,000 spp"
        if method != "REF":
            title = ALL_LABELS[method]
            error = number(results.get(scene, method, "still"))
            details = f"{results.get(scene, method, 'ms'):.1f} ms, relMSE {error}"
        if i:
            axes.axvline(i * width - 0.5, color="white", lw=1)
        style = dict(ha="center", color="white", path_effects=OUTLINE)
        axes.text((i + 0.5) * width, 12, title, va="top", fontsize=9, fontweight="bold", **style)
        axes.text((i + 0.5) * width, 506, details, va="bottom", fontsize=6.6, **style)
    figure.subplots_adjust(0, 0, 1, 1)
    save(figure, "f_teaser")


def scenes():
    """References of all scenes."""
    figure, panels = plt.subplots(3, 6, figsize=(WIDTH, WIDTH / 6 * 3 * 0.5625 + 0.42))
    panels = panels.ravel()
    images = [(SCENES[scene], lambda scene=scene: metrics.ref(scene, "PT")) for scene in results.scenes]
    for scene, label in CAUSTICS_SCENES.items():
        path = run.ROOT / f"results/psms/{scene}/ref.A.output.0.exr"
        if path.exists():
            images.append((label, lambda path=path: np.nan_to_num(load(path))))
    for axes, (label, read) in zip(panels, images):
        show(axes, tonemap(read())[::2, ::2], interpolation="antialiased")
        axes.set_xlabel(label, fontsize=7, labelpad=1.5)
    for axes in panels[len(images) :]:
        axes.set_visible(False)
    figure.subplots_adjust(left=0.002, right=0.998, top=0.998, bottom=0.05, wspace=0.02, hspace=0.18)
    save(figure, "f_scenes")


def ris():
    """Resampled importance sampling of a function with two lobes from uniform candidates."""
    lobe = lambda x, center, width: np.exp(-(((x - center) / width) ** 2))
    target = lambda x: 0.25 + lobe(x, 0.3, 0.07) * 2.2 + lobe(x, 0.72, 0.11) * 1.2
    random = np.random.default_rng(1)
    positions = np.linspace(0, 1, 801)
    integral = np.trapezoid(target(positions), positions)
    count = 200000
    figure, panels = plt.subplots(1, 4, figsize=(WIDTH, 1.55), sharey=True)
    for axes, candidates in zip(panels, (1, 4, 16, 64)):
        x = random.random((count, candidates))
        weights = target(x)
        threshold = random.random((count, 1)) * weights.sum(1)[:, None]
        selected = x[np.arange(count), (weights.cumsum(1) > threshold).argmax(1)]
        variance = weights.mean(1).var() / integral**2
        axes.hist(selected, np.linspace(0, 1, 61), density=True, color=BLUE, alpha=0.55, lw=0)
        axes.plot(positions, target(positions) / integral, color=ORANGE, lw=1.3)
        axes.set_title(f"$M={candidates}$,  rel. variance {variance:.3f}", fontsize=8)
        axes.set_xticks([0, 0.5, 1])
        axes.set_xlabel("sample $x$", fontsize=8, labelpad=1)
        axes.tick_params(labelsize=7)
    panels[0].set_ylabel("density", fontsize=8)
    style = dict(transform=panels[0].transAxes, ha="right", va="top", fontsize=7.5)
    panels[0].text(0.98, 0.93, "target $\\hat p$", color=ORANGE, **style)
    panels[0].text(0.98, 0.78, "output of RIS", color=BLUE, **style)
    figure.tight_layout(pad=0.3, w_pad=0.6)
    save(figure, "f_ris")


def relative_deviation(scene, method):
    """Deviation of the long average in blocks of 8 x 8 pixels; dark areas are compared with 5% of the mean."""
    reference = blocks(metrics.ref(scene, method), 8)
    image = blocks(finite(long_average(scene, method)), 8)
    return (image - reference) / np.maximum(reference, 0.05 * reference.mean())


def biasmap():
    """Maps of the systematic deviation of every method in two scenes."""
    methods = "RTXDI RTXDIU AREA GI FG FGPLUS GRPT COND AREAPT SPLATB".split()
    methods += "BDPT GDPT PTE MCMC HIST PG SPMIS CGNS CV".split()
    exists = lambda scene, method: (results.MAIN / scene / f"{method}_long.B.output.0.exr").exists()
    methods = [method for method in methods if exists("kitchen", method)]
    names = ["kitchen", "staircase2"]
    columns = 7
    rows = -(-(len(methods) + 1) // columns)
    height = (WIDTH / columns * 0.5625 + 0.17) * rows * len(names) + 0.3
    figure, panels = plt.subplots(rows * len(names), columns, figsize=(WIDTH, height))
    for i, scene in enumerate(names):
        group = panels[i * rows : (i + 1) * rows].ravel()
        show(group[0], tonemap(metrics.ref(scene, "PT"), exposure(scene))[::4, ::4])
        group[0].set_xlabel(SCENES[scene], fontsize=6.8, labelpad=1.5)
        for axes, method in zip(group[1:], methods):
            if exists(scene, method):
                deviation = relative_deviation(scene, method)
                style = dict(cmap=DIVERGING, vmin=-0.3, vmax=0.3, interpolation="nearest")
                mapped = axes.imshow(deviation, **style)
                label = f"{ALL_LABELS[method]}  {results.get(scene, method, 'ratio'):.3f}"
                axes.set_xlabel(label, fontsize=6.8, labelpad=1.5)
    for axes in panels.ravel():
        hide_axes(axes)
        axes.set_visible(bool(axes.images))
    margins = dict(left=0.002, right=0.998, top=0.998, bottom=0.44 / height)
    figure.subplots_adjust(**margins, wspace=0.03, hspace=0.24)
    area = figure.add_axes([0.3, 0.2 / height, 0.4, 0.05 / height])
    ticks = [-0.3, -0.15, 0, 0.15, 0.3]
    bar = figure.colorbar(mapped, cax=area, orientation="horizontal", ticks=ticks)
    bar.ax.set_xticklabels(["$-30$%", "$-15$%", "0", "15%", "30%"])
    bar.ax.tick_params(labelsize=7, length=2)
    bar.outline.set_linewidth(0.4)
    save(figure, "f_bias")


def stages():
    """Effect of temporal and spatial reuse."""
    names = ["kitchen", "veach-ajar", "bathroom2"]
    variants = {
        "init": "Candidates only",
        "temporal": "Temporal",
        "spatial": "Spatial",
        "both": "Temporal and spatial",
        "REF": "Reference",
    }
    size = (256, 176)
    visible_rows = 590
    height = (WIDTH / 6.55 * 0.6875 + 0.17) * len(names)
    ratios = {"width_ratios": [1.55] + [1] * 5}
    figure, panels = plt.subplots(len(names), 6, figsize=(WIDTH, height), gridspec_kw=ratios)
    for row, scene in zip(panels, names):
        x, y = CROPS[scene]
        reference = metrics.ref(scene, "PT")
        top = int(np.clip(y + size[1] / 2 - visible_rows / 2, 0, 720 - visible_rows))
        show(row[0], tonemap(reference, exposure(scene))[top : top + visible_rows], aspect="auto")
        add_frame(row[0], (x, y - top), size)
        row[0].set_xlabel(SCENES[scene], fontsize=7, labelpad=1.5)
        for axes, (variant, title) in zip(row[1:], variants.items()):
            image, label = reference, "16,000 spp"
            if variant != "REF":
                paths = sorted((EXTRA / "stages" / scene).glob(variant + "_0?.A.*"))
                frames = [np.nan_to_num(load(path)) for path in paths]
                pixel_area = metrics.ref(scene, "GATHER")
                error = float(np.mean([relmse(frame, pixel_area) for frame in frames]))
                image, label = frames[0], "relMSE " + number(error)
            show(axes, crop(tonemap(image, exposure(scene)), (x, y), size), interpolation="nearest")
            axes.set_xlabel(label, fontsize=7, labelpad=1.5)
            if scene == names[0]:
                axes.set_title(title, fontsize=7.5, pad=2.5)
    figure.subplots_adjust(left=0.002, right=0.998, top=0.955, bottom=0.045, wspace=0.03, hspace=0.18)
    save(figure, "f_stages")


def frame_number(path):
    return int(path.name.split("_f")[1][:4])


def seq():
    """Error of single frames after an empty history."""
    names = ["kitchen", "staircase", "veach-ajar"]
    figure, panels = plt.subplots(1, 3, figsize=(WIDTH, 1.95))
    for axes, scene in zip(panels, names):
        for method, color, line in CURVES:
            pattern = method + "_f????.A.output.0.exr"
            paths = sorted((EXTRA / "seq" / scene).glob(pattern))
            longer = sorted((EXTRA / "longseq" / scene).glob(pattern))
            paths += [path for path in longer if frame_number(path) > 64]
            if paths:
                reference = metrics.ref(scene, method)
                errors = [relmse(metrics.frame(path, method), reference) for path in paths]
                label = ALL_LABELS[method]
                axes.plot(list(map(frame_number, paths)), errors, line, color=color, lw=1.35, label=label)
        axes.set_xscale("log", base=2)
        axes.set_yscale("log")
        add_grid(axes, which="major")
        axes.set_title(SCENES[scene], fontsize=8, pad=3)
        axes.set_xlabel("frames since the history was empty", fontsize=7.5, labelpad=1)
        axes.set_xticks([1, 4, 16, 64, 256, 1024], ["1", "4", "16", "64", "256", "1024"])
    panels[0].set_ylabel("relMSE of a single frame", fontsize=7.5)
    handles, labels = panels[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper center", handlelength=1.6, **COMPACT_LEGEND)
    figure.tight_layout(pad=0.3, rect=(0, 0, 1, 0.91))
    save(figure, "f_seq")


def conv():
    """Error of the running average."""
    stored = json.loads((run.ROOT / "results/conv/conv.json").read_text())
    names = [scene for scene in ("coffee", "kitchen", "staircase", "living-room") if scene in stored]
    figure, panels = plt.subplots(2, len(names), figsize=(WIDTH, 3.35), sharex=True, squeeze=False)
    for row, curves, legend_top in zip(panels, (CURVES, BASIS_CURVES), (1.0, 0.515)):
        for axes, scene in zip(row, names):
            for method, color, line in curves:
                if method in stored[scene]:
                    measured = {int(frames): v["relmse"] for frames, v in stored[scene][method].items()}
                    x, y = zip(*sorted(measured.items()))
                    axes.plot(x, y, line, color=color, lw=1.2, label=ALL_LABELS[method])
            ideal = np.array([4, 4096.0])
            axes.plot(ideal, stored[scene]["PT"]["1"]["relmse"] / ideal, ":", color="#aaaaaa", lw=1)
            axes.set_xscale("log", base=2)
            axes.set_yscale("log")
            add_grid(axes)
            axes.set_xticks([1, 16, 256, 4096], ["1", "16", "256", "4096"])
        row[0].set_ylabel("relMSE", fontsize=7.5)
        legends = [axes.get_legend_handles_labels() for axes in row]
        handles, labels = max(legends, key=lambda legend: len(legend[1]))
        style = dict(loc="upper center", bbox_to_anchor=(0.5, legend_top), handlelength=1.6)
        figure.legend(handles, labels, **style, **COMPACT_LEGEND)
    for axes, scene in zip(panels[0], names):
        axes.set_title(SCENES[scene], fontsize=8, pad=3)
    for axes in panels[1]:
        axes.set_xlabel("accumulated frames", fontsize=7.5, labelpad=1)
    figure.subplots_adjust(left=0.062, right=0.997, top=0.905, bottom=0.088, wspace=0.2, hspace=0.33)
    save(figure, "f_conv")


def history_limit(scene):
    """Error and temporal correlation of direct illumination for every history limit."""
    reference = load(run.ROOT / f"results/ref/{scene}/ref_DI.A.output.0.exr")
    limits, errors, correlations = [], [], []
    for limit in (1, 2, 5, 10, 20, 50, 100, 250):
        paths = sorted((EXTRA / "cap" / scene).glob(f"h{limit:03d}_0?.A.*"))
        if not paths:
            continue
        frames = [finite(load(path)) for path in paths]
        deviations = [metrics.relative_error(frame, reference) for frame in frames]
        limits.append(limit)
        errors.append(np.mean([relmse(frame, reference) for frame in frames]))
        correlations.append(metrics.frame_correlation([d - d.mean() for d in deviations]))
    return limits, errors, correlations


def params():
    """Influence of the history limit and of the number of spatial neighbors."""
    figure, panels = plt.subplots(1, 4, figsize=(WIDTH, 1.75))
    counts = [1, 2, 3, 5, 8]
    for scene, color, marker in (("kitchen", BLUE, "o"), ("bistro", ORANGE, "s"), ("staircase", GREEN, "^")):
        style = dict(color=color, marker=marker, ms=3.5, lw=1.2)
        limits, errors, correlations = history_limit(scene)
        panels[0].plot(limits, errors, label=SCENES[scene], **style)
        panels[1].plot(limits, correlations, **style)
        folder = EXTRA / "neighbors" / scene
        if not folder.exists():
            continue
        reference = metrics.ref(scene, "GATHER")
        for radius, line in ((10, ":"), (30, "-"), (60, "--")):
            errors = []
            for count in counts:
                paths = sorted(folder.glob(f"n{count}_r{radius}_0?.A.*"))
                errors.append(np.mean([relmse(load(path), reference) for path in paths]))
            panels[2].plot(counts, errors, line, color=color, marker=marker, ms=3, lw=1.1)
        times = [metrics.gpu(folder, f"n{count}_r30")[0] for count in counts]
        panels[3].plot(counts, times, **style)
    for axes, title in zip(panels, ("relMSE", "temporal correlation", "relMSE", "time (ms)")):
        axes.set_title(title, fontsize=8, pad=3)
        add_grid(axes)
    for axes in panels[:2]:
        axes.set_xscale("log")
        axes.set_xlabel("limit $c_{\\max}$", fontsize=7.5, labelpad=1)
    for axes in panels[2:]:
        axes.set_xlabel("spatial neighbors", fontsize=7.5, labelpad=1)
    for axes, ticks in ((panels[0], [0.02, 0.05, 0.1]), (panels[2], [0.05, 0.07, 0.1])):
        axes.set_yscale("log")
        axes.yaxis.set_minor_formatter(plt.NullFormatter())
        axes.set_yticks(ticks, [str(tick) for tick in ticks])
    handles, labels = panels[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper center", ncol=3, frameon=False, fontsize=7.5)
    figure.tight_layout(pad=0.3, rect=(0, 0, 1, 0.89))
    save(figure, "f_params")


def heat():
    """Error of path tracing divided by that of every method, per frame and per unit of time."""
    methods = [method for method in [*GLOBAL, *BASIS_LABELS] if method != "PT"]
    table = lambda key, names: np.array([[results.get(s, m, key) for m in names] for s in results.scenes])
    per_frame = np.log2(table("still", ["PT"]) / table("still", methods))
    per_time = per_frame + np.log2(table("ms", ["PT"]) / table("ms", methods))
    colors = DIVERGING.reversed()
    colors.set_bad(GRID)
    figure, panels = plt.subplots(1, 2, figsize=(WIDTH, 2.9), sharey=True)
    titles = ("Error reduction per frame", "Error reduction per unit of time")
    for axes, values, title in zip(panels, (per_frame, per_time), titles):
        axes.imshow(np.ma.masked_invalid(values), cmap=colors, vmin=-6, vmax=6, aspect="auto")
        style = dict(rotation=60, ha="right", rotation_mode="anchor", fontsize=6.8)
        axes.set_xticks(range(len(methods)), [ALL_LABELS[method] for method in methods], **style)
        axes.set_yticks(range(len(results.scenes)), [SCENES[s] for s in results.scenes], fontsize=6.8)
        axes.set_title(title, fontsize=8, pad=3)
        axes.tick_params(length=0)
        for spine in axes.spines.values():
            spine.set_visible(False)
        for (i, j), value in np.ndenumerate(values):
            if np.isfinite(value):
                factor = 2**value
                text = f"{factor:.0f}" if factor >= 9.5 else f"{factor:.1f}"
                color = "white" if abs(value) > 4 else "#222222"
                axes.text(j, i, text, ha="center", va="center", fontsize=5.2, color=color)
    figure.tight_layout(pad=0.3)
    save(figure, "f_heat")


def autocorrelation(error, distances):
    """Mean of the horizontal and the vertical autocorrelation."""
    spectrum = np.abs(np.fft.fft2(error)) ** 2
    values = np.fft.ifft2(spectrum).real
    return [(values[0, k] + values[k, 0]) / 2 / values[0, 0] for k in distances]


def corrfig():
    """Enlarged error of one frame, and its autocorrelation."""
    scene = "staircase"
    methods = ["PT", "GI", "GRPT", "SPLATB", "BDPT", "FGPLUS", "GDPT", "CV"]
    colors = {method: color for method, color, _ in CURVES} | {"CV": "#c9a200"}
    columns, height = 4, 1.72
    x, y, rows = 700, 300, 70
    width = int(rows * 0.645 / columns * WIDTH / (0.4 * height))
    distances = range(1, 13)
    figure = plt.figure(figsize=(WIDTH, height))
    plot = figure.add_axes([0.70, 0.2, 0.295, 0.7])
    for i, method in enumerate(methods):
        reference = metrics.ref(scene, method) @ LUMINANCE
        error = (single_frame(scene, method) @ LUMINANCE - reference) / (reference + 0.01)
        left, bottom = i % columns * (0.655 / columns) + 0.002, (1 - i // columns) * 0.5 + 0.095
        axes = figure.add_axes([left, bottom, 0.645 / columns, 0.4])
        region = np.clip(error[y : y + rows, x : x + width], -1, 1)
        show(axes, region, cmap=DIVERGING, vmin=-1, vmax=1, interpolation="nearest", aspect="auto")
        axes.set_xlabel(ALL_LABELS[method], fontsize=7, labelpad=1.5)
        error = metrics.clip_outliers(error)
        values = autocorrelation(error - metrics.uniform_filter(error, 65), distances)
        plot.plot(distances, values, color=colors[method], lw=1.2, label=ALL_LABELS[method])
    plot.set_yscale("symlog", linthresh=0.01)
    plot.set_ylim(-0.004, 6)
    plot.set_yticks([0, 0.01, 0.1, 1], ["0", "0.01", "0.1", "1"])
    add_grid(plot)
    plot.tick_params(labelsize=6.5, pad=1.5)
    plot.set_title("autocorrelation of the error", fontsize=7.5, pad=2)
    plot.set_xlabel("distance (pixels)", fontsize=7, labelpad=1)
    style = dict(handlelength=1.2, columnspacing=0.8, labelspacing=0.2)
    plot.legend(fontsize=5.8, frameon=False, ncol=2, loc="upper right", **style)
    save(figure, "f_corr")


def psms():
    """Single frames and averages of the caustics."""
    exposures = dict(slabs=0.35, slab_plane=1.3, plane=1.8)
    reference_samples = dict(slabs="140,000", slab_plane="220,000", plane="130,000")
    titles = (
        "Path tracing, one frame",
        "Manifold sampling, no reuse",
        "PSMS-ReSTIR",
        "PSMS-ReSTIR, average",
        "Path tracing, average",
    )
    height = WIDTH / 5 * 0.5625 * 3 + 0.17 * 3 + 0.1
    figure, panels = plt.subplots(3, 5, figsize=(WIDTH, height))
    for i, (row, scene) in enumerate(zip(panels, exposures)):
        folder = run.ROOT / "results/psms" / scene
        frame = lambda method: finite(load(folder / f"{method}_c00064.A.output.0.exr"))
        average = lambda method: finite(load(sorted(folder.glob(method + "_c?????.B.*"))[-1]))
        reuse, no_reuse = average("PSMS"), average("PSMS_NR")
        reference = finite(load(folder / "ref.A.output.0.exr"))
        images = [frame("PT"), frame("PSMS_NR"), frame("PSMS"), reuse, reference]
        # the error of single frames refers to the average of the other variant
        errors = [relmse(image, other) for image, other in zip(images, (reuse, reuse, no_reuse))]
        labels = ["relMSE " + number(error) for error in errors]
        labels += [CAUSTICS_SCENES[scene], reference_samples[scene] + " spp"]
        for axes, image, label, title in zip(row, images, labels, titles):
            show(axes, tonemap(image, exposures[scene])[::2, ::2])
            axes.set_xlabel(label, fontsize=6.8, labelpad=1.5)
            if i == 0:
                axes.set_title(title, fontsize=7, pad=2.5)
    figure.subplots_adjust(left=0.002, right=0.998, top=0.955, bottom=0.045, wspace=0.02, hspace=0.15)
    save(figure, "f_psms")


def direct():
    """Methods for direct illumination: single frames and long averages."""
    corners = {"bistro": (560, 330), "staircase": (300, 480), "bathroom2": (180, 300)}
    size = (192, 150)
    columns = [(method, "frame") for method in ("PT_DI", "RTXDI", "RTXDIU", "AREA")]
    columns += [("RTXDI", "average"), ("RTXDIU", "average"), ("REF", "")]
    height = (WIDTH / len(columns) * size[1] / size[0] + 0.15) * len(corners) + 0.14
    figure, panels = plt.subplots(len(corners), len(columns), figsize=(WIDTH, height))
    for i, (row, (scene, corner)) in enumerate(zip(panels, corners.items())):
        for axes, (method, kind) in zip(row, columns):
            if method == "REF":
                image = load(run.ROOT / f"results/ref/{scene}/ref_DI.A.output.0.exr")
                title, label = "Reference", SCENES[scene]
            elif kind == "average":
                image = np.nan_to_num(long_average(scene, method))
                title = ALL_LABELS[method] + ", average"
                label = f"ratio {results.get(scene, method, 'ratio'):.3f}"
            else:
                image = single_frame(scene, method)
                title = ALL_LABELS[method]
                label = "relMSE " + number(results.get(scene, method, "still"))
            show(axes, crop(tonemap(image, exposure(scene)), corner, size), interpolation="nearest")
            axes.set_xlabel(label, fontsize=6.8, labelpad=1.5)
            if i == 0:
                axes.set_title(title, fontsize=7.5, pad=2.5)
    margins = dict(left=0.002, right=0.998, top=1 - 0.14 / height, bottom=0.13 / height)
    figure.subplots_adjust(**margins, wspace=0.025, hspace=0.13)
    save(figure, "f_direct")


def causes():
    """Causes of systematic deviations: pairs of a correct and a deviating average."""
    reference = "ref_GI.A.output.0.exr"
    # title, exposure, (x, y, width, height), then label and file of both images
    pairs = [
        (
            ("Emitter inside glass", 1.0, (470, 190, 220, 150)),
            ("enabled", f"ref/lamp/{reference}"),
            ("ignored", f"ref_nolights/lamp/{reference}"),
        ),
        (
            ("Perfect mirror", 1.0, (0, 0, 380, 259)),
            ("supported", f"refaa/bathroom2/{reference}"),
            ("unsupported", f"refrs/bathroom2/{reference}"),
        ),
        (
            ("Environment map, GI", 2.5, (0, 0, 1056, 720)),
            ("reference", f"ref/classroom/{reference}"),
            ("GI", "main/classroom/GI_long.B.output.0.exr"),
        ),
        (
            ("Environment map, BDPT", 2.5, (0, 0, 1056, 720)),
            ("reference", f"ref/classroom/{reference}"),
            ("BDPT", "main/classroom/BDPT_long.B.output.0.exr"),
        ),
        (
            ("Reuse in PT-E", 1.6, (380, 200, 660, 450)),
            ("without reuse", "pteabl/kitchen/noreuse.A.output.0.exr"),
            ("with reuse", "pteabl/kitchen/default.A.output.0.exr"),
        ),
    ]
    figure, panels = plt.subplots(2, 5, figsize=(WIDTH, WIDTH / 5 * 0.6818 * 2 + 0.36))
    for column, letter, ((title, scale, region), *images) in zip(panels.T, "abcde", pairs):
        for axes, (label, file) in zip(column, images):
            image = tonemap(finite(load(run.ROOT / "results" / file)), scale)
            show(axes, crop(image, region[:2], region[2:]), aspect="auto", interpolation="antialiased")
            style = dict(va="top", color="white", fontsize=7, path_effects=OUTLINE)
            axes.text(0.025, 0.96, label, transform=axes.transAxes, **style)
        column[0].set_title(f"({letter}) {title}", fontsize=7.3, pad=3)
    figure.subplots_adjust(left=0.002, right=0.998, top=0.925, bottom=0.005, wspace=0.025, hspace=0.03)
    save(figure, "f_causes")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        globals()[name]()
        print(name)
