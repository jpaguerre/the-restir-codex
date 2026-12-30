"""Appearance of the figures."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import run
from matplotlib.colors import LinearSegmentedColormap

BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00a07f"
DARK_BLUE, DARK_ORANGE, VIOLET = "#0b4fa8", "#a83c06", "#7b4fc9"
GRAY, LIGHT_GRAY, GRID = "#666666", "#8a8a8a", "#dddddd"
DIVERGING = LinearSegmentedColormap.from_list(
    "diverging", [DARK_BLUE, BLUE, "#a9cdf5", "#f4f4f4", "#fbc3a4", ORANGE, DARK_ORANGE]
)
OUTLINE = [patheffects.withStroke(linewidth=1.6, foreground="black")]  # for white text on images
WIDTH = 6.85  # text width in inches
COMPACT_LEGEND = dict(ncol=9, frameon=False, fontsize=7.2, columnspacing=1.1, handletextpad=0.4)

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman"],
        "mathtext.fontset": "stix",
        "font.size": 9,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
    }
)


def save(figure, name):
    figure.savefig(run.ROOT / f"output/figures/{name}.pdf", dpi=300)
    figure.savefig(run.ROOT / f"results/diag/{name}.png", dpi=130)
    plt.close(figure)


def hide_axes(axes):
    axes.set_xticks([])
    axes.set_yticks([])
    for spine in axes.spines.values():
        spine.set_visible(False)


def show(axes, pixels, **options):
    """Show an image without axes."""
    axes.imshow(pixels, **options)
    hide_axes(axes)


def set_ticks(axis, values, labels=None):
    """Replace the ticks of one axis (axes.xaxis or axes.yaxis)."""
    axis.set_major_locator(plt.FixedLocator(values))
    axis.set_major_formatter(plt.FixedFormatter([str(label) for label in labels or values]))
    axis.set_minor_formatter(plt.NullFormatter())
