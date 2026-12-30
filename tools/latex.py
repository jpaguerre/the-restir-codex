"""Writes the tables of the article."""

import numpy as np, run

MIDRULE = r"\midrule"


def number(value):
    """Three significant digits, or a dash for missing data."""
    if not np.isfinite(value):
        return "--"
    digits = 3 if value < 1 else 2 if value < 10 else 1 if value < 100 else 0
    return f"{value:.{digits}f}"


def bold(text):
    return r"\textbf{%s}" % text


def mark_lowest(values, form=number):
    """Format the values and set the lowest in bold."""
    lowest = np.nanmin(values) if np.isfinite(values).any() else None
    return [bold(form(value)) if value == lowest else form(value) for value in values]


def row(*cells):
    return " & ".join(cells) + r" \\"


def write_table(name, caption, label, head, columns, rows, font="{7.6}{9.4}", gap="2.6pt", wide=True):
    """font: size and line distance; gap: half of the distance between columns; wide: both text columns."""
    environment = "table*" if wide else "table"
    lines = [
        r"\begin{%s}[t]" % environment,
        r"\centering",
        r"\caption{%s}" % caption,
        r"\label{%s}" % label,
        r"\fontsize%s\selectfont" % font,
        r"\setlength{\tabcolsep}{%s}" % gap,
        r"\begin{tabular}{@{}%s@{}}" % columns,
        r"\toprule",
        head,
        MIDRULE,
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{%s}" % environment,
    ]
    path = run.ROOT / "output" / f"{name}.tex"
    path.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
