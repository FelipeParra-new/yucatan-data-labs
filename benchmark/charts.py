"""Gráficas de la slide 7 (Gabriel).

    python -m benchmark.charts

Lee benchmark/results/bench.csv (python -m benchmark.bench; formato largo
de Felipe) y escribe, en la misma carpeta:

    slide7_queries.png      consultas, log-log, pendiente medida y teórica
    slide7_breakeven.png    consultas que pagan cada índice

Colores y etiquetas: los de benchmark/roman_charts.py (PR #7). La pendiente
teórica solo está definida para las series de query_s de Román; el resto
sale como «teórica —». Los puntos con estimated = 1 no entran a la pendiente
y se dibujan con marcador hueco y línea punteada. Dos filas con el mismo
(case, structure, metric, n) son un error: no se juntan en una serie.
"""

import csv
import math
import os
import sys

from benchmark.bench import BENCH_PATH as RESULTS_PATH, FUZZY_SINGLE_RUN_ABOVE

OUT_DIR = os.path.dirname(RESULTS_PATH)

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
# Iguales a benchmark/roman_charts.py. El color sale del nombre, no del
# orden de la serie dentro del panel.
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
# Nombres que roman_charts.py no tiene (HashTable del arnés actual, sorts).
FALLBACK = ("#8a8984", "#6b4c9a", "#c4a35a", "#3d6b4f")
CASE_TITLES = {
    "exact_search": "Búsqueda exacta por CP",
    "exact": "Búsqueda exacta por CP",
    "autocomplete": "Autocompletar (prefijo de 3 letras, k = 10)",
    "fuzzy_d1": "Fuzzy, tolerancia 1",
    "fuzzy_d2": "Fuzzy, tolerancia 2",
    "range": "Consulta de rango",
}
BREAKEVEN_TITLE = "Punto de equilibrio"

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
    first_n = None
    same_n = True
    for point in points:
        n, value = _n_value(point)
        if n <= 0 or value <= 0:
            return None
        if first_n is None:
            first_n = n
        elif n != first_n:
            same_n = False
        xs.append(math.log10(n))
        ys.append(math.log10(value))
    count = len(xs)
    if count < 2 or same_n:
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


def format_bar_value(value):
    """Consultas escritas junto al punto: enteras desde 10; abajo, un decimal.

    ``%.0f`` vuelve 0 a 0.2 y 0.3, que es lo que da el fuzzy.
    """
    if value >= 10:
        return format(int(round(value)), ",")
    return "%.1f" % value


def format_slope(number):
    if number is None:
        return "—"
    rounded = round(number, 2)
    if rounded == 0:
        return "0"
    return ("%.2f" % rounded).rstrip("0").rstrip(".")


def measured_points(points):
    """Filas con estimated = 0. Una tupla (n, valor) cuenta como medida."""
    kept = []
    for point in points:
        if isinstance(point, dict) and point.get("estimated"):
            continue
        kept.append(point)
    return kept


def structure_label(case, structure):
    """Etiqueta de roman_charts.py. Autocompletar lineal corta al juntar k."""
    if case == "autocomplete" and structure.lower() == "linear":
        return "Recorrido con corte en k"
    key = structure.lower()
    if key in LABELS:
        return LABELS[key]
    return structure


def series_color(structure):
    key = structure.lower()
    if key in COLORS:
        return COLORS[key]
    total = 0
    for ch in structure:
        total = (total * 33 + ord(ch)) % 10007
    return FALLBACK[total % len(FALLBACK)]


def case_title(case):
    if case in CASE_TITLES:
        return CASE_TITLES[case]
    return case.replace("_", " ")


def query_legend(case, structure, points):
    """«pendiente X (teórica Y)» con la pendiente de las filas medidas.

    Y es «—» si esa serie no tiene teórica. Los puntos estimados no entran.
    """
    theory = QUERY_THEORY.get((case, structure))
    measured = slope(measured_points(points))
    return "%s: pendiente %s (teórica %s)" % (
        structure_label(case, structure), format_slope(measured), format_slope(theory))


