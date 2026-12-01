"""Pruebas del arnés de Gabriel: forma del resultado y punto de equilibrio
(no los tiempos, que dependen de la máquina)."""

import random
import unittest

from benchmark import data_source
from benchmark import lru_bench
from benchmark.bench import (FIELDS, SEED, break_even, linear_autocomplete, linear_exact,
                             make_prefixes, normalized_pairs, print_summary, run, run_all)
from core.trie import Trie


def row(case, structure, n, metric, value, estimated=0):
    return {"case": case, "structure": structure, "n": n, "metric": metric,
            "value": value, "estimated": estimated, "source": "test"}


class TestBreakEven(unittest.TestCase):
    def test_build_divided_by_saving(self):
        rows, notes = break_even([
            row("exact", "HashTable", 100, "build_s", 2.0),
            row("exact", "HashTable", 100, "query_s", 0.5),
            row("exact", "linear", 100, "query_s", 4.5),
        ])
        found = {r["metric"]: r["value"] for r in rows}
        self.assertAlmostEqual(found["break_even_queries"], 2.0 / 4.0)
        self.assertAlmostEqual(found["speedup"], 9.0)
        self.assertEqual(notes, [])

    def test_slower_index_gives_no_number(self):
        rows, notes = break_even([
            row("exact", "HashTable", 100, "build_s", 2.0),
            row("exact", "HashTable", 100, "query_s", 3.0),
            row("exact", "linear", 100, "query_s", 3.0),
        ])
        self.assertEqual(rows, [])
        self.assertEqual(len(notes), 1)
        self.assertIn("nunca se paga", notes[0])

    def test_estimated_input_marks_output(self):
        rows, _ = break_even([
            row("range", "BST", 100, "build_s", 9.0, estimated=1),
            row("range", "BST", 100, "query_s", 0.1),
            row("range", "linear", 100, "query_s", 1.0),
        ])
        self.assertTrue(all(r["estimated"] == 1 for r in rows))

    def test_without_linear_baseline_nothing(self):
        rows, notes = break_even([row("sort", "merge_sort", 100, "sort_s", 1.0)])
        self.assertEqual((rows, notes), ([], []))


class TestLinearBaselines(unittest.TestCase):
    def setUp(self):
        self.rows = data_source.synthetic(total_rows=400, seed=SEED)

    def test_exact_finds_every_row_of_the_cp(self):
        cp = self.rows[10].cp
        found = linear_exact(self.rows, cp)
        self.assertTrue(found and all(r.cp == cp for r in found))
        self.assertEqual(linear_exact(self.rows, "00000"), [])

    def test_autocomplete_matches_trie(self):
        trie = Trie()
        for r in self.rows:
            trie.insert(r.neighborhood, r)
        pairs = normalized_pairs(self.rows)
        for prefix in make_prefixes(self.rows, 20, random.Random(SEED)) + ["zzz", ""]:
            self.assertEqual(trie.autocomplete(prefix, 10), linear_autocomplete(pairs, prefix, 10))


class TestRunSmall(unittest.TestCase):
    def test_own_cases(self):
        records = data_source.synthetic(total_rows=500, seed=SEED)
        results = run(sizes=(200, 500), repeats=1, records=records, source="test",
                      log=lambda *_: None)
        self.assertTrue(all(set(r) == set(FIELDS) for r in results))
        seen = {(r["case"], r["structure"], r["n"], r["metric"]) for r in results}
        for case, index in (("exact", "HashTable"), ("autocomplete", "Trie")):
            for n in (200, 500):
                self.assertIn((case, index, n, "build_s"), seen)
                self.assertIn((case, index, n, "query_s"), seen)
                self.assertIn((case, "linear", n, "query_s"), seen)

    def test_run_all_includes_felipe_and_break_even(self):
        records = data_source.synthetic(total_rows=300, seed=SEED)
        felipe_rows, results, _ = run_all(sizes=(300,), repeats=1, records=records,
                                          source="test", log=lambda *_: None)
        self.assertTrue(felipe_rows)
        cases = {r["case"] for r in results}
        self.assertTrue({"exact", "autocomplete", "range", "sort"} <= cases)
        self.assertTrue(any(r["metric"] == "break_even_queries" for r in results))

    def test_run_all_adds_lru_rows(self):
        records = data_source.synthetic(total_rows=300, seed=SEED)
        quiet = lambda *_: None
        _, with_lru, _ = run_all(sizes=(300,), repeats=1, records=records, source="test",
                                 with_felipe=False, log=quiet)
        _, without, _ = run_all(sizes=(300,), repeats=1, records=records, source="test",
                                with_felipe=False, with_lru=False, log=quiet)
        lru_rows = [r for r in with_lru if r["metric"] == "hit_rate"]
        # Las filas del LRU son las de lru_bench.run, sin cambios, con los FIELDS.
        self.assertEqual(lru_rows, lru_bench.run(sizes=(300,), records=records,
                                                 source="test", log=quiet))
        self.assertTrue(lru_rows)
        self.assertTrue(all(tuple(r) == FIELDS for r in lru_rows))
        self.assertTrue(all(r["structure"].startswith("lru_") for r in lru_rows))
        # Lo que el arnés ya medía no cambia: mismas filas medidas. speedup y
        # break_even_queries dependen de los tiempos de cada corrida y se dejan fuera.
        derived = ("hit_rate", "speedup", "break_even_queries")
        key = lambda r: (r["case"], r["structure"], r["n"], r["metric"])
        measured = lambda rows: [key(r) for r in rows if r["metric"] not in derived]
        self.assertEqual(measured(with_lru), measured(without))
        self.assertFalse(any(r["metric"] == "hit_rate" for r in without))

    def test_short_names_skip_autocomplete(self):
        records = data_source.synthetic(total_rows=200, seed=SEED)
        for r in records:
            r.neighborhood = "ab"
        self.assertEqual(make_prefixes(records, 5, random.Random(SEED)), [])
        lines = []
        results = run(sizes=(200,), repeats=1, records=records, source="test", log=lines.append)
        cases = {r["case"] for r in results}
        self.assertIn("exact", cases)
        self.assertNotIn("autocomplete", cases)
        self.assertTrue(any("se omite autocompletar" in line for line in lines))


class TestPrintSummary(unittest.TestCase):
    def test_zero_query_time_prints_dash(self):
        measured = [
            row("exact", "HashTable", 100, "build_s", 2.0),
            row("exact", "HashTable", 100, "query_s", 0.0),
            row("exact", "linear", 100, "query_s", 4.0),
        ]
        extra, notes = break_even(measured)
        lines = []
        print_summary(measured + extra, notes, log=lines.append)
        line = [l for l in lines if l.startswith("exact")][0]
        self.assertIn("—", line)
        self.assertIn("0", line)

    def test_normal_row_prints_speedup(self):
        measured = [
            row("exact", "HashTable", 100, "build_s", 2.0),
            row("exact", "HashTable", 100, "query_s", 0.5),
            row("exact", "linear", 100, "query_s", 4.5),
        ]
        extra, notes = break_even(measured)
        lines = []
        print_summary(measured + extra, notes, log=lines.append)
        self.assertTrue(any("9.0×" in l for l in lines))


if __name__ == "__main__":
    unittest.main()
