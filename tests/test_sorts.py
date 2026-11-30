import random
import unittest

from core.sorts import (
    compare_by,
    compare_municipality_neighborhood,
    heap_sort,
    insertion_sort,
    merge_sort,
)

SEED = 26
ALL_SORTS = (insertion_sort, merge_sort, heap_sort)
STABLE_SORTS = (insertion_sort, merge_sort)


class FakeRecord:
    """Lo mínimo de un Record para probar el multi-clave."""

    def __init__(self, municipality, neighborhood, row):
        self.municipality = municipality
        self.neighborhood = neighborhood
        self.row = row  # posición original, para ver la estabilidad

    def __repr__(self):
        return "FakeRecord(%r, %r, %r)" % (self.municipality, self.neighborhood, self.row)


class IndexOnly:
    """Contenedor con solo len() y [] (como un arreglo propio)."""

    def __init__(self, items):
        self._items = items

    def __len__(self):
        return len(self._items)

    def __getitem__(self, i):
        return self._items[i]


def desc(a, b):
    return (a < b) - (a > b)


class TestAgainstSorted(unittest.TestCase):
    """Los mismos casos de la Activity 25, para los tres sorts."""

    def check(self, data):
        for sort in ALL_SORTS:
            with self.subTest(sort=sort.__name__, n=len(data)):
                self.assertEqual(sort(data), sorted(data))

    def test_empty(self):
        self.check([])

    def test_one_element(self):
        self.check([7])

    def test_two_elements(self):
        self.check([2, 1])

    def test_repeated(self):
        self.check([3, 1, 3, 3, 2, 1, 1, 2])

    def test_all_equal(self):
        self.check([5] * 30)

    def test_already_sorted(self):
        self.check(list(range(200)))

    def test_reverse_sorted(self):
        self.check(list(range(200, 0, -1)))

    def test_random_ints(self):
        rng = random.Random(SEED)
        self.check([rng.randint(-1000, 1000) for _ in range(1500)])

    def test_strings_with_leading_zeros(self):
        rng = random.Random(SEED)
        self.check(["%05d" % rng.randint(0, 99999) for _ in range(500)])


class TestCompareParameter(unittest.TestCase):
    def test_descending(self):
        data = [4, 1, 3, 1, 5]
        for sort in ALL_SORTS:
            with self.subTest(sort=sort.__name__):
                self.assertEqual(sort(data, desc), sorted(data, reverse=True))

    def test_input_is_not_modified(self):
        for sort in ALL_SORTS:
            data = [3, 2, 1]
            sort(data)
            self.assertEqual(data, [3, 2, 1], sort.__name__)

    def test_accepts_index_only_container(self):
        for sort in ALL_SORTS:
            with self.subTest(sort=sort.__name__):
                self.assertEqual(sort(IndexOnly([3, 1, 2])), [1, 2, 3])


class TestMultiKey(unittest.TestCase):
    def setUp(self):
        rng = random.Random(SEED)
        municipalities = ["Merida", "Kanasin", "Uman", "Progreso"]
        neighborhoods = ["Centro", "Altabrisa", "San Juan", "Itzimna", "Chuburna"]
        self.records = [
            FakeRecord(rng.choice(municipalities), rng.choice(neighborhoods), i)
            for i in range(400)
        ]
        self.expected_keys = sorted((r.municipality, r.neighborhood) for r in self.records)

    def keys(self, records):
        return [(r.municipality, r.neighborhood) for r in records]

    def test_all_sorts_order_by_municipality_then_neighborhood(self):
        for sort in ALL_SORTS:
            with self.subTest(sort=sort.__name__):
                result = sort(self.records, compare_municipality_neighborhood)
                self.assertEqual(self.keys(result), self.expected_keys)

    def test_compare_by_matches_handwritten_compare(self):
        cmp = compare_by(lambda r: r.municipality, lambda r: r.neighborhood)
        self.assertEqual(self.keys(merge_sort(self.records, cmp)), self.expected_keys)

    def test_stable_sorts_keep_original_order_on_ties(self):
        expected = sorted(self.records, key=lambda r: (r.municipality, r.neighborhood))
        for sort in STABLE_SORTS:
            with self.subTest(sort=sort.__name__):
                result = sort(self.records, compare_municipality_neighborhood)
                self.assertEqual([r.row for r in result], [r.row for r in expected])

    def test_two_passes_with_stable_sort_equal_one_multi_key_pass(self):
        by_neighborhood = compare_by(lambda r: r.neighborhood)
        by_municipality = compare_by(lambda r: r.municipality)
        for sort in STABLE_SORTS:
            with self.subTest(sort=sort.__name__):
                two_passes = sort(sort(self.records, by_neighborhood), by_municipality)
                self.assertEqual(self.keys(two_passes), self.expected_keys)

    def test_heap_sort_is_not_stable(self):
        # Evidencia para el reporte: heap sort revuelve los empates.
        by_municipality = compare_by(lambda r: r.municipality)
        result = heap_sort(self.records, by_municipality)
        stable = sorted(self.records, key=lambda r: r.municipality)
        self.assertEqual([r.municipality for r in result], [r.municipality for r in stable])
        self.assertNotEqual([r.row for r in result], [r.row for r in stable])


if __name__ == "__main__":
    unittest.main()
