"""Pendiente log-log y gráficas de la slide 7.

slope no importa matplotlib: el CI no lo instala. La generación de PNG
se salta si falta.
"""

import csv
import os
import tempfile
import unittest

import benchmark.charts as charts
from benchmark.charts import (
    BREAKEVEN_TITLE, COLORS, LABELS, QUERY_THEORY, breakeven_bars, breakeven_footer,
    breakeven_label, build_breakeven_figure, build_query_figure, case_title,
    format_bar_value, groups, load, plot_series, query_footer, query_legend,
    slide_breakeven, slide_queries, slope, structure_label,
)
from benchmark.felipe_bench import FIELDS


def _matplotlib():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return False
    return True


def _row(case, structure, n, metric, value, estimated=False, source="test"):
    return {
        "case": case, "structure": structure, "n": n, "metric": metric,
        "value": value, "estimated": estimated, "source": source,
    }


class TestSlope(unittest.TestCase):
    def test_proportional_to_n_has_slope_one(self):
        points = [(n, 2.5 * n) for n in (1_000, 10_000, 50_000, 159_527)]
        self.assertAlmostEqual(slope(points), 1.0)

    def test_constant_has_slope_zero(self):
        points = [(n, 0.4) for n in (1_000, 10_000, 159_527)]
        self.assertAlmostEqual(slope(points), 0.0)

    def test_one_point_or_nonpositive_is_none(self):
        self.assertIsNone(slope([(1_000, 3.0)]))
        self.assertIsNone(slope([]))
        self.assertIsNone(slope([(1_000, 0.0), (2_000, 1.0)]))
        self.assertIsNone(slope([(1_000, -2.0), (2_000, 4.0)]))

    def test_equal_n_is_none(self):
        # log10(2) no cancela exacto: sin esta guarda el ajuste da 0.5.
        self.assertIsNone(slope([(2, 1), (2, 2), (2, 3)]))
        self.assertIsNone(slope([(1_000, 0.2), (1_000, 0.8)]))

    def test_legend_uses_only_measured_rows(self):
        points = [
            {"n": 1_000, "value": 3.0, "estimated": False},
            {"n": 10_000, "value": 30.0, "estimated": False},
            {"n": 50_000, "value": 0.0, "estimated": True},
        ]
        self.assertIsNone(slope(points))
        self.assertEqual(
            query_legend("exact_search", "linear", points),
            "Recorrer todo: pendiente 1 (teórica 1)",
        )

    def test_legend_states_measured_and_theory(self):
        growing = [(n, 3 * n) for n in (1_000, 10_000, 50_000)]
        flat = [(n, 0.4) for n in (1_000, 10_000, 159_527)]
        self.assertEqual(
            query_legend("exact_search", "linear", growing),
            "Recorrer todo: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("exact_search", "hash", flat),
            "Tabla hash: pendiente 0 (teórica 0)",
        )
        self.assertEqual(
            query_legend("exact_search", "avl", flat),
            "AVL: pendiente 0 (teórica 0.1)",
        )
        self.assertEqual(
            query_legend("autocomplete", "trie", flat),
            "Trie: pendiente 0 (teórica 0)",
        )
        self.assertEqual(
            query_legend("autocomplete", "linear", growing),
            "Recorrido con corte en k: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("fuzzy_d1", "linear", growing),
            "Recorrer todo: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("fuzzy_d2", "linear", growing),
            "Recorrer todo: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("range", "AVL", flat),
            "AVL: pendiente 0 (teórica —)",
        )
        self.assertIsNone(QUERY_THEORY.get(("range", "AVL")))


