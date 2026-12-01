"""Gráficas de la slide 7 (Gabriel).

    python -m benchmark.charts

Lee benchmark/results/bench.csv (python -m benchmark.bench; formato largo
de Felipe) y escribe, en la misma carpeta:

    slide7_queries.png      consultas, log-log, pendiente medida y teórica
    slide7_breakeven.png    consultas que pagan cada índice

Las series salen del CSV por (case, structure, metric). Los nombres no están
fijos: el martes entran las filas de Román (exact_search, fuzzy_d1, …) y
aparecen solas. La pendiente teórica solo está definida para esas series de
query_s; el resto sale como «teórica —».
"""

import csv
import math
import os
import sys

from benchmark.bench import BENCH_PATH as RESULTS_PATH

OUT_DIR = os.path.dirname(RESULTS_PATH)

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
# Orden fijo. Se recorre por serie dentro del panel; no depende del nombre.
PALETTE = ("#2a78d6", "#1baf7a", "#eb6834", "#8a8984", "#6b4c9a", "#c4a35a")

# Pendiente de log10(tiempo) contra log10(n) para query_s.
# AVL: entre n = 1_000 y 159_527, log n en ejes log-log tiene pendiente ~0.1.
# autocomplete/linear es el peor caso: el recorrido corta al juntar k, así que
# la pendiente medida puede quedar por debajo de 1.
QUERY_THEORY = {
    ("exact_search", "hash"): 0,
    ("exact_search", "avl"): 0.1,
    ("exact_search", "linear"): 1,
    ("autocomplete", "trie"): 0,
    ("autocomplete", "linear"): 1,
    ("fuzzy_d1", "linear"): 1,
    ("fuzzy_d2", "linear"): 1,
}


def load(path=RESULTS_PATH):
    with open(path, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["n"] = int(row["n"])
        row["value"] = float(row["value"])
        row["estimated"] = row["estimated"] == "1"
    return rows


def _n_value(point):
    if isinstance(point, dict):
        return point["n"], point["value"]
    return point[0], point[1]


def slope(points):
    """Pendiente de mínimos cuadrados de log10(valor) contra log10(n).

    None si hay menos de dos puntos, si algún n o valor es ≤ 0 (el log no
    está definido) o si todos los n coinciden (la pendiente no existe).
    Un factor constante no la cambia: t = c·n da 1 y t = c da 0.
    """
    xs = []
    ys = []
    for point in points:
        n, value = _n_value(point)
        if n <= 0 or value <= 0:
            return None
        xs.append(math.log10(n))
        ys.append(math.log10(value))
    count = len(xs)
    if count < 2:
        return None
    sum_x = sum_y = sum_xx = sum_xy = 0.0
    i = 0
    while i < count:
        x, y = xs[i], ys[i]
        sum_x += x
        sum_y += y
        sum_xx += x * x
        sum_xy += x * y
        i += 1
    denom = count * sum_xx - sum_x * sum_x
    if denom == 0.0:
        return None
    return (count * sum_xy - sum_x * sum_y) / denom


def format_slope(number):
    if number is None:
        return "—"
    rounded = round(number, 2)
    if rounded == 0:
        return "0"
    return ("%.2f" % rounded).rstrip("0").rstrip(".")


def query_legend(case, structure, points):
    """«pendiente X (teórica Y)»; Y es «—» si esa serie no tiene teórica."""
    theory = QUERY_THEORY.get((case, structure))
    return "%s: pendiente %s (teórica %s)" % (
        structure, format_slope(slope(points)), format_slope(theory))


def series(rows, case, structure, metric):
    found = [
        row for row in rows
        if row["case"] == case and row["structure"] == structure and row["metric"] == metric
    ]
    found.sort(key=lambda row: row["n"])
    return found


def groups(rows, metric):
    """(case, structure, puntos) en el orden del CSV, sin nombres fijos."""
    order = []
    buckets = {}
    for row in rows:
        if row["metric"] != metric:
            continue
        key = (row["case"], row["structure"])
        if key not in buckets:
            buckets[key] = []
            order.append(key)
        buckets[key].append(row)
    found = []
    for case, structure in order:
        pts = buckets[(case, structure)]
        pts.sort(key=lambda row: row["n"])
        found.append((case, structure, pts))
    return found


def _pyplot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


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


def plot_series(ax, pts, color, label, scale=1.0):
    if not pts:
        return
    ax.plot(
        [p["n"] for p in pts],
        [p["value"] * scale for p in pts],
        color=color,
        linewidth=2,
        marker="o",
        markersize=6,
        markeredgecolor=SURFACE,
        markeredgewidth=1.5,
        label=label,
        zorder=3,
    )


def footer(fig, rows):
    source = rows[0]["source"] if rows else ""
    fig.text(
        0.01, 0.01,
        "Fuente: %s · mejor de 5 repeticiones · SEED = 26 · "
        "pendiente de log10(tiempo) contra log10(n)" % source,
        fontsize=7.5, color=TEXT_2,
    )


def slide_queries(rows, out_dir=OUT_DIR):
    grouped = groups(rows, "query_s")
    cases = []
    for case, _structure, _pts in grouped:
        if case not in cases:
            cases.append(case)
    if not cases:
        return None
    plt = _pyplot()
    fig, axes = plt.subplots(
        1, len(cases), figsize=(5.2 * len(cases), 4.8), facecolor=SURFACE, squeeze=False,
    )
    axes = axes[0]
    for ax, case in zip(axes, cases):
        style_axes(ax, case, "Milisegundos por consulta")
        index = 0
        for group_case, structure, pts in grouped:
            if group_case != case:
                continue
            # La escala a milisegundos no cambia la pendiente (es un factor).
            plot_series(
                ax, pts, PALETTE[index % len(PALETTE)],
                query_legend(case, structure, pts), scale=1000,
            )
            index += 1
        ax.margins(x=0.18)
        ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT_2)
    fig.suptitle(
        "Pendiente medida contra la teórica, en log-log",
        x=0.01, ha="left", fontsize=13, color=TEXT, fontweight="bold",
    )
    footer(fig, rows)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "slide7_queries.png")
    fig.savefig(path, dpi=180, facecolor=SURFACE)
    plt.close(fig)
    return path


def slide_breakeven(rows, out_dir=OUT_DIR):
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(8.2, 4.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    labels = []
    values = []
    # El número que se presenta es el del catálogo completo (n más grande).
    for case, structure, pts in groups(rows, "break_even_queries"):
        labels.append("%s / %s" % (case, structure))
        values.append(pts[-1]["value"])
    if not labels:
        plt.close(fig)
        return None
    positions = list(range(len(labels)))
    colors = [PALETTE[i % len(PALETTE)] for i in positions]
    ax.bar(positions, values, color=colors, width=0.62, zorder=3)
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
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "slide7_breakeven.png")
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
