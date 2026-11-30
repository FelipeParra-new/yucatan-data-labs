import unittest

from core.dynamic_array import DynamicArray


class TestDynamicArray(unittest.TestCase):
    def test_empty(self):
        arr = DynamicArray()
        self.assertEqual(arr.size(), 0)
        self.assertEqual(len(arr), 0)
        self.assertIsNone(arr.get(0))
        self.assertEqual(list(arr), [])

    def test_append_and_get(self):
        arr = DynamicArray()
        for i in range(5):
            arr.append(i * 10)
        self.assertEqual(arr.size(), 5)
        self.assertEqual(arr.get(0), 0)
        self.assertEqual(arr.get(4), 40)

    def test_get_out_of_range_returns_none(self):
        arr = DynamicArray()
        arr.append("a")
        self.assertIsNone(arr.get(1))
        self.assertIsNone(arr.get(-1))
        self.assertIsNone(arr.get(1000))

    def test_grows_by_doubling_and_keeps_order(self):
        arr = DynamicArray(capacity=2)
        for i in range(1000):
            arr.append(i)
        self.assertEqual(arr.size(), 1000)
        self.assertEqual(arr.capacity(), 1024)  # 2 -> 4 -> ... -> 1024
        for i in range(1000):
            self.assertEqual(arr.get(i), i)

    def test_sequence_protocol(self):
        arr = DynamicArray()
        for ch in "abc":
            arr.append(ch)
        self.assertEqual(len(arr), 3)
        self.assertEqual(arr[0], "a")
        self.assertEqual(arr[2], "c")
        self.assertEqual(list(arr), ["a", "b", "c"])
        with self.assertRaises(IndexError):
            arr[3]

    def test_can_store_none_and_duplicates(self):
        arr = DynamicArray()
        arr.append(None)
        arr.append(7)
        arr.append(7)
        self.assertEqual(arr.size(), 3)
        self.assertEqual(list(arr), [None, 7, 7])

    def test_invalid_initial_capacity(self):
        arr = DynamicArray(capacity=0)
        arr.append(1)
        self.assertEqual(arr.get(0), 1)

    def test_works_with_felipes_sorts_and_heap(self):
        # Contrato: los sorts y heapify leen con len(data) y data[i].
        # Se salta si el módulo de Felipe todavía no está en esta rama.
        try:
            from core.sorts import merge_sort
        except ImportError:
            self.skipTest("core.sorts aún no está en esta rama")
        arr = DynamicArray()
        for x in [5, 2, 9, 1]:
            arr.append(x)
        self.assertEqual(merge_sort(arr), [1, 2, 5, 9])


if __name__ == "__main__":
    unittest.main()
