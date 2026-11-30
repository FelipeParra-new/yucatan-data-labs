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

    def test_non_text_keys(self):
        table = HashTable()
        table.put(6700, "roma")
        self.assertEqual(table.get("6700"), ["roma"])


if __name__ == "__main__":
    unittest.main()
