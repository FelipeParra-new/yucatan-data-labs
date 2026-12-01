"""Pruebas del arnés de Gabriel: forma del resultado y punto de equilibrio
(no los tiempos, que dependen de la máquina)."""

import csv
import os
import tempfile
import unittest

from benchmark import data_source
from benchmark import lru_bench
from benchmark import roman_bench
from benchmark.bench import (FIELDS, SEED, break_even, print_summary, run_all, write_csv)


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


class TestBuildSource(unittest.TestCase):
    """Cada consulta de Román se paga con la construcción que le toca."""

    def measured(self):
        return [
            row("build", "hash", 100, "build_s", 1.0),
            row("build", "trie", 100, "build_s", 3.0),
            row("range", "AVL", 100, "build_s", 5.0),
            row("range", "AVL", 100, "query_s", 0.1),
            row("range", "linear", 100, "query_s", 2.1),
            row("exact_search", "hash", 100, "query_s", 0.5),
            row("exact_search", "avl", 100, "query_s", 1.5),
            row("exact_search", "linear", 100, "query_s", 2.5),
            row("autocomplete", "trie", 100, "query_s", 1.0),
            row("autocomplete", "linear", 100, "query_s", 4.0),
            row("fuzzy_d1", "trie_pruned", 100, "query_s", 2.0),
            row("fuzzy_d1", "linear", 100, "query_s", 8.0),
            row("fuzzy_d2", "trie_pruned", 100, "query_s", 2.0),
            row("fuzzy_d2", "linear", 100, "query_s", 5.0),
        ]

    def test_each_structure_uses_its_build(self):
        rows, _ = break_even(self.measured())
        found = {(r["case"], r["structure"]): r["value"]
                 for r in rows if r["metric"] == "break_even_queries"}
        self.assertAlmostEqual(found[("exact_search", "hash")], 1.0 / 2.0)    # build/hash
        self.assertAlmostEqual(found[("exact_search", "avl")], 5.0 / 1.0)     # range/AVL
        self.assertAlmostEqual(found[("autocomplete", "trie")], 3.0 / 3.0)    # build/trie
        self.assertAlmostEqual(found[("fuzzy_d1", "trie_pruned")], 3.0 / 6.0)
        self.assertAlmostEqual(found[("fuzzy_d2", "trie_pruned")], 3.0 / 3.0)
        self.assertAlmostEqual(found[("range", "AVL")], 5.0 / 2.0)            # Felipe, su caso
        self.assertEqual(len(found), 6)

    def test_build_from_another_n_is_not_used(self):
        rows, _ = break_even([
            row("build", "hash", 200, "build_s", 1.0),
            row("exact_search", "hash", 100, "query_s", 0.5),
            row("exact_search", "linear", 100, "query_s", 2.5),
        ])
        self.assertEqual(rows, [])

    def test_notes_autocomplete_and_single_run_fuzzy(self):
        measured = self.measured() + [
            row("build", "trie", 50_000, "build_s", 3.0),
            row("fuzzy_d1", "trie_pruned", 50_000, "query_s", 2.0),
            row("fuzzy_d1", "linear", 50_000, "query_s", 8.0),
        ]
        _, notes = break_even(measured)
        self.assertTrue(any("cota superior" in n and "corte en k" in n for n in notes))
        fuzzy = [n for n in notes if n.startswith("fuzzy")]
        self.assertEqual(len(fuzzy), 1)
        self.assertIn("50,000", fuzzy[0])
        self.assertNotIn("n = 100", fuzzy[0])
        self.assertIn("1 corrida", fuzzy[0])

    def test_no_notes_without_those_cases(self):
        _, notes = break_even([
            row("range", "AVL", 100, "build_s", 5.0),
            row("range", "AVL", 100, "query_s", 0.1),
            row("range", "linear", 100, "query_s", 2.1),
        ])
        self.assertEqual(notes, [])

    def test_summary_shows_build_from_source(self):
        measured = self.measured()
        extra, notes = break_even(measured)
        lines = []
        print_summary(measured + extra, notes, log=lines.append)
        line = [l for l in lines if l.startswith("exact_search") and " avl " in l][0]
        self.assertIn("5000.000 ms", line)      # el build_s de range/AVL
        self.assertTrue(any(l.startswith("Ojo: autocomplete") for l in lines))


