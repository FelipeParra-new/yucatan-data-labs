import random
import unittest

from core.heap import MinHeap

SEED = 26


def drain(heap):
    """Saca todo el heap y regresa la lista de prioridades en orden de salida."""
    out = []
    item = heap.pop()
    while item is not None:
        out.append(item[0])
        item = heap.pop()
    return out


class TestMinHeapEmpty(unittest.TestCase):
    def test_pop_empty_returns_none(self):
        self.assertIsNone(MinHeap().pop())

    def test_peek_empty_returns_none(self):
        self.assertIsNone(MinHeap().peek())

    def test_size_empty(self):
        heap = MinHeap()
        self.assertEqual(heap.size(), 0)
        self.assertTrue(heap.is_empty())
        self.assertEqual(len(heap), 0)

    def test_pop_after_emptying(self):
        heap = MinHeap()
        heap.push(1, "a")
        heap.pop()
        self.assertIsNone(heap.pop())
        self.assertEqual(heap.size(), 0)


class TestMinHeapBasic(unittest.TestCase):
    def test_single_element(self):
        heap = MinHeap()
        heap.push(5, "x")
        self.assertEqual(heap.peek(), (5, "x"))
        self.assertEqual(heap.size(), 1)
        self.assertEqual(heap.pop(), (5, "x"))
        self.assertTrue(heap.is_empty())

    def test_peek_does_not_remove(self):
        heap = MinHeap()
        heap.push(3, "c")
        heap.push(1, "a")
        self.assertEqual(heap.peek(), (1, "a"))
        self.assertEqual(heap.size(), 2)

    def test_values_travel_with_priority(self):
        heap = MinHeap()
        heap.push(97000, "Centro")
        heap.push(97130, "Montes de Ame")
        heap.push(97050, "Garcia Gineres")
        self.assertEqual(heap.pop(), (97000, "Centro"))
        self.assertEqual(heap.pop(), (97050, "Garcia Gineres"))
        self.assertEqual(heap.pop(), (97130, "Montes de Ame"))

    def test_values_are_never_compared(self):
        # Prioridades iguales con valores no comparables: no debe tronar.
        heap = MinHeap()
        heap.push(1, {"a": 1})
        heap.push(1, object())
        heap.push(0, None)
        self.assertEqual(heap.pop()[0], 0)
        self.assertEqual(heap.pop()[0], 1)
        self.assertEqual(heap.pop()[0], 1)


class TestMinHeapAgainstSorted(unittest.TestCase):
    """Mismos casos que la Activity 25: vacío, uno, repetidos y aleatorio."""

    def check(self, data):
        heap = MinHeap()
        for x in data:
            heap.push(x)
        self.assertEqual(drain(heap), sorted(data))

    def test_empty_list(self):
        self.check([])

    def test_one_element(self):
        self.check([42])

    def test_repeated(self):
        self.check([3, 1, 3, 3, 2, 1, 1, 2])

    def test_all_equal(self):
        self.check([7] * 20)

    def test_already_sorted(self):
        self.check(list(range(100)))

    def test_reverse_sorted(self):
        self.check(list(range(100, 0, -1)))

    def test_random_with_seed(self):
        rng = random.Random(SEED)
        data = [rng.randint(0, 99999) for _ in range(5000)]
        self.check(data)

    def test_grows_past_initial_capacity(self):
        heap = MinHeap(capacity=1)
        for x in range(50, 0, -1):
            heap.push(x)
        self.assertEqual(heap.size(), 50)
        self.assertEqual(drain(heap), list(range(1, 51)))


class TestMinHeapInterleaved(unittest.TestCase):
    def test_push_pop_mixed(self):
        rng = random.Random(SEED)
        heap = MinHeap()
        reference = []
        for _ in range(2000):
            if reference and rng.random() < 0.4:
                expected = min(reference)
                reference.remove(expected)
                self.assertEqual(heap.pop()[0], expected)
            else:
                x = rng.randint(0, 1000)
                heap.push(x)
                reference.append(x)
            self.assertEqual(heap.size(), len(reference))


class TestMinHeapCompare(unittest.TestCase):
    def test_max_heap_with_inverted_compare(self):
        def desc(a, b):
            return (a < b) - (a > b)

        heap = MinHeap(compare=desc)
        data = [5, 1, 9, 3, 9, 0]
        for x in data:
            heap.push(x)
        self.assertEqual(drain(heap), sorted(data, reverse=True))

    def test_multi_key_compare(self):
        # (municipio, colonia): municipio primero, colonia si empata.
        def by_municipality_neighborhood(a, b):
            if a[0] != b[0]:
                return -1 if a[0] < b[0] else 1
            if a[1] != b[1]:
                return -1 if a[1] < b[1] else 1
            return 0

        keys = [("Merida", "Centro"), ("Kanasin", "Centro"),
                ("Merida", "Alemán"), ("Kanasin", "Altabrisa")]
        heap = MinHeap(compare=by_municipality_neighborhood)
        for k in keys:
            heap.push(k)
        self.assertEqual(drain(heap), sorted(keys))


class TestHeapify(unittest.TestCase):
    def test_heapify_empty(self):
        heap = MinHeap.heapify([])
        self.assertTrue(heap.is_empty())
        self.assertIsNone(heap.pop())
        heap.push(1)  # debe poder crecer después
        self.assertEqual(heap.pop(), (1, None))

    def test_heapify_matches_sorted(self):
        rng = random.Random(SEED)
        data = [rng.randint(-500, 500) for _ in range(1000)]
        self.assertEqual(drain(MinHeap.heapify(data)), sorted(data))

    def test_heapify_with_values(self):
        heap = MinHeap.heapify([3, 1, 2], ["c", "a", "b"])
        self.assertEqual(heap.pop(), (1, "a"))
        self.assertEqual(heap.pop(), (2, "b"))
        self.assertEqual(heap.pop(), (3, "c"))

    def test_heapify_does_not_modify_input(self):
        data = [4, 2, 3, 1]
        MinHeap.heapify(data)
        self.assertEqual(data, [4, 2, 3, 1])


if __name__ == "__main__":
    unittest.main()
