"""Gráficas del pilar de Román para la slide 3 y el reporte.

Uso (después de python -m benchmark.roman_bench):
    python -m benchmark.roman_charts

Lee benchmark/results/roman.csv y escribe en benchmark/results/:
    slide3_search.png   búsqueda exacta, autocompletar y fuzzy contra su línea base (log-log)
    slide3_build.png    tiempo y memoria de armar hash, trie y AVL (log-log)
"""

import csv
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from benchmark.roman_bench import RESULTS_PATH  # noqa: E402

OUT_DIR = os.path.dirname(RESULTS_PATH)

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
COLORS = {
    "hash": "#2a78d6",         # azul
    "trie": "#2a78d6",
    "trie_pruned": "#2a78d6",
    "avl": "#1baf7a",          # aqua
    "linear": "#eb6834",       # naranja: la línea base
}
LABELS = {
    "hash": "Tabla hash",
    "avl": "AVL",
    "trie": "Trie",
    "trie_pruned": "Trie podado",
    "linear": "Recorrer todo",
}


def load(path=RESULTS_PATH):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["n"] = int(r["n"])
        r["value"] = float(r["value"])
    return rows


def series(rows, case, structure, metric):
    points = sorted((r["n"], r["value"]) for r in rows
                    if r["case"] == case and r["structure"] == structure and r["metric"] == metric)
    return [p[0] for p in points], [p[1] for p in points]


def style(ax, title, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title(title, color=TEXT, fontsize=11, loc="left")
    ax.set_xlabel("n (registros)", color=TEXT_2)
    ax.set_ylabel(ylabel, color=TEXT_2)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.tick_params(colors=TEXT_2)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)


def plot_panel(ax, rows, case, structures, metric, title, ylabel, linear_label=None):
    for s in structures:
        xs, ys = series(rows, case, s, metric)
        if xs:
            ys = [y * 1000 for y in ys] if metric.endswith("_s") else ys
            label = linear_label if (s == "linear" and linear_label) else LABELS[s]
            ax.plot(xs, ys, marker="o", markersize=4, linewidth=1.8,
                    color=COLORS[s], label=label,
                    linestyle="--" if s == "linear" else "-")
    style(ax, title, ylabel)
    ax.legend(frameon=False, labelcolor=TEXT_2, fontsize=8)


def chart_search(rows):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), facecolor=SURFACE)
    plot_panel(axes[0], rows, "exact_search", ("hash", "avl", "linear"), "query_s",
               "Búsqueda exacta por CP", "ms por consulta")
    plot_panel(axes[1], rows, "autocomplete", ("trie", "linear"), "query_s",
               "Autocompletar (prefijo de 3 letras, k = 10)", "ms por consulta",
               linear_label="Recorrido con corte en k")
    plot_panel(axes[2], rows, "fuzzy_d1", ("trie_pruned", "linear"), "query_s",
               "Fuzzy, tolerancia 1", "ms por consulta")
    fig.tight_layout()
    path = os.path.join(OUT_DIR, "slide3_search.png")
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return path


def chart_build(rows):
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4), facecolor=SURFACE)
    plot_panel(axes[0], rows, "build", ("hash", "trie"), "build_s",
               "Tiempo de construcción", "ms")
    for s in ("hash", "trie"):
        xs, ys = series(rows, "build", s, "peak_bytes")
        axes[1].plot(xs, [y / 1e6 for y in ys], marker="o", markersize=4, linewidth=1.8,
                     color=COLORS[s], label=LABELS[s])
    style(axes[1], "Memoria pico al construir", "MB")
    axes[1].legend(frameon=False, labelcolor=TEXT_2, fontsize=8)
    fig.tight_layout()
    path = os.path.join(OUT_DIR, "slide3_build.png")
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return path


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = load()
    for path in (chart_search(rows), chart_build(rows)):
        print("Escrito en %s" % path)


if __name__ == "__main__":
    main()
