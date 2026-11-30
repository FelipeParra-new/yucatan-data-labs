import math
import random
import unittest

from core.avl import AVLTree
from core.bst import BinarySearchTree

SEED = 26


def build(keys):
    tree = AVLTree()
    for k in keys:
        tree.insert(k, k)
    return tree


class TestEmpty(unittest.TestCase):
    def test_empty_tree(self):
        tree = AVLTree()
        self.assertEqual(tree.height(), 0)
        self.assertEqual(tree.range_query(1, 10), [])
        self.assertEqual(tree.search(1), [])
        self.assertTrue(tree.is_balanced())

    def test_single_node(self):
        tree = build([5])
        self.assertEqual(tree.height(), 1)
        self.assertEqual(tree.rotation_count(), 0)


class TestFourRotations(unittest.TestCase):
    """Cada caso con 3 nodos termina con 2 en la raíz y altura 2."""

    def check(self, keys, counter):
        tree = build(keys)
        self.assertEqual(tree.root.key, 2)
        self.assertEqual(tree.root.left.key, 1)
        self.assertEqual(tree.root.right.key, 3)
        self.assertEqual(tree.height(), 2)
        self.assertEqual(getattr(tree, counter), 1)
        self.assertEqual(tree.rotation_count(), 1)
        self.assertTrue(tree.is_balanced())

    def test_ll(self):
        self.check([3, 2, 1], "rotations_ll")

    def test_rr(self):
        self.check([1, 2, 3], "rotations_rr")

    def test_lr(self):
        self.check([3, 1, 2], "rotations_lr")

    def test_rl(self):
        self.check([1, 3, 2], "rotations_rl")


class TestSortedInput(unittest.TestCase):
    def test_height_after_inserting_1_to_1000(self):
        n = 1000
        tree = build(range(1, n + 1))
        self.assertTrue(tree.is_balanced())
        self.assertLessEqual(tree.height(), 1.44 * math.log2(n + 2))
        self.assertGreaterEqual(tree.height(), math.ceil(math.log2(n + 1)))
        self.assertEqual(tree.keys_in_order(), list(range(1, n + 1)))

    def test_avl_vs_bst_with_sorted_cps(self):
        cps = ["%05d" % (97000 + i) for i in range(2000)]
        bst, avl = BinarySearchTree(), AVLTree()
        for cp in cps:
            bst.insert(cp, cp)
            avl.insert(cp, cp)
        self.assertEqual(bst.height(), 2000)
        self.assertLessEqual(avl.height(), 12)
        # Construir el BST degenerado cuesta n(n-1)/2 comparaciones; el AVL, ~n log n.
        self.assertEqual(bst.comparisons, 2000 * 1999 // 2)
        self.assertLess(avl.comparisons, 2000 * 12)

    def test_reverse_sorted_input(self):
        tree = build(range(1000, 0, -1))
        self.assertTrue(tree.is_balanced())
        self.assertLessEqual(tree.height(), 1.44 * math.log2(1002))


class TestDuplicatesAndRanges(unittest.TestCase):
    def test_same_cp_keeps_all_records(self):
        tree = AVLTree()
        for name in ["Centro", "San Juan", "Santiago"]:
            tree.insert("97000", name)
        self.assertEqual(tree.search("97000"), ["Centro", "San Juan", "Santiago"])
        self.assertEqual(tree.key_count(), 1)
        self.assertEqual(tree.size(), 3)
        self.assertEqual(tree.height(), 1)

    def test_range_without_results_and_inverted(self):
        tree = build([10, 20, 30])
        self.assertEqual(tree.range_query(11, 19), [])
        self.assertEqual(tree.range_query(30, 10), [])

    def test_same_results_as_bst_on_random_data(self):
        rng = random.Random(SEED)
        bst, avl = BinarySearchTree(), AVLTree()
        for i in range(5000):
            cp = "%05d" % rng.randint(0, 99999)
            bst.insert(cp, i)
            avl.insert(cp, i)
        self.assertTrue(avl.is_balanced())
        self.assertEqual(avl.key_count(), bst.key_count())
        self.assertEqual(avl.keys_in_order(), bst.keys_in_order())
        for _ in range(200):
            a, b = rng.randint(0, 99999), rng.randint(0, 99999)
            low, high = "%05d" % min(a, b), "%05d" % max(a, b)
            self.assertEqual(avl.range_query(low, high), bst.range_query(low, high))

    def test_stays_balanced_on_every_insert(self):
        rng = random.Random(SEED)
        tree = AVLTree()
        for _ in range(300):
            tree.insert(rng.randint(0, 500), None)
            self.assertTrue(tree.is_balanced())


if __name__ == "__main__":
    unittest.main()
