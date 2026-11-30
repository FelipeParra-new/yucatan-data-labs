import os
import random
import unittest

from core.fuzzy import FuzzyStats, edit_distance, fuzzy_scan, fuzzy_search
from core.record import Record, load_records
from core.trie import Trie

SEED = 26


def rec(name, cp="97000"):
    return Record(cp, name, "Colonia", "Mérida", "Yucatán", "Mérida", "Urbano", "97001")


def build(names):
    trie = Trie()
    records = []
    for i, name in enumerate(names):
        r = rec(name, "%05d" % i)
        trie.insert(name, r)
        records.append(r)
    return trie, records


def found(results):
    return [(d, r.neighborhood) for d, r in results]


class TestEditDistance(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(edit_distance("", ""), 0)
        self.assertEqual(edit_distance("abc", "abc"), 0)
        self.assertEqual(edit_distance("", "abc"), 3)
        self.assertEqual(edit_distance("abc", ""), 3)
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(edit_distance("garcis", "garcia"), 1)
        self.assertEqual(edit_distance("flaw", "lawn"), 2)

    def test_symmetric(self):
        self.assertEqual(edit_distance("merida", "mrida"), edit_distance("mrida", "merida"))


class TestFuzzySearch(unittest.TestCase):
    def test_garcis_finds_garcia(self):
        trie, _ = build(["Garcia", "Garcia Gineres", "Centro", "Montejo"])
        self.assertEqual(found(fuzzy_search(trie, "Garcis", 1)), [(1, "Garcia")])

    def test_exact_first_then_by_distance(self):
        trie, _ = build(["Mérida", "Merina", "Merid", "Medina"])
        results = found(fuzzy_search(trie, "merida", 2))
        self.assertEqual(results[0], (0, "Mérida"))
        distances = [d for d, _ in results]
        self.assertEqual(distances, sorted(distances))

    def test_accents_and_case_ignored(self):
        trie, _ = build(["Mérida"])
        self.assertEqual(found(fuzzy_search(trie, "MERIDA", 0)), [(0, "Mérida")])
        self.assertEqual(found(fuzzy_search(trie, "Merída", 0)), [(0, "Mérida")])

    def test_tolerance_zero_is_exact(self):
        trie, _ = build(["Centro", "Centra"])
        self.assertEqual(found(fuzzy_search(trie, "centro", 0)), [(0, "Centro")])

    def test_tolerance_limits_results(self):
        trie, _ = build(["Centro"])
        self.assertEqual(fuzzy_search(trie, "cxntrx", 1), [])
        self.assertEqual(found(fuzzy_search(trie, "cxntrx", 2)), [(2, "Centro")])

    def test_insertion_and_deletion(self):
        trie, _ = build(["Montejo"])
        self.assertEqual(len(fuzzy_search(trie, "montejoo", 1)), 1)   # sobra una
        self.assertEqual(len(fuzzy_search(trie, "monejo", 1)), 1)     # falta una

    def test_empty_trie_and_bad_arguments(self):
        trie = Trie()
        self.assertEqual(fuzzy_search(trie, "a", 2), [])
        trie, _ = build(["Centro"])
        self.assertEqual(fuzzy_search(trie, "centro", -1), [])
        self.assertEqual(fuzzy_search(trie, "centro", 1, k=0), [])
        self.assertEqual(fuzzy_search(trie, "zzzzzzzzzz", 1), [])

    def test_non_integer_arguments_return_empty_instead_of_crashing(self):
        trie, records = build(["Centro"])
        for bad in (1.5, None, "1", True, [1]):
            self.assertEqual(fuzzy_search(trie, "centro", bad), [], repr(bad))
            self.assertEqual(fuzzy_scan(records, "centro", bad), [], repr(bad))
        for bad_k in (1.5, "2", True):
            self.assertEqual(fuzzy_search(trie, "centro", 1, k=bad_k), [], repr(bad_k))
            self.assertEqual(fuzzy_scan(records, "centro", 1, k=bad_k), [], repr(bad_k))
        # Con enteros válidos sigue funcionando.
        self.assertEqual(len(fuzzy_search(trie, "centro", 1, k=1)), 1)

    def test_empty_query_matches_only_short_names(self):
        trie, _ = build(["Ab", "Centro"])
        self.assertEqual(found(fuzzy_search(trie, "", 2)), [(2, "Ab")])

    def test_k_limits_and_keeps_closest(self):
        trie, _ = build(["Centro", "Centra", "Centru", "Cantro"])
        results = fuzzy_search(trie, "centro", 1, k=2)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0], (0, results[0][1]))
        self.assertEqual(results[0][1].neighborhood, "Centro")

    def test_same_name_several_postal_codes(self):
        trie, _ = build(["Centro", "Centro", "Centro"])
        self.assertEqual(len(fuzzy_search(trie, "centrp", 1)), 3)

    def test_pruning_visits_far_fewer_nodes_than_the_trie_has(self):
        rng = random.Random(SEED)
        letters = "abcdefghijklmnopqrstuvwxyz"
        names = []
        for _ in range(2000):
            names.append("".join(letters[rng.randrange(26)] for _ in range(rng.randrange(5, 12))))
        trie, _ = build(names)
        stats = FuzzyStats()
        fuzzy_search(trie, names[0], 1, stats=stats)
        self.assertLess(stats.visited, trie.node_count() // 4)

    def test_matches_linear_scan_on_random_names(self):
        rng = random.Random(SEED)
        letters = "abcde"  # alfabeto chico: muchas coincidencias y empates
        names = []
        for _ in range(300):
            names.append("".join(letters[rng.randrange(5)] for _ in range(rng.randrange(1, 8))))
        trie, records = build(names)
        for _ in range(40):
            query = "".join(letters[rng.randrange(5)] for _ in range(rng.randrange(0, 8)))
            for tol in (0, 1, 2):
                a = fuzzy_search(trie, query, tol)
                b = fuzzy_scan(records, query, tol)
                key = lambda pair: (pair[0], pair[1].cp)
                self.assertEqual(sorted(map(key, a)), sorted(map(key, b)), (query, tol))

    def test_real_catalog_if_present(self):
        path = os.path.join(os.path.dirname(__file__), "..", "data", "CPdescarga.txt")
        if not os.path.exists(path):
            self.skipTest("data/CPdescarga.txt no está")
        records = load_records(path, 20000)
        trie = Trie()
        for i in range(len(records)):
            trie.insert(records[i].neighborhood, records[i])
        a = fuzzy_search(trie, "centrp", 1)
        b = fuzzy_scan(records, "centrp", 1)
        self.assertEqual(len(a), len(b))
        self.assertGreater(len(a), 0)


if __name__ == "__main__":
    unittest.main()
