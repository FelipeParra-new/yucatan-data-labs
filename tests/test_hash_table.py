import unittest

from core.hash_table import HashTable


class TestHashTable(unittest.TestCase):
    def test_put_and_get(self):
        table = HashTable()
        table.put("97000", "centro")
        self.assertEqual(table.get("97000"), ["centro"])

    def test_missing_key(self):
        table = HashTable()
        self.assertEqual(table.get("00000"), [])

    def test_same_key_keeps_every_value(self):
        table = HashTable()
        table.put("97000", "centro")
        table.put("97000", "santa ana")
        self.assertEqual(table.get("97000"), ["centro", "santa ana"])
        self.assertEqual(table.size(), 1)

    def test_get_returns_a_copy(self):
        table = HashTable()
        table.put("97000", "centro")
        table.get("97000").append("intruder")
        self.assertEqual(table.get("97000"), ["centro"])

    def test_forced_collisions(self):
        table = HashTable(capacity=2, max_load=1000)
        for i in range(10):
            table.put(str(i), i)
        self.assertEqual(table.capacity, 2)
        self.assertGreaterEqual(table.max_chain_length(), 5)
        for i in range(10):
            self.assertEqual(table.get(str(i)), [i])

    def test_rehash_keeps_every_key(self):
        table = HashTable(capacity=2)
        for i in range(1000):
            table.put(str(i).zfill(5), i)
        self.assertGreater(table.capacity, 2)
        self.assertEqual(table.size(), 1000)
        for i in range(1000):
            self.assertEqual(table.get(str(i).zfill(5)), [i])

    def test_load_factor_stays_under_limit(self):
        table = HashTable(capacity=2)
        for i in range(500):
            table.put(i, i)
        self.assertLessEqual(table.size() / table.capacity, 0.75)

    def test_chain_stats(self):
        table = HashTable(capacity=2, max_load=1000)
        self.assertEqual(table.max_chain_length(), 0)
        self.assertEqual(table.average_chain_length(), 0)
        for i in range(10):
            table.put(str(i), i)
        self.assertGreaterEqual(table.average_chain_length(), 1)

    def test_items(self):
        table = HashTable()
        self.assertEqual(table.items(), [])
        table.put("97000", "centro")
        table.put("97000", "santa ana")
        table.put("97130", "montejo")
        pairs = table.items()
        self.assertEqual(len(pairs), 2)
        counts = {}
        for key, values in pairs:
            counts[key] = len(values)
        self.assertEqual(counts["97000"], 2)
        self.assertEqual(counts["97130"], 1)

    def test_items_after_rehash(self):
        table = HashTable(capacity=2)
        for i in range(300):
            table.put(str(i), i)
        self.assertEqual(len(table.items()), 300)

    def test_delete_returns_values_and_removes_key(self):
        table = HashTable()
        table.put("97000", "centro")
        table.put("97000", "santa ana")
        self.assertEqual(table.delete("97000"), ["centro", "santa ana"])
        self.assertEqual(table.get("97000"), [])
        self.assertEqual(table.size(), 0)
        self.assertEqual(table.items(), [])

    def test_delete_missing_key_returns_none(self):
        table = HashTable()
        self.assertIsNone(table.delete("97000"))   # tabla vacía
        table.put("97130", "montejo")
        self.assertIsNone(table.delete("97000"))   # clave que no está
        self.assertEqual(table.size(), 1)
        self.assertEqual(table.delete("97130"), ["montejo"])
        self.assertIsNone(table.delete("97130"))   # ya borrada

    def test_delete_head_middle_and_tail_of_a_chain(self):
        # Capacidad 2 y sin rehash: las cadenas largas fuerzan los tres casos.
        for victim in range(10):
            table = HashTable(capacity=2, max_load=1000)
            for i in range(10):
                table.put(str(i), i)
            self.assertEqual(table.delete(str(victim)), [victim])
            self.assertEqual(table.size(), 9)
            self.assertEqual(table.get(str(victim)), [])
            for i in range(10):
                if i != victim:
                    self.assertEqual(table.get(str(i)), [i])
            self.assertEqual(len(table.items()), 9)

    def test_delete_then_put_again(self):
        table = HashTable()
        table.put("a", 1)
        table.delete("a")
        table.put("a", 2)
        self.assertEqual(table.get("a"), [2])
        self.assertEqual(table.size(), 1)

    def test_delete_after_rehash_does_not_shrink(self):
        table = HashTable(capacity=2)
        for i in range(500):
            table.put(str(i), i)
        capacity = table.capacity
        for i in range(500):
            self.assertEqual(table.delete(str(i)), [i])
        self.assertEqual(table.size(), 0)
        self.assertEqual(table.capacity, capacity)
        self.assertEqual(table.items(), [])

    def test_delete_returns_a_copy(self):
        table = HashTable()
        table.put("a", 1)
        values = table.delete("a")
        values.append(99)
        self.assertEqual(table.get("a"), [])

    def test_non_text_keys(self):
        table = HashTable()
        table.put(6700, "roma")
        self.assertEqual(table.get("6700"), ["roma"])


if __name__ == "__main__":
    unittest.main()
