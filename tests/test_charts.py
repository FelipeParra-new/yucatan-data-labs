"""Pendiente log-log y gráficas de la slide 7.

slope no importa matplotlib: el CI no lo instala. La generación de PNG
se salta si falta.
"""

import csv
import os
import tempfile
import unittest

from benchmark.charts import QUERY_THEORY, load, query_legend, slide_breakeven, slide_queries, slope
from benchmark.felipe_bench import FIELDS


def _matplotlib():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return False
    return True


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

    def test_legend_states_measured_and_theory(self):
        growing = [(n, 3 * n) for n in (1_000, 10_000, 50_000)]
        flat = [(n, 0.4) for n in (1_000, 10_000, 159_527)]
        self.assertEqual(
            query_legend("exact_search", "linear", growing),
            "linear: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("exact_search", "hash", flat),
            "hash: pendiente 0 (teórica 0)",
        )
        self.assertEqual(
            query_legend("exact_search", "avl", flat),
            "avl: pendiente 0 (teórica 0.1)",
        )
        self.assertEqual(
            query_legend("autocomplete", "trie", flat),
            "trie: pendiente 0 (teórica 0)",
        )
        self.assertEqual(
            query_legend("autocomplete", "linear", growing),
            "linear: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("fuzzy_d1", "linear", growing),
            "linear: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("fuzzy_d2", "linear", growing),
            "linear: pendiente 1 (teórica 1)",
        )
        self.assertEqual(
            query_legend("range", "AVL", flat),
            "AVL: pendiente 0 (teórica —)",
        )
        self.assertIsNone(QUERY_THEORY.get(("range", "AVL")))


@unittest.skipUnless(_matplotlib(), "falta matplotlib")
class TestChartsPng(unittest.TestCase):
    def test_writes_pngs_in_a_temp_folder(self):
        with tempfile.TemporaryDirectory() as folder:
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
            rows = load(path)
            written = [slide_queries(rows, folder), slide_breakeven(rows, folder)]
            self.assertEqual([os.path.basename(p) for p in written],
                             ["slide7_queries.png", "slide7_breakeven.png"])
            for png in written:
                self.assertEqual(os.path.dirname(png), folder)
                with open(png, "rb") as handle:
                    self.assertEqual(handle.read(8), b"\x89PNG\r\n\x1a\n")
