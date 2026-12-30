"""Table of single frames, summary table and figure of the cost -> output. usage: report.py"""

import numpy as np, results
from latex import MIDRULE, mark_lowest, number, row, write_table
from names import DIRECT, ENVIRONMENT_SCENES, GLOBAL, LABELS, SCENES

GROUP_HEAD = r"""& \multicolumn{4}{c}{Direct illumination} & \multicolumn{11}{c}{Global illumination} \\
\cmidrule(r){2-5}\cmidrule(l){6-16}
"""

# (x, y, alignment) of the labels in the figure relative to the marker, in points
RIGHT = (6, -3, "left")
LEFT = (-6, -3, "right")
LABEL_POSITIONS = {
    "still": {
        "GI": (6, -2, "left"),
        "FG": (-6, -4, "right"),
        "COND": (6, -2, "left"),
        "PTE": (6, -2, "left"),
        "FGPLUS": (6, 1, "left"),
        "GRPT": LEFT,
        "SPLATB": (-2, -11, "right"),
        "BDPT": LEFT,
        "GDPT": LEFT,
    },
    "move": {
        "GI": (6, -2, "left"),
        "COND": (6, -2, "left"),
        "PTE": (6, -1, "left"),
        "FGPLUS": (-6, -7, "right"),
        "GRPT": LEFT,
        "BDPT": LEFT,
        "GDPT": (0, -12, "center"),
    },
}


def write_error_table(name, label, caption, key):
    """relMSE of every method (columns) in every scene (rows)."""
    rows = []
    for scene in results.scenes:
        if scene == ENVIRONMENT_SCENES[0]:
            rows.append(MIDRULE)
        cells = [
            cell
            for group in (DIRECT, GLOBAL)
            for cell in mark_lowest([results.get(scene, method, key) for method in group])
        ]
        rows.append(row(SCENES[scene], *cells))
    means = [number(results.mean(method, key)) for method in LABELS]
    rows += [MIDRULE, row("Geometric mean", *means)]
    head = GROUP_HEAD + row("Scene", *LABELS.values())
    columns = "l" + "r" * len(DIRECT) + r"@{\hspace{9pt}}" + "r" * len(GLOBAL)
    write_table(name, caption, label, head, columns, rows, font="{7.4}{9.2}", gap="2.9pt")


def write_static_table():
    caption = (
        "Relative mean squared error of single frames for a static camera, averaged over eight frames. "
        "The lowest value among the methods for direct illumination and among those for global illumination "
        "is set in bold. The scenes in the lower part are illuminated by an environment map. "
        "A dash denotes a combination that is not supported or did not complete"
    )
    write_error_table("tab_static", "tab:static", caption, "still")


def write_summary_table():
    caption = (
        "Summary over the scenes with area light sources. Time (ms) and error are geometric means; "
        r"the remaining columns are medians. $\rho_t$ and $\rho_s$, temporal and spatial correlation of the "
        "error; ratio, mean of the long-run average divided by that of the reference; deviation, median "
        r"absolute deviation of image blocks (\%)"
    )
    head = (
        r"& Time & \multicolumn{2}{c}{relMSE} & & & & Devi- \\"
        "\n\\cmidrule(lr){3-4}\n"
        r"Method & (ms) & static & motion & $\rho_t$ & $\rho_s$ & Ratio & ation \\"
    )
    rows = []
    for method in LABELS:
        if method == "PT":
            rows.append(MIDRULE)
        rows.append(
            row(
                LABELS[method],
                *[number(results.mean(method, key)) for key in ("ms", "still", "move")],
                f"{results.median(method, 'tcorr'):.2f}",
                f"{results.median(method, 'scorr'):.3f}",
                f"{results.median(method, 'ratio'):.3f}",
                f"{100 * results.median(method, 'bias'):.2f}",
            )
        )
    write_table("tab_summary", caption, "tab:summary", head, "l" + "r" * 7, rows, wide=False)


def cost_figure():
    """Error and execution time of every method."""
    from plots import BLUE, GRAY, GRID, ORANGE, plt, run, set_ticks

    reuse = [method for method in GLOBAL if method not in ("PT", "FG", "FGPLUS", "BDPT")]
    families = (
        ("Path tracing", ["PT"], GRAY, "s"),
        ("Reuse of camera paths", reuse, BLUE, "o"),
        ("Light subpaths or photons", ["FG", "FGPLUS", "BDPT"], ORANGE, "^"),
    )
    figure, panels = plt.subplots(1, 2, figsize=(6.85, 2.7))
    for axes, key, title in zip(panels, ("still", "move"), ("Static camera", "Camera motion")):
        point = lambda method: (results.mean(method, "ms"), results.mean(method, key))
        for label, methods, color, marker in families:
            x, y = zip(*map(point, methods))
            style = dict(s=30, c=color, marker=marker, edgecolors="white", linewidths=0.8, zorder=3)
            axes.scatter(x, y, label=label, **style)
        for method in GLOBAL:
            if np.isfinite(results.mean(method, key)):
                dx, dy, alignment = LABEL_POSITIONS[key].get(method, RIGHT)
                style = dict(textcoords="offset points", fontsize=7.8, color="#191919", ha=alignment)
                axes.annotate(LABELS[method], point(method), xytext=(dx, dy), **style)
        axes.set(xscale="log", yscale="log", xlim=(1.5, 60), ylim=(0.016, 2.2))
        set_ticks(axes.xaxis, [2, 5, 10, 20, 40])
        set_ticks(axes.yaxis, [0.02, 0.05, 0.1, 0.2, 0.5, 1, 2])
        axes.xaxis.set_minor_locator(plt.NullLocator())
        axes.yaxis.set_minor_locator(plt.NullLocator())
        axes.grid(True, which="major", lw=0.4, color=GRID, zorder=0)
        axes.set_xlabel("execution time (ms)")
        axes.set_title(title, fontsize=9, pad=4)
    panels[0].set_ylabel("relMSE")
    handles, labels = panels[0].get_legend_handles_labels()
    style = dict(loc="upper center", ncol=3, frameon=False, fontsize=8.5, handletextpad=0.3)
    figure.legend(handles, labels, **style)
    figure.tight_layout(rect=(0, 0, 1, 0.92))
    figure.savefig(run.ROOT / "output/figures/fig_cost.pdf")
    figure.savefig(results.MAIN / "fig_cost.png", dpi=130)


if __name__ == "__main__":
    write_static_table()
    write_summary_table()
    cost_figure()
