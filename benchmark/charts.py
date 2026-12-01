"""Gráficas de la slide 7 (Gabriel).

    python -m benchmark.charts

Lee benchmark/results/bench.csv (python -m benchmark.bench; formato largo
de Felipe) y escribe, en la misma carpeta:

    slide7_queries.png      búsqueda, autocompletar y rango, log-log
    slide7_breakeven.png    consultas que pagan cada índice
"""

import csv
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from benchmark.bench import BENCH_PATH as RESULTS_PATH  # noqa: E402

OUT_DIR = os.path.dirname(RESULTS_PATH)

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
COLORS = {
    "HashTable": "#2a78d6",
    "Trie": "#2a78d6",
    "AVL": "#2a78d6",
    "linear": "#1baf7a",
    "heap": "#2a78d6",
    "sort_all": "#eb6834",
}
LABELS = {
    "HashTable": "Hash table",
    "Trie": "Trie",
    "AVL": "AVL",
    "linear": "Recorrido lineal",
    "heap": "Min-heap de tamaño K",
    "sort_all": "Ordenar todo",
}


def load(path=RESULTS_PATH):
    with open(path, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["n"] = int(row["n"])
        row["value"] = float(row["value"])
        row["estimated"] = row["estimated"] == "1"
    return rows


def series(rows, case, structure, metric):
    found = [
        row for row in rows
        if row["case"] == case and row["structure"] == structure and row["metric"] == metric
    ]
    found.sort(key=lambda row: row["n"])
    return found


def style_axes(ax, title, ylabel, log_y=True):
    ax.set_facecolor(SURFACE)
    ax.set_xscale("log")
    if log_y:
        ax.set_yscale("log")
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=10, fontweight="semibold")
    ax.set_xlabel("Registros (n)", color=TEXT_2, fontsize=9)
    ax.set_ylabel(ylabel, color=TEXT_2, fontsize=9)
    ax.grid(True, which="major", color=GRID, linewidth=0.8)
    ax.tick_params(colors=TEXT_2, labelsize=8, length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)


def plot_series(ax, pts, key, scale=1.0):
    if not pts:
        return
    color = COLORS[key]
    ax.plot(
        [p["n"] for p in pts],
        [p["value"] * scale for p in pts],
        color=color,
        linewidth=2,
        marker="o",
        markersize=6,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
        label=LABELS[key],
        zorder=3,
    )


def footer(fig, rows):
    source = rows[0]["source"] if rows else ""
    fig.text(
        0.01, 0.01,
        "Fuente: %s · mejor de 5 repeticiones · SEED = 26 · eje log-log" % source,
        fontsize=7.5, color=TEXT_2,
    )


def slide_queries(rows):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), facecolor=SURFACE)
    panels = (
        (axes[0], "Búsqueda exacta por CP", "exact", ("HashTable", "linear")),
        (axes[1], "Autocompletar colonia", "autocomplete", ("Trie", "linear")),
        (axes[2], "Rango de 300 CP", "range", ("AVL", "linear")),
    )
    for ax, title, case, keys in panels:
        style_axes(ax, title, "Milisegundos por consulta")
        for key in keys:
            plot_series(ax, series(rows, case, key, "query_s"), key, scale=1000)
        ax.margins(x=0.18)
        ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT_2)
    fig.suptitle(
        "La consulta indexada se queda casi plana; el recorrido lineal crece con n",
        x=0.01, ha="left", fontsize=13, color=TEXT, fontweight="bold",
    )
    footer(fig, rows)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    path = os.path.join(OUT_DIR, "slide7_queries.png")
    fig.savefig(path, dpi=180, facecolor=SURFACE)
    plt.close(fig)
    return path


def slide_breakeven(rows):
    fig, ax = plt.subplots(figsize=(8.2, 4.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    wanted = (
        ("exact", "HashTable", "Hash (CP)"),
        ("autocomplete", "Trie", "Trie (colonia)"),
        ("range", "AVL", "AVL (rango)"),
    )
    labels = []
    values = []
    colors = ["#2a78d6", "#1baf7a", "#eb6834"]
    # El número que se presenta es el del catálogo completo (n más grande).
    for case, structure, label in wanted:
        pts = series(rows, case, structure, "break_even_queries")
        if not pts:
            continue
        labels.append(label)
        values.append(pts[-1]["value"])
    if not labels:
        plt.close(fig)
        return None
    positions = list(range(len(labels)))
    ax.bar(positions, values, color=colors[:len(labels)], width=0.62, zorder=3)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, color=TEXT_2)
    ax.set_ylabel("Consultas para pagar la construcción", color=TEXT_2, fontsize=9)
    ax.set_title(
        "Punto de equilibrio en el catálogo completo",
        loc="left", fontsize=12, color=TEXT, pad=10, fontweight="semibold",
    )
    ax.tick_params(colors=TEXT_2, labelsize=9, length=0)
    ax.grid(True, axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    i = 0
    while i < len(values):
        ax.annotate("%.0f" % values[i], (positions[i], values[i]),
                    textcoords="offset points", xytext=(0, 6), ha="center",
                    color=TEXT, fontsize=10)
        i += 1
    source = rows[0]["source"] if rows else ""
    fig.text(
        0.01, 0.01,
        "Fuente: %s · catálogo completo · construcción / (lineal − índice) por consulta" % source,
        fontsize=7.5, color=TEXT_2,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    path = os.path.join(OUT_DIR, "slide7_breakeven.png")
    fig.savefig(path, dpi=180, facecolor=SURFACE)
    plt.close(fig)
    return path


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = load()
    for path in (slide_queries(rows), slide_breakeven(rows)):
        if path:
            print(os.path.relpath(path))


if __name__ == "__main__":
    main()
