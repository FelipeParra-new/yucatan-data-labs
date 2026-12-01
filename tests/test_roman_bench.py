import csv
import os
import tempfile
import unittest

from benchmark import data_source, roman_bench


class TestRomanBench(unittest.TestCase):
    def test_small_run_covers_every_case_and_verifies_results(self):
        records = data_source.synthetic(total_rows=3000, seed=26)
        results = roman_bench.run(sizes=(300, 1000), repeats=1, records=records,
                                  source="prueba", log=lambda *a: None)
        cases = {(r["case"], r["structure"]) for r in results}
        expected = {
            ("exact_search", "hash"), ("exact_search", "avl"), ("exact_search", "linear"),
            ("autocomplete", "trie"), ("autocomplete", "linear"),
            ("fuzzy_d1", "trie_pruned"), ("fuzzy_d1", "linear"),
            ("fuzzy_d2", "trie_pruned"), ("fuzzy_d2", "linear"),
            ("build", "hash"), ("build", "trie"),
        }
        self.assertTrue(expected <= cases, expected - cases)
        # El AVL se mide una sola vez, en felipe_bench.
        self.assertNotIn(("build", "avl"), cases)
        for r in results:
            self.assertGreaterEqual(r["value"], 0)
        # La poda visita solo una parte del trie.
        fractions = [r["value"] for r in results if r["metric"] == "visited_fraction"]
        self.assertTrue(fractions)
        for f in fractions:
            self.assertLess(f, 1.0)

    def test_csv_has_the_shared_columns(self):
        results = [{"case": "c", "structure": "s", "n": 1, "metric": "query_s",
                    "value": 0.5, "estimated": 0, "source": "x"}]
        with tempfile.TemporaryDirectory() as folder:
            path = roman_bench.write_csv(results, os.path.join(folder, "roman.csv"))
            with open(path, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(tuple(rows[0].keys()), roman_bench.FIELDS)
        self.assertEqual(rows[0]["structure"], "s")


if __name__ == "__main__":
    unittest.main()