class TestRunSmall(unittest.TestCase):
    def setUp(self):
        self.records = data_source.synthetic(total_rows=300, seed=SEED)
        self.quiet = lambda *_: None

    def test_run_all_includes_felipe_roman_lru_and_break_even(self):
        felipe_rows, results, _ = run_all(sizes=(300,), repeats=1, records=self.records,
                                          source="test", log=self.quiet)
        self.assertTrue(felipe_rows)
        cases = {r["case"] for r in results}
        self.assertTrue({"range", "sort", "exact_search", "autocomplete", "fuzzy_d1",
                         "fuzzy_d2", "build", "biased"} <= cases)
        # Los casos propios que medía el arnés ya no existen.
        self.assertNotIn("exact", cases)
        self.assertTrue(any(r["metric"] == "break_even_queries" for r in results))

    def test_roman_rows_enter_unchanged(self):
        _, results, _ = run_all(sizes=(300,), repeats=1, records=self.records, source="test",
                                with_felipe=False, with_lru=False, log=self.quiet)
        roman = roman_bench.run(sizes=(300,), repeats=1, records=self.records, source="test",
                                log=self.quiet)
        key = lambda r: (r["case"], r["structure"], r["n"], r["metric"], r["estimated"],
                         r["source"])
        derived = ("speedup", "break_even_queries")
        # Mismas filas y en el mismo orden; los valores son tiempos de otra corrida.
        self.assertEqual([key(r) for r in results if r["metric"] not in derived],
                         [key(r) for r in roman])

    def test_run_all_adds_lru_rows(self):
        _, with_lru, _ = run_all(sizes=(300,), repeats=1, records=self.records, source="test",
                                 with_felipe=False, log=self.quiet)
        _, without, _ = run_all(sizes=(300,), repeats=1, records=self.records, source="test",
                                with_felipe=False, with_lru=False, log=self.quiet)
        lru_rows = [r for r in with_lru if r["metric"] == "hit_rate"]
        # Las filas del LRU son las de lru_bench.run, sin cambios, con los FIELDS.
        self.assertEqual(lru_rows, lru_bench.run(sizes=(300,), records=self.records,
                                                 source="test", log=self.quiet))
        self.assertTrue(lru_rows)
        self.assertTrue(all(tuple(r) == FIELDS for r in lru_rows))
        # Lo demás no cambia: mismas filas medidas. speedup y break_even_queries
        # dependen de los tiempos de cada corrida y se dejan fuera.
        derived = ("hit_rate", "speedup", "break_even_queries")
        key = lambda r: (r["case"], r["structure"], r["n"], r["metric"])
        measured = lambda rows: [key(r) for r in rows if r["metric"] not in derived]
        self.assertEqual(measured(with_lru), measured(without))
        self.assertFalse(any(r["metric"] == "hit_rate" for r in without))


class TestCsvRoundTrip(unittest.TestCase):
    def test_write_and_read_back(self):
        records = data_source.synthetic(total_rows=300, seed=SEED)
        _, results, _ = run_all(sizes=(300,), repeats=1, records=records, source="test",
                                with_felipe=False, log=lambda *_: None)
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(results, os.path.join(tmp, "sub", "bench.csv"))
            with open(path, encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                header = tuple(reader.fieldnames)
                back = list(reader)
        self.assertEqual(header, FIELDS)
        self.assertEqual(len(back), len(results))
        hits = [r for r in back if r["metric"] == "hit_rate"]
        self.assertTrue(hits)
        self.assertTrue(all(r["structure"].startswith("lru_") for r in hits))
        self.assertTrue(all(0.0 <= float(r["value"]) <= 1.0 for r in hits))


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
