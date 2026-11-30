"""LRU con lista doble y la HashTable de Román (Gabriel)."""

import unittest

from benchmark.felipe_bench import FIELDS
from benchmark.lru_bench import (SEED, make_queries, popular_count, popular_cps,
                                 run)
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

    def test_update_replaces_instead_of_appending(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("a", 9)
        found = cache._map.get("a")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].value, 9)
        self.assertEqual(cache.get("a"), 9)

    def test_evict_deletes_the_key(self):
        cache = LRUCache(1)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertIsNone(cache._map.delete("a"))
        self.assertEqual([node.value for node in cache._map.get("b")], [2])


class _Cp:
    def __init__(self, cp):
        self.cp = cp


class LRUBenchTests(unittest.TestCase):
    def test_two_percent_with_seed_26(self):
        cps = ["%05d" % i for i in range(1000)]
        popular = popular_cps(cps)
        self.assertEqual(SEED, 26)
        self.assertEqual(popular_count(1000), 20)
        self.assertEqual(len(popular), 20)
        self.assertEqual(len(set(popular)), 20)
        self.assertEqual(popular_cps(cps), popular)

    def test_biased_queries_land_on_the_popular_group(self):
        cps = ["%05d" % i for i in range(1000)]
        popular = set(popular_cps(cps))
        queries = make_queries(cps, True, 5000)
        hits = 0
        for cp in queries:
            if cp in popular:
                hits += 1
        self.assertEqual(len(queries), 5000)
        self.assertGreater(hits / 5000, 0.75)
        self.assertLess(hits / 5000, 0.86)
        self.assertEqual(make_queries(cps, True, 100), make_queries(cps, True, 100))

    def test_uniform_queries_use_any_cp(self):
        cps = ["%05d" % i for i in range(1000)]
        queries = make_queries(cps, False, 4000)
        self.assertEqual(len(set(queries)), len(set(queries) & set(cps)))
        self.assertGreater(len(set(queries)), 100)

    def test_run_rows_match_fields_and_biased_beats_uniform(self):
        records = [_Cp("%05d" % i) for i in range(500)]
        rows = run(sizes=(500,), repeats=2, records=records, source="sintetico",
                   log=lambda *_args, **_kwargs: None)
        self.assertEqual(rows, run(sizes=(500,), repeats=2, records=records,
                                   source="sintetico", log=lambda *_a, **_k: None))
        self.assertEqual(len(rows), 6)
        by = {}
        for row in rows:
            self.assertEqual(tuple(row.keys()), FIELDS)
            self.assertIn(row["case"], ("biased", "uniform"))
            self.assertEqual(row["n"], 500)
            self.assertEqual(row["metric"], "hit_rate")
            self.assertEqual(row["estimated"], 0)
            self.assertEqual(row["source"], "sintetico")
            self.assertGreaterEqual(row["value"], 0.0)
            self.assertLessEqual(row["value"], 1.0)
            by[(row["case"], row["structure"])] = row["value"]
        self.assertGreater(by[("biased", "lru_1000")], by[("uniform", "lru_1000")])
        self.assertGreater(by[("biased", "lru_1000")], by[("biased", "lru_10")])


if __name__ == "__main__":
    unittest.main()