def groups(rows, metric):
    """(case, structure, puntos) en el orden del CSV, sin nombres fijos.

    ValueError si dos filas comparten (case, structure, metric, n): serían
    dos arneses distintos metidos en la misma serie.
    """
    order = []
    buckets = {}
    seen = {}
    for row in rows:
        if row["metric"] != metric:
            continue
        identity = (row["case"], row["structure"], metric, row["n"])
        if identity in seen:
            raise ValueError(
                "hay dos filas con el mismo (case, structure, metric, n): "
                "(%s, %s, %s, %s)" % identity
            )
        seen[identity] = True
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


def largest_measured(pts):
    """La fila con estimated = 0 y el mayor n, o None si todas son estimadas."""
    chosen = None
    for point in pts:
        if point.get("estimated"):
            continue
        if chosen is None or point["n"] > chosen["n"]:
            chosen = point
    return chosen


def breakeven_label(case, structure, n):
    """Dos líneas para que el eje x se lea. El fuzzy grande avisa «1 corrida».

    El CSV no trae esa marca. El umbral es el de ``bench.FUZZY_SINGLE_RUN_ABOVE``:
    arriba de ese n el equilibrio usa el recorrido lineal de una sola corrida.
    """
    text = "%s\n%s (n = %s)" % (
        case_title(case), structure_label(case, structure), format(n, ","))
    if case.startswith("fuzzy") and n > FUZZY_SINGLE_RUN_ABOVE:
        text += "\n1 corrida"
    return text


def breakeven_bars(rows):
    """Un punto por índice: la fila medida de mayor n, con ese n en la etiqueta.

    En la figura no hay barras. En escala logarítmica su altura no parte de
    cero, así que no es proporcional al valor.
    """
    found = []
    for case, structure, pts in groups(rows, "break_even_queries"):
        chosen = largest_measured(pts)
        if chosen is None:
            continue
        n = chosen["n"]
        found.append({
            "case": case,
            "structure": structure,
            "n": n,
            "value": chosen["value"],
            "label": breakeven_label(case, structure, n),
        })
    return found


def query_footer(rows):
    source = rows[0]["source"] if rows else ""
    return ("Fuente: %s · SEED = 26 · "
            "pendiente de log10(tiempo) contra log10(n) · "
            "marcador hueco = estimado" % source)


def breakeven_footer(rows):
    source = rows[0]["source"] if rows else ""
    return ("Fuente: %s · fila medida de mayor n · "
            "construcción / (lineal − índice) por consulta" % source)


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
    """Medido = línea sólida y marcador lleno; estimado = punteado y hueco."""
    if not pts:
        return
    measured = [p for p in pts if not p.get("estimated")]
    estimated = [p for p in pts if p.get("estimated")]
    if measured:
        ax.plot(
            [p["n"] for p in measured],
            [p["value"] * scale for p in measured],
            color=color,
            linewidth=2,
            marker="o",
            markersize=6,
            markeredgecolor=SURFACE,
            markeredgewidth=1.5,
            label=label,
            zorder=3,
        )
    if estimated:
        bridge = measured[-1:] + estimated
        ax.plot(
            [p["n"] for p in bridge],
            [p["value"] * scale for p in bridge],
            color=color,
            linewidth=2,
            linestyle=(0, (3, 2)),
            zorder=2,
            label=None if measured else label,
        )
        ax.plot(
            [p["n"] for p in estimated],
            [p["value"] * scale for p in estimated],
            linestyle="none",
            marker="o",
            markersize=7,
            markerfacecolor=SURFACE,
            markeredgecolor=color,
            markeredgewidth=2,
            zorder=3,
        )


def _panel_grid(count):
    """Hasta 3 paneles en una fila. Con más, dos filas: 26 pulgadas no caben en la slide."""
    if count <= 3:
        return 1, count
    return 2, (count + 1) // 2


