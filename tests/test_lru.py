"""LRU con lista doble y la HashTable de Román (Gabriel)."""

import unittest

from core.lru import LRUCache


class LRUTests(unittest.TestCase):
    def test_miss_is_none_and_empty_cache(self):
        cache = LRUCache(2)
        self.assertIsNone(cache.get("97000"))
        self.assertEqual(cache.hit_rate(), 0.0)
        self.assertEqual(len(cache), 0)

    def test_capacity_zero_stores_nothing(self):
        cache = LRUCache(0)
        cache.put("97000", ["Centro"])
        self.assertIsNone(cache.get("97000"))
        self.assertEqual(len(cache), 0)

    def test_evicts_the_least_recently_used(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertEqual(cache.get("a"), 1)
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)

    def test_update_refreshes_recency_and_value(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("a", 9)
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 9)

    def test_evicted_key_can_come_back(self):
        cache = LRUCache(1)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertIsNone(cache.get("a"))
        cache.put("a", 5)
        self.assertEqual(cache.get("a"), 5)
        self.assertIsNone(cache.get("b"))

    def test_hit_rate_counts_hits_and_misses(self):
        cache = LRUCache(1)
        cache.get("x")
        cache.put("x", 1)
        cache.get("x")
        self.assertEqual(cache.hit_rate(), 0.5)

    def test_empty_list_is_a_stored_value_not_a_miss(self):
        cache = LRUCache(1)
        cache.put("nada", [])
        self.assertEqual(cache.get("nada"), [])
        self.assertEqual(cache.hits, 1)


if __name__ == "__main__":
    unittest.main()
