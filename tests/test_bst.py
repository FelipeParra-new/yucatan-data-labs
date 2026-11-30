import random
import unittest

from core.bst import BinarySearchTree

SEED = 26


def linear_range(pairs, low, high):
    """Fuerza bruta: filtra (cp, record) y los ordena por CP de forma estable."""
    hits = [p for p in pairs if low <= p[0] <= high]
    hits.sort(key=lambda p: p[0])
    return [p[1] for p in hits]


class TestEmptyTree(unittest.TestCase):
    def setUp(self):
        self.tree = BinarySearchTree()

    def test_range_on_empty(self):
        self.assertEqual(self.tree.range_query("97000", "97299"), [])

    def test_search_on_empty(self):
        self.assertEqual(self.tree.search("97000"), [])

    def test_height_on_empty(self):
        self.assertEqual(self.tree.height(), 0)

    def test_sizes_on_empty(self):
        self.assertEqual(self.tree.size(), 0)
        self.assertEqual(self.tree.key_count(), 0)
        self.assertTrue(self.tree.is_empty())


class TestInsertAndSearch(unittest.TestCase):
    def setUp(self):
        self.tree = BinarySearchTree()
        self.tree.insert("97000", "Centro")
        self.tree.insert("97130", "Montes de Ame")
        self.tree.insert("97050", "Garcia Gineres")

    def test_search_existing(self):
        self.assertEqual(self.tree.search("97050"), ["Garcia Gineres"])

    def test_search_missing(self):
        self.assertEqual(self.tree.search("99999"), [])
        self.assertFalse(self.tree.contains("99999"))

    def test_same_cp_keeps_all_neighborhoods_in_order(self):
        self.tree.insert("97000", "San Juan")
        self.tree.insert("97000", "Santiago")
        self.assertEqual(self.tree.search("97000"), ["Centro", "San Juan", "Santiago"])
        self.assertEqual(self.tree.key_count(), 3)
        self.assertEqual(self.tree.size(), 5)

    def test_height_single_node(self):
        tree = BinarySearchTree()
        tree.insert("97000", "Centro")
        self.assertEqual(tree.height(), 1)


class TestRangeQuery(unittest.TestCase):
    def setUp(self):
        self.tree = BinarySearchTree()
        for cp, name in [("97050", "B"), ("97000", "A"), ("97300", "E"),
                         ("97130", "C"), ("97299", "D"), ("97000", "A2")]:
            self.tree.insert(cp, name)

    def test_range_inclusive_both_ends(self):
        self.assertEqual(self.tree.range_query("97000", "97299"),
                         ["A", "A2", "B", "C", "D"])

    def test_range_single_key(self):
        self.assertEqual(self.tree.range_query("97130", "97130"), ["C"])

    def test_range_without_results(self):
        self.assertEqual(self.tree.range_query("97131", "97298"), [])
        self.assertEqual(self.tree.range_query("10000", "20000"), [])
        self.assertEqual(self.tree.range_query("98000", "99999"), [])

    def test_inverted_range(self):
        self.assertEqual(self.tree.range_query("97299", "97000"), [])

    def test_range_covering_everything(self):
        self.assertEqual(len(self.tree.range_query("00000", "99999")), 6)


class TestLeadingZeros(unittest.TestCase):
    def test_string_cps_with_leading_zeros_sort_numerically(self):
        tree = BinarySearchTree()
        for cp in ["10000", "06700", "01000", "97000"]:
            tree.insert(cp, cp)
        self.assertEqual(tree.keys_in_order(), ["01000", "06700", "10000", "97000"])
        self.assertEqual(tree.range_query("01000", "09999"), ["01000", "06700"])


class TestAgainstLinearFilter(unittest.TestCase):
    def test_random_ranges_match_brute_force(self):
        rng = random.Random(SEED)
        pairs = []
        tree = BinarySearchTree()
        for i in range(3000):
            cp = "%05d" % rng.randint(0, 99999)
            pairs.append((cp, i))
            tree.insert(cp, i)
        for _ in range(200):
            a = rng.randint(0, 99999)
            b = rng.randint(0, 99999)
            low, high = "%05d" % min(a, b), "%05d" % max(a, b)
            self.assertEqual(tree.range_query(low, high), linear_range(pairs, low, high))

    def test_int_keys_also_work(self):
        rng = random.Random(SEED)
        data = [rng.randint(0, 1000) for _ in range(500)]
        tree = BinarySearchTree()
        for x in data:
            tree.insert(x, x)
        self.assertEqual(tree.range_query(100, 200),
                         [x for x in sorted(data) if 100 <= x <= 200])


class TestDegenerateTree(unittest.TestCase):
    def test_sorted_input_degenerates_to_a_list(self):
        tree = BinarySearchTree()
        n = 1000
        for i in range(n):
            tree.insert(i, i)
        self.assertEqual(tree.height(), n)
        self.assertEqual(tree.comparisons, n * (n - 1) // 2)

    def test_deep_tree_does_not_hit_recursion_limit(self):
        tree = BinarySearchTree()
        n = 5000  # más que el límite de recursión por defecto (1000)
        for i in range(n):
            tree.insert(i, i)
        self.assertEqual(tree.height(), n)
        self.assertEqual(tree.range_query(4990, 10000), list(range(4990, 5000)))
        self.assertEqual(tree.search(4999), [4999])
        self.assertEqual(len(tree.keys_in_order()), n)


if __name__ == "__main__":
    unittest.main()