def build_query_figure(rows):
    grouped = groups(rows, "query_s")
    cases = []
    for case, _structure, _pts in grouped:
        if case not in cases:
            cases.append(case)
    if not cases:
        return None
    plt = _pyplot()
    nrows, ncols = _panel_grid(len(cases))
    # La leyenda del rango va debajo del panel: una pulgada extra para que
    # el eje no se encoja respecto a los otros.
    extra = 1.0 if "range" in cases else 0.0
    fig, axes = plt.subplots(
        nrows, ncols, figsize=(4.4 * ncols, 3.8 * nrows + extra),
        facecolor=SURFACE, squeeze=False,
    )
    flat = []
    for row_axes in axes:
        for ax in row_axes:
            flat.append(ax)
    for ax in flat[len(cases):]:
        ax.set_visible(False)
    for ax, case in zip(flat, cases):
        style_axes(ax, case_title(case), "Milisegundos por consulta")
        for group_case, structure, pts in grouped:
            if group_case != case:
                continue
            # La escala a milisegundos no cambia la pendiente (es un factor).
            plot_series(
                ax, pts, series_color(structure),
                query_legend(case, structure, pts), scale=1000,
            )
        ax.margins(x=0.18)
        if case == "range":
            # Con cuatro tamaños, dentro del eje la leyenda tapa la línea del AVL.
            # El desplazamiento va en puntos, no en fracción del eje: tight_layout
            # encoge el eje y una fracción vuelve a caer sobre «Registros (n)».
            from matplotlib.transforms import ScaledTranslation
            below = ScaledTranslation(0, -44 / 72, fig.dpi_scale_trans)
            ax.legend(
                frameon=False, fontsize=8, labelcolor=TEXT_2,
                loc="upper center", bbox_to_anchor=(0.5, 0),
                bbox_transform=ax.transAxes + below, borderaxespad=0,
            )
        else:
            ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=TEXT_2)
    fig.suptitle(
        "Pendiente medida contra la teórica, en log-log",
        x=0.01, ha="left", fontsize=13, color=TEXT, fontweight="bold",
    )
    fig.text(0.01, 0.01, query_footer(rows), fontsize=7.5, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    return fig


def slide_queries(rows, out_dir=OUT_DIR):
    fig = build_query_figure(rows)
    if fig is None:
        return None
    plt = _pyplot()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "slide7_queries.png")
    fig.savefig(path, dpi=180, facecolor=SURFACE)
    plt.close(fig)
    return path


def build_breakeven_figure(rows):
    bars = breakeven_bars(rows)
    if not bars:
        return None
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(8.2, 4.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    labels = [bar["label"] for bar in bars]
    values = [bar["value"] for bar in bars]
    positions = list(range(len(labels)))
    colors = [series_color(bar["structure"]) for bar in bars]
    ax.set_xticks(positions)
    # Dos líneas y rotadas: en horizontal se enciman y no se leen.
    ax.set_xticklabels(labels, color=TEXT_2, rotation=30, ha="right")
    if min(values) > 0:
        # De 0.2 a cientos la escala lineal esconde el fuzzy.
        ax.set_yscale("log")
    ax.set_ylabel("Consultas para pagar la construcción", color=TEXT_2, fontsize=9)
    ax.set_title(
        BREAKEVEN_TITLE,
        loc="left", fontsize=12, color=TEXT, pad=10, fontweight="semibold",
    )
    ax.tick_params(colors=TEXT_2, labelsize=9, length=0)
    ax.grid(True, axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    # En log la barra arranca en el mínimo del eje, no en 0: el punto sí está
    # a la altura del valor, y el número escrito lo dice.
    i = 0
    while i < len(values):
        ax.plot(
            [positions[i]], [values[i]],
            linestyle="none", marker="o", markersize=9,
            color=colors[i], markeredgecolor=SURFACE, markeredgewidth=1.5,
            zorder=3,
        )
        ax.annotate(format_bar_value(values[i]), (positions[i], values[i]),
                    textcoords="offset points", xytext=(0, 8), ha="center",
                    color=TEXT, fontsize=10)
        i += 1
    fig.text(0.01, 0.01, breakeven_footer(rows), fontsize=7.5, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return fig


def slide_breakeven(rows, out_dir=OUT_DIR):
    fig = build_breakeven_figure(rows)
    if fig is None:
        return None
    plt = _pyplot()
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
