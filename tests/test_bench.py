"""Punto de equilibrio y una corrida chica del arnés (Gabriel)."""

import os
import tempfile
import unittest

from benchmark.bench import breakeven_queries, loglog_slope, run, write_csv


class Rec:
    def __init__(self, cp, neighborhood, municipality, state, office):
        self.cp = cp
        self.neighborhood = neighborhood
        self.municipality = municipality
        self.state = state
        self.office = office


def sample_rows():
    rows = []
    i = 0
    while i < 40:
        rows.append(Rec(
            "%05d" % (97000 + i),
            "Colonia %d" % (i % 5),
            "Municipio %02d" % (i % 8),
            "Yucatán",
            "%05d" % (97000 + (i % 8) // 2),
        ))
        i += 1
    return rows


class BenchTests(unittest.TestCase):
    def test_breakeven_pays_off_when_the_index_is_faster(self):
        # 1 s de construcción, 0.01 s contra 0.05 s por consulta → 25 consultas.
        self.assertEqual(breakeven_queries(1.0, 0.01, 0.05), 25.0)

    def test_breakeven_is_none_when_the_index_is_not_faster(self):
        self.assertIsNone(breakeven_queries(1.0, 0.05, 0.01))
        self.assertIsNone(breakeven_queries(1.0, 0.05, 0.05))
        self.assertIsNone(breakeven_queries(None, 0.01, 0.05))

    def test_loglog_slope_of_a_linear_series_is_one(self):
        slope = loglog_slope(1000, 0.002, 10000, 0.02)
        self.assertAlmostEqual(slope, 1.0, places=6)
        self.assertIsNone(loglog_slope(0, 1, 10, 2))

    def test_small_run_writes_csv_and_breakeven(self):
        results = run(records=sample_rows(), sizes=(20, 40), repeats=1, queries=5,
                      source="prueba", log=lambda *_args: None)
        cases = set()
        metrics = set()
        for row in results:
            cases.add(row["case"])
            metrics.add((row["case"], row["metric"]))
        self.assertIn("exact", cases)
        self.assertIn("autocomplete", cases)
        self.assertIn("range", cases)
        self.assertIn("graph", cases)
        self.assertIn("lru", cases)
        self.assertIn(("exact", "query_s"), metrics)
        self.assertIn(("exact", "build_s"), metrics)
        self.assertIn(("lru", "hit_rate"), metrics)
        for row in results:
            if row["metric"] == "hit_rate":
                self.assertGreaterEqual(row["value"], 0.0)
                self.assertLessEqual(row["value"], 1.0)
        folder = tempfile.mkdtemp()
        path = write_csv(results, os.path.join(folder, "gabriel.csv"))
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as handle:
            header = handle.readline().strip()
        self.assertEqual(header, "case,structure,n,metric,value,estimated,source")


if __name__ == "__main__":
    unittest.main()