class TestGroupsAndBars(unittest.TestCase):
    def test_duplicate_key_raises(self):
        rows = [
            _row("autocomplete", "linear", 1_000, "query_s", 0.01),
            _row("autocomplete", "linear", 1_000, "query_s", 0.02, source="roman"),
        ]
        with self.assertRaises(ValueError) as caught:
            groups(rows, "query_s")
        self.assertIn(
            "(autocomplete, linear, query_s, 1000)", str(caught.exception))

    def test_different_n_stays_one_series(self):
        rows = [
            _row("exact_search", "hash", 10_000, "query_s", 0.002),
            _row("exact_search", "hash", 1_000, "query_s", 0.001),
        ]
        grouped = groups(rows, "query_s")
        self.assertEqual([point["n"] for point in grouped[0][2]], [1_000, 10_000])

    def test_breakeven_uses_largest_measured_n(self):
        rows = [
            _row("exact_search", "hash", 1_000, "break_even_queries", 10),
            _row("exact_search", "hash", 10_000, "break_even_queries", 40),
            _row("exact_search", "hash", 50_000, "break_even_queries", 999, estimated=True),
            _row("exact_search", "avl", 50_000, "break_even_queries", 8, estimated=True),
            _row("autocomplete", "trie", 1_000, "break_even_queries", 7),
        ]
        bars = breakeven_bars(rows)
        self.assertEqual(
            [(bar["structure"], bar["n"], bar["value"]) for bar in bars],
            [("hash", 10_000, 40), ("trie", 1_000, 7)],
        )
        self.assertEqual(
            bars[0]["label"], "Búsqueda exacta por CP\nTabla hash (n = 10,000)")
        self.assertNotIn("catálogo completo", bars[0]["label"])
        self.assertNotIn("50,000", bars[0]["label"])
        self.assertNotIn("catálogo completo", BREAKEVEN_TITLE)
        self.assertNotIn("catálogo completo", breakeven_footer(rows))

    def test_footer_omits_repeat_claim(self):
        rows = [_row("exact_search", "hash", 1_000, "query_s", 0.001)]
        text = query_footer(rows)
        self.assertNotIn("mejor de 5", text)
        self.assertNotIn("repeticiones", text)
        self.assertIn("SEED = 26", text)

    def test_labels_match_roman_charts(self):
        self.assertEqual(COLORS, {
            "hash": "#2a78d6",
            "trie": "#2a78d6",
            "trie_pruned": "#2a78d6",
            "avl": "#1baf7a",
            "linear": "#eb6834",
        })
        self.assertEqual(LABELS["linear"], "Recorrer todo")
        self.assertEqual(structure_label("autocomplete", "linear"), "Recorrido con corte en k")
        self.assertEqual(structure_label("fuzzy_d1", "linear"), "Recorrer todo")
        self.assertEqual(structure_label("exact_search", "trie_pruned"), "Trie podado")
        self.assertEqual(case_title("exact_search"), "Búsqueda exacta por CP")
        self.assertEqual(case_title("autocomplete"), "Autocompletar (prefijo de 3 letras, k = 10)")
        self.assertEqual(case_title("fuzzy_d1"), "Fuzzy, tolerancia 1")
        self.assertEqual(case_title("fuzzy_d2"), "Fuzzy, tolerancia 2")
        self.assertNotEqual(case_title("fuzzy_d2"), "fuzzy_d2")
        self.assertFalse(hasattr(charts, "series"))

    def test_bar_value_keeps_a_decimal_below_ten(self):
        # %.0f escribe 0 para el fuzzy de --quick (0.2 y 0.3 consultas).
        self.assertEqual(format_bar_value(0.2), "0.2")
        self.assertEqual(format_bar_value(0.3), "0.3")
        self.assertEqual(format_bar_value(64), "64")
        self.assertEqual(format_bar_value(187.4), "187")

    def test_fuzzy_above_10000_is_marked_as_one_run(self):
        # El CSV no lo dice; el umbral es el del arnés (n > 10,000).
        self.assertNotIn("1 corrida", breakeven_label("fuzzy_d1", "trie_pruned", 10_000))
        self.assertIn("1 corrida", breakeven_label("fuzzy_d1", "trie_pruned", 50_000))
        self.assertNotIn("1 corrida", breakeven_label("exact_search", "hash", 159_527))
        rows = [
            _row("fuzzy_d1", "trie_pruned", 10_000, "break_even_queries", 0.2),
            _row("fuzzy_d2", "trie_pruned", 50_000, "break_even_queries", 0.3),
        ]
        bars = breakeven_bars(rows)
        self.assertNotIn("1 corrida", bars[0]["label"])
        self.assertIn("1 corrida", bars[1]["label"])


def _write_csv(folder):
    path = os.path.join(folder, "bench.csv")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for n, linear, indexed in ((1_000, 0.01, 0.001), (10_000, 0.1, 0.001),
                                   (50_000, 0.5, 0.0012)):
            for case, structure, metric, value in (
                ("exact_search", "hash", "query_s", indexed),
                ("exact_search", "linear", "query_s", linear),
                ("fuzzy_d1", "linear", "query_s", linear),
                ("exact_search", "hash", "break_even_queries", 20),
            ):
                writer.writerow({
                    "case": case, "structure": structure, "n": n,
                    "metric": metric, "value": value, "estimated": 0,
                    "source": "test",
                })
    return path


