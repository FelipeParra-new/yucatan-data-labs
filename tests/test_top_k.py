import random
import unittest

from core.top_k import (
    compare_count_then_name,
    top_k,
    top_k_by_sorting,
    top_municipalities,
)

SEED = 26


class TestEdgeCases(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(top_k([], 5), [])
        self.assertEqual(top_k_by_sorting([], 5), [])

    def test_k_zero_or_negative(self):
        self.assertEqual(top_k([3, 1, 2], 0), [])
        self.assertEqual(top_k([3, 1, 2], -1), [])

    def test_k_greater_than_n_returns_all_sorted(self):
        self.assertEqual(top_k([3, 1, 2], 10), [3, 2, 1])
        self.assertEqual(top_k_by_sorting([3, 1, 2], 10), [3, 2, 1])

    def test_k_equal_to_n(self):
        self.assertEqual(top_k([5, 9, 1], 3), [9, 5, 1])

    def test_k_one(self):
        self.assertEqual(top_k([4, 8, 2, 8], 1), [8])

    def test_input_is_not_modified(self):
        data = [3, 1, 2]
        top_k(data, 2)
        self.assertEqual(data, [3, 1, 2])


class TestAgainstSorted(unittest.TestCase):
    def test_random_ints_match_sorted(self):
        rng = random.Random(SEED)
        data = [rng.randint(0, 10000) for _ in range(5000)]
        for k in (1, 5, 10, 100, 5000):
            with self.subTest(k=k):
                expected = sorted(data, reverse=True)[:k]
                self.assertEqual(top_k(data, k), expected)
                self.assertEqual(top_k_by_sorting(data, k), expected)

    def test_repeated_values(self):
        data = [2, 2, 2, 1, 1, 3]
        self.assertEqual(top_k(data, 4), [3, 2, 2, 2])


class TestMunicipalities(unittest.TestCase):
    def test_top_municipalities_by_neighborhood_count(self):
        counts = [(120, "Kanasin"), (850, "Merida"), (45, "Progreso"),
                  (60, "Uman"), (30, "Conkal")]
        self.assertEqual(top_municipalities(counts, 3),
                         [(850, "Merida"), (120, "Kanasin"), (60, "Uman")])

    def test_ties_break_alphabetically_and_are_deterministic(self):
        counts = [(10, "Uman"), (10, "Conkal"), (10, "Kanasin"), (5, "Progreso")]
        self.assertEqual(top_municipalities(counts, 2), [(10, "Conkal"), (10, "Kanasin")])

    def test_heap_and_sorting_agree_with_ties(self):
        rng = random.Random(SEED)
        counts = [(rng.randint(1, 50), "Mun%04d" % i) for i in range(2500)]
        for k in (1, 10, 50, 3000):
            with self.subTest(k=k):
                self.assertEqual(top_k(counts, k, compare_count_then_name),
                                 top_k_by_sorting(counts, k, compare_count_then_name))


if __name__ == "__main__":
    unittest.main()
