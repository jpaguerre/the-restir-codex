"""Tables of the brightness ratio and of the excluded pixels, from results/reval -> output. usage: revtab.py"""

import json
import run
from img import geometric_mean
from latex import MIDRULE, bold, number, row, write_table
from names import AREA_LIGHT_SCENES, BASIS_LABELS, DIRECT, ENVIRONMENT_SCENES, LABELS

SHORT_NAMES = {
    "coffee": "Coffee",
    "kitchen": "Kitchen",
    "veach-ajar": "Veach",
    "bathroom": "Bath",
    "bathroom2": "Bath 2",
    "bedroom": "Bedroom",
    "bistro": "Bistro",
    "glass-of-water": "Glass",
    "lamp": "Lamp",
    "staircase": "Stairc.",
    "staircase2": "Stairc. 2",
    "living-room": "Living",
    "classroom": "Class",
    "dining-room": "Dining",
}
METHODS = {**LABELS, **BASIS_LABELS}
stored = {scene: json.loads((run.ROOT / f"results/reval/{scene}.json").read_text()) for scene in SHORT_NAMES}


def method_rows(cells):
    """One row for every method, with rules between the three groups."""
    rows = []
    for method, label in METHODS.items():
        if method in ("PT", "GATHER"):
            rows.append(MIDRULE)
        rows.append(row(label, *cells(method)))
    return rows


def ratio(scene, method):
    is_dark = scene == "veach-ajar" and method in DIRECT  # almost no direct light
    if method not in stored[scene] or is_dark:
        return "--"
    value = stored[scene][method]["ratio"]
    if value > 10:
        return "div."
    return bold(f"{value:.2f}") if abs(value - 1) > 0.1 else f"{value:.2f}"


def write_ratio_table():
    caption = (
        "Mean value of the long-run average of a static view divided by that of the reference for each "
        r"scene. Values that deviate from one by more than 10\% are set in bold. The averages comprise up "
        "to 2{,}000 frames and fewer for programs that reached the time limit; div., the average is "
        "dominated by diverging pixels. The last three scenes are illuminated by an environment map. A dash "
        "denotes a combination that is not supported, or direct illumination in the scene Veach, ajar, "
        "which receives almost no direct light"
    )
    rows = method_rows(lambda method: [ratio(scene, method) for scene in SHORT_NAMES])
    head = row("Method", *SHORT_NAMES.values())
    columns = r"l*{%d}{r}@{\hspace{9pt}}%s" % (len(AREA_LIGHT_SCENES), "r" * len(ENVIRONMENT_SCENES))
    write_table("tab_ratio", caption, "tab:ratio", head, columns, rows, font="{7.2}{9}", gap="3.4pt")


def trimmed_means(method):
    """Geometric means for static frames (s) and motion (m), for the three shares of excluded pixels."""
    entries = [stored[scene][method] for scene in AREA_LIGHT_SCENES if method in stored[scene]]
    return [number(geometric_mean([entry[key][k] for entry in entries])) for key in "sm" for k in range(3)]


def write_trim_table():
    caption = (
        "Influence of the exclusion of the largest errors on the relMSE of single frames. The columns state "
        r"the percentage of the pixels that is excluded; 0.1\% corresponds to the article. Geometric means "
        "over the eleven scenes with area light sources, computed from two frames for each scene"
    )
    head = (
        r"& \multicolumn{3}{c}{Static} & \multicolumn{3}{c}{Camera motion} \\"
        "\n\\cmidrule(lr){2-4}\\cmidrule(l){5-7}\n" + row("Method", *[r"0.1\%", r"0.01\%", r"0\%"] * 2)
    )
    rows = method_rows(trimmed_means)
    style = dict(font="{7.4}{9.2}", gap="8pt")
    write_table("tab_trim", caption, "tab:trim", head, "l" + "r" * 6, rows, **style)


if __name__ == "__main__":
    write_ratio_table()
    write_trim_table()
