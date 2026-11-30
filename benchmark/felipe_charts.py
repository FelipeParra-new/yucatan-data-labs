"""Gráficas del pilar de Felipe para las slides 4 y 5 y el reporte.

Uso (después de python -m benchmark.felipe_bench):
    python -m benchmark.felipe_charts

Lee benchmark/results/felipe.csv y escribe en benchmark/results/:
    slide4_bst_vs_avl.png     altura, construcción y consulta de rango (log-log)
    slide5_sorts_top_k.png    tres sorts (datos revueltos) y Top-K (log-log)

Los puntos estimados (lo cuadrático que no se midió completo) van con
línea punteada y marcador hueco.
"""

import csv
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from benchmark.felipe_bench import RESULTS_PATH  # noqa: E402

OUT_DIR = os.path.dirname(RESULTS_PATH)

# Paleta categórica validada (orden fijo, nunca ciclado) y tinta de texto.
SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
COLORS = {
    "AVL": "#2a78d6",            # azul
    "BST": "#eb6834",            # naranja
    "linear": "#1baf7a",         # aqua
    "merge_sort": "#2a78d6",
    "insertion_sort": "#eb6834",
    "heap_sort": "#1baf7a",
    "python_sorted": "#8a8984",  # línea base en gris, no compite
    "heap": "#2a78d6",
    "sort_all": "#eb6834",
}
LABELS = {
    "AVL": "AVL",
    "BST": "BST",
    "linear": "Filtro lineal",
    "merge_sort": "Merge sort",
    "insertion_sort": "Insertion sort",
    "heap_sort": "Heap sort",
    "python_sorted": "sorted() de Python (referencia)",
    "heap": "Min-heap de tamaño K",
    "sort_all": "Ordenar todo",
}


def load(path=RESULTS_PATH):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["n"] = int(r["n"])
        r["value"] = float(r["value"])
        r["estimated"] = r["estimated"] == "1"
    return rows


def series(rows, case, structure, metric):
    pts = [r for r in rows if r["case"] == case and r["structure"] == structure and r["metric"] == metric]
    pts.sort(key=lambda r: r["n"])
    return pts


def style_axes(ax, title, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_xscale("log")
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


def plot_series(ax, pts, key, scale=1.0, label_end=True, label_dy=0):
    """Medido = línea sólida y marcador lleno; estimado = punteado y hueco."""
    if not pts:
        return
    color = COLORS[key]
    measured = [p for p in pts if not p["estimated"]]
    estimated = [p for p in pts if p["estimated"]]
    if measured:
        ax.plot([p["n"] for p in measured], [p["value"] * scale for p in measured],
                color=color, linewidth=2, marker="o", markersize=6,
                markeredgecolor=SURFACE, markeredgewidth=1.5, label=LABELS[key], zorder=3)
    if estimated:
        bridge = measured[-1:] + estimated
        ax.plot([p["n"] for p in bridge], [p["value"] * scale for p in bridge],
                color=color, linewidth=2, linestyle=(0, (3, 2)), zorder=2,
                label=None if measured else LABELS[key])
        ax.plot([p["n"] for p in estimated], [p["value"] * scale for p in estimated],
                linestyle="none", marker="o", markersize=7, markerfacecolor=SURFACE,
                markeredgecolor=color, markeredgewidth=2, zorder=3)
    if label_end:
        last = pts[-1]
        ax.annotate(LABELS[key].split(" (")[0], (last["n"], last["value"] * scale),
                    xytext=(7, label_dy), textcoords="offset points", va="center",
                    fontsize=8, color=TEXT_2)


def footer(fig, rows):
    source = rows[0]["source"] if rows else ""
    fig.text(0.01, 0.01,
             "Fuente de datos: %s · mediana de 5 repeticiones · línea punteada y marcador hueco = estimado"
             % source, fontsize=7.5, color=TEXT_2)


def slide4(rows):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), facecolor=SURFACE)
    ax_h, ax_b, ax_q = axes

    style_axes(ax_h, "Altura del árbol", "Niveles")
    for key in ("BST", "AVL"):
        plot_series(ax_h, series(rows, "range", key, "height"), key)

    style_axes(ax_b, "Tiempo de construcción", "Segundos")
    for key in ("BST", "AVL"):
        plot_series(ax_b, series(rows, "range", key, "build_s"), key)

    style_axes(ax_q, "Consulta de rango (300 CP)", "Milisegundos por consulta")
    # BST degenerado y filtro lineal terminan casi juntos: etiquetas separadas.
    for key, dy in (("BST", -7), ("linear", 7), ("AVL", 0)):
        plot_series(ax_q, series(rows, "range", key, "query_s"), key, scale=1000, label_dy=dy)

    for ax in axes:
        ax.margins(x=0.15)
    ax_q.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT_2)
    fig.suptitle("CP insertados en el orden del archivo: el BST degenera en lista; el AVL se queda en ~log₂ n",
                 x=0.01, ha="left", fontsize=13, color=TEXT, fontweight="bold")
    footer(fig, rows)
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    path = os.path.join(OUT_DIR, "slide4_bst_vs_avl.png")
    fig.savefig(path, dpi=180, facecolor=SURFACE)
    plt.close(fig)
    return path


def slide5(rows):
    fig, (ax_s, ax_k) = plt.subplots(1, 2, figsize=(13, 4.8), facecolor=SURFACE)

    style_axes(ax_s, "Ordenar por municipio y colonia (datos revueltos)", "Segundos")
    for key, dy in (("insertion_sort", 0), ("heap_sort", 5), ("merge_sort", 1), ("python_sorted", -7)):
        plot_series(ax_s, series(rows, "sort_shuffled", key, "sort_s"), key, label_dy=dy)

    style_axes(ax_k, "Top-10: min-heap vs ordenar todo", "Milisegundos")
    for key in ("sort_all", "heap"):
        plot_series(ax_k, series(rows, "top_k_scaling", key, "topk_s"), key, scale=1000)

    for ax in (ax_s, ax_k):
        ax.margins(x=0.2)
        ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT_2)
    fig.suptitle("Insertion sort crece como n²; merge y heap sort como n log n; Top-K con heap como n log K",
                 x=0.01, ha="left", fontsize=13, color=TEXT, fontweight="bold")
    footer(fig, rows)
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    path = os.path.join(OUT_DIR, "slide5_sorts_top_k.png")
    fig.savefig(path, dpi=180, facecolor=SURFACE)
    plt.close(fig)
    return path


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = load()
    for path in (slide4(rows), slide5(rows)):
        print(os.path.relpath(path))


if __name__ == "__main__":
    main()
