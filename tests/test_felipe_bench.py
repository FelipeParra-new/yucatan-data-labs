"""Prueba de humo del benchmark de Felipe: corre en chico y revisa la forma
del resultado (no los tiempos, que dependen de la máquina)."""

import unittest

from benchmark import data_source
from benchmark.felipe_bench import FIELDS, degenerate_bst_stats, run
from core.bst import BinarySearchTree


class TestDegenerateStats(unittest.TestCase):
    def test_matches_real_bst_with_sorted_cps_and_duplicates(self):
        rows = data_source.synthetic(total_rows=800, seed=26)
        tree = BinarySearchTree()
        for r in rows:
            tree.insert(r.cp, r)
        comparisons, distinct = degenerate_bst_stats(rows)
        self.assertEqual(comparisons, tree.comparisons)
        self.assertEqual(distinct, tree.key_count())
        self.assertEqual(distinct, tree.height())


class TestSyntheticData(unittest.TestCase):
    def test_shape_like_sepomex(self):
        rows = data_source.synthetic(seed=26)
        self.assertEqual(len(rows), 145_000)
        cps = [r.cp for r in rows]
        self.assertEqual(cps, sorted(cps))  # en orden, como el archivo
        self.assertTrue(all(len(cp) == 5 for cp in cps[:100]))
        self.assertGreater(len(set(cps)), 25_000)

    def test_is_deterministic(self):
        a = data_source.synthetic(total_rows=500, seed=26)
        b = data_source.synthetic(total_rows=500, seed=26)
        self.assertEqual([(r.cp, r.neighborhood) for r in a], [(r.cp, r.neighborhood) for r in b])


class TestRunSmall(unittest.TestCase):
    def test_run_produces_every_case(self):
        records = data_source.synthetic(total_rows=600, seed=26)
        results = run(sizes=(300, 600), repeats=1, records=records, source="test", log=lambda *_: None)
        self.assertTrue(all(set(r) == set(FIELDS) for r in results))
        seen = {(r["case"], r["structure"]) for r in results}
        for expected in [("range", "AVL"), ("range", "BST"), ("range", "linear"),
                         ("sort", "merge_sort"), ("sort", "heap_sort"), ("sort", "insertion_sort"),
                         ("sort_shuffled", "insertion_sort"),
                         ("top_k_municipalities", "heap"), ("top_k_scaling", "sort_all")]:
            self.assertIn(expected, seen)
        avl_height = [r["value"] for r in results
                      if r["structure"] == "AVL" and r["metric"] == "height" and r["n"] == 600][0]
        bst_height = [r["value"] for r in results
                      if r["structure"] == "BST" and r["metric"] == "height" and r["n"] == 600][0]
        self.assertLess(avl_height, bst_height)


if __name__ == "__main__":
    unittest.main()