@unittest.skipUnless(_matplotlib(), "falta matplotlib")
class TestChartsPng(unittest.TestCase):
    def test_writes_pngs_in_a_temp_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = load(_write_csv(folder))
            written = [slide_queries(rows, folder), slide_breakeven(rows, folder)]
            self.assertEqual([os.path.basename(p) for p in written],
                             ["slide7_queries.png", "slide7_breakeven.png"])
            for png in written:
                self.assertEqual(os.path.dirname(png), folder)
                with open(png, "rb") as handle:
                    self.assertEqual(handle.read(8), b"\x89PNG\r\n\x1a\n")

    def test_estimated_marker_is_hollow_and_dotted(self):
        plt = charts._pyplot()
        fig, ax = plt.subplots()
        plot_series(ax, [
            {"n": 1_000, "value": 0.01, "estimated": False},
            {"n": 10_000, "value": 0.1, "estimated": False},
            {"n": 50_000, "value": 2.5, "estimated": True},
        ], COLORS["linear"], "serie")
        dotted = [line for line in ax.get_lines() if line.get_linestyle() != "-"]
        hollow = [
            line for line in ax.get_lines()
            if line.get_marker() == "o" and line.get_linestyle() == "None"
        ]
        self.assertTrue(dotted)
        self.assertEqual(len(hollow), 1)
        self.assertEqual(hollow[0].get_markerfacecolor(), charts.SURFACE)
        plt.close(fig)

    def test_titles_colors_and_footers_on_the_figure(self):
        rows = [
            _row("exact_search", "hash", 1_000, "query_s", 0.001),
            _row("exact_search", "hash", 10_000, "query_s", 0.001),
            _row("exact_search", "linear", 1_000, "query_s", 0.01),
            _row("exact_search", "linear", 10_000, "query_s", 0.1),
            _row("autocomplete", "linear", 1_000, "query_s", 0.02),
            _row("autocomplete", "linear", 10_000, "query_s", 0.2),
            _row("autocomplete", "trie", 1_000, "query_s", 0.002),
            _row("autocomplete", "trie", 10_000, "query_s", 0.002),
            _row("exact_search", "hash", 1_000, "break_even_queries", 10),
            _row("exact_search", "hash", 10_000, "break_even_queries", 40),
            _row("exact_search", "hash", 50_000, "break_even_queries", 999, estimated=True),
        ]
        fig = build_query_figure(rows)
        titles = [ax.get_title(loc="left") for ax in fig.axes]
        self.assertEqual(titles, [
            "Búsqueda exacta por CP",
            "Autocompletar (prefijo de 3 letras, k = 10)",
        ])
        linear_colors = []
        for ax in fig.axes:
            for line in ax.get_lines():
                label = line.get_label()
                if label.startswith("Recorrer todo") or label.startswith("Recorrido con corte"):
                    linear_colors.append(line.get_color())
        self.assertEqual(linear_colors, [COLORS["linear"], COLORS["linear"]])
        text = "\n".join(item.get_text() for item in fig.texts)
        self.assertNotIn("repeticiones", text)
        self.assertNotIn("mejor de 5", text)
        plt = charts._pyplot()
        plt.close(fig)

        fig = build_breakeven_figure(rows)
        ax = fig.axes[0]
        self.assertEqual(ax.get_title(loc="left"), BREAKEVEN_TITLE)
        self.assertNotIn("catálogo completo", ax.get_title(loc="left"))
        tick = ax.get_xticklabels()[0].get_text()
        self.assertIn("(n = 10,000)", tick)
        self.assertNotIn("50,000", tick)
        note = "\n".join(item.get_text() for item in fig.texts)
        self.assertNotIn("catálogo completo", note)
        plt.close(fig)

    def test_breakeven_labels_rotate_and_show_the_decimal(self):
        rows = [
            _row("exact_search", "hash", 1_000, "break_even_queries", 64),
            _row("exact_search", "avl", 1_000, "break_even_queries", 187),
            _row("fuzzy_d1", "trie_pruned", 1_000, "break_even_queries", 0.2),
            _row("fuzzy_d2", "trie_pruned", 1_000, "break_even_queries", 0.3),
        ]
        fig = build_breakeven_figure(rows)
        ax = fig.axes[0]
        ticks = ax.get_xticklabels()
        self.assertGreaterEqual(len(ticks), 4)
        for tick in ticks:
            self.assertIn("\n", tick.get_text())
            self.assertGreater(tick.get_rotation(), 0)
        self.assertEqual(ax.get_yscale(), "log")
        notes = [text.get_text() for text in ax.texts]
        self.assertIn("0.2", notes)
        self.assertIn("0.3", notes)
        self.assertNotIn("0", notes)
        plt = charts._pyplot()
        plt.close(fig)

    def test_five_query_panels_use_two_rows(self):
        rows = []
        for case in ("exact_search", "autocomplete", "fuzzy_d1", "fuzzy_d2", "range"):
            rows.append(_row(case, "hash", 1_000, "query_s", 0.001))
            rows.append(_row(case, "hash", 10_000, "query_s", 0.002))
        fig = build_query_figure(rows)
        visible = [ax for ax in fig.axes if ax.get_visible()]
        self.assertEqual(len(visible), 5)
        self.assertEqual(visible[0].get_subplotspec().get_gridspec().nrows, 2)
        width, height = fig.get_size_inches()
        self.assertLess(width, 16)
        self.assertGreater(height, 6)
        plt = charts._pyplot()
        plt.close(fig)

    def test_range_legend_sits_below_the_panel(self):
        # Cuatro tamaños: dentro del eje la leyenda cae sobre el AVL.
        sizes = (1_000, 10_000, 50_000, 159_527)
        rows = []
        for n in sizes:
            rows.append(_row("exact_search", "hash", n, "query_s", 0.001))
            rows.append(_row("range", "AVL", n, "query_s", 0.002))
            rows.append(_row("range", "BST", n, "query_s", 0.004 + n / 1_000_000))
            rows.append(_row("range", "linear", n, "query_s", 0.00005 * n))
        fig = build_query_figure(rows)
        range_ax = next(
            ax for ax in fig.axes if ax.get_title(loc="left") == "Consulta de rango")
        other = next(
            ax for ax in fig.axes
            if ax.get_title(loc="left") == "Búsqueda exacta por CP")
        # 2 es el código de Matplotlib para upper left.
        self.assertIn(other.get_legend()._loc, ("upper left", 2))
        legend = range_ax.get_legend()
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        legend_box = legend.get_window_extent(renderer)
        axes_box = range_ax.get_window_extent(renderer)
        xlabel_box = range_ax.xaxis.label.get_window_extent(renderer)
        self.assertLess(legend_box.y1, axes_box.y0)
        self.assertLess(legend_box.y1, xlabel_box.y0)
        self.assertFalse(legend_box.overlaps(xlabel_box))
        self.assertGreater(legend_box.x1, axes_box.x0)
        self.assertLess(legend_box.x0, axes_box.x1)
        figure_box = fig.bbox
        self.assertGreaterEqual(legend_box.y0, figure_box.y0)
        self.assertLessEqual(legend_box.y1, figure_box.y1)
        for line in range_ax.get_lines():
            if not line.get_label().startswith("AVL"):
                continue
            for x, y in range_ax.transData.transform(line.get_xydata()):
                self.assertFalse(legend_box.contains(x, y))
        plt = charts._pyplot()
        plt.close(fig)

    def test_breakeven_log_scale_draws_points_not_bars(self):
        # En log la altura de una barra no es el valor: se dibuja el punto.
        rows = [
            _row("exact_search", "hash", 1_000, "break_even_queries", 64),
            _row("exact_search", "avl", 1_000, "break_even_queries", 187),
            _row("fuzzy_d1", "trie_pruned", 1_000, "break_even_queries", 0.2),
            _row("fuzzy_d2", "trie_pruned", 1_000, "break_even_queries", 0.3),
        ]
        fig = build_breakeven_figure(rows)
        ax = fig.axes[0]
        self.assertEqual(ax.get_yscale(), "log")
        self.assertEqual(list(ax.patches), [])
        self.assertEqual(len(ax.containers), 0)
        marked = [
            line for line in ax.get_lines()
            if line.get_marker() == "o" and line.get_linestyle() in ("None", "none")
        ]
        self.assertEqual(len(marked), 4)
        got = sorted(float(line.get_ydata()[0]) for line in marked)
        for got_y, expected in zip(got, (0.2, 0.3, 64.0, 187.0)):
            self.assertAlmostEqual(got_y, expected)
        notes = [text.get_text() for text in ax.texts]
        self.assertIn("0.2", notes)
        self.assertIn("0.3", notes)
        self.assertIn("64", notes)
        self.assertIn("187", notes)
        plt = charts._pyplot()
        plt.close(fig)
