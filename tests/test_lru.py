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

    def test_capacity_rejects_non_integers_and_negatives(self):
        for bad in (-1, "10", True, 1.5, None):
            with self.assertRaises(ValueError):
                LRUCache(bad)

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

    def test_evict_shrinks_size_when_delete_returns_none(self):
        cache = LRUCache(1)
        cache.put("a", 1)
        cache._map.delete = lambda key: None
        cache.put("b", 2)
        self.assertEqual(len(cache), _linked_count(cache))
        self.assertEqual(len(cache), 1)


def _linked_count(cache):
    count = 0
    node = cache._head.next
    while node is not cache._tail:
        count += 1
        node = node.next
    return count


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

    def test_biased_queries_take_the_popular_group_from_popular_cps(self):
        import benchmark.lru_bench as bench

        cps = ["%05d" % i for i in range(100)]
        calls = []
        original = bench.popular_cps

        def wrapped(arg):
            calls.append(list(arg))
            return ["00042"]

        bench.popular_cps = wrapped
        try:
            queries = bench.make_queries(cps, True, 30)
        finally:
            bench.popular_cps = original
        self.assertEqual(calls, [cps])
        self.assertIn("00042", queries)

    def test_uniform_queries_use_any_cp(self):
        cps = ["%05d" % i for i in range(1000)]
        queries = make_queries(cps, False, 4000)
        self.assertEqual(len(set(queries)), len(set(queries) & set(cps)))
        self.assertGreater(len(set(queries)), 100)

    def test_run_rows_match_fields_and_biased_beats_uniform(self):
        records = [_Cp("%05d" % i) for i in range(500)]
        rows = run(sizes=(500,), records=records, source="sintetico",
                   log=lambda *_args, **_kwargs: None)
        self.assertEqual(rows, run(sizes=(500,), records=records,
                                   source="sintetico", log=lambda *_a, **_k: None))
        self.assertEqual(len(rows), 4)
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
        self.assertNotIn(("biased", "lru_1000"), by)
        self.assertGreater(by[("biased", "lru_100")], by[("uniform", "lru_100")])
        self.assertGreater(by[("biased", "lru_100")], by[("biased", "lru_10")])

    def test_run_skips_capacities_that_do_not_evict(self):
        ten = [_Cp("%05d" % i) for i in range(10)]
        none = run(sizes=(10,), records=ten, source="sintetico",
                   log=lambda *_a, **_k: None)
        self.assertEqual(none, [])
        eleven = [_Cp("%05d" % i) for i in range(11)]
        rows = run(sizes=(11,), records=eleven, source="sintetico",
                   log=lambda *_a, **_k: None)
        self.assertEqual(sorted({row["structure"] for row in rows}), ["lru_10"])
        self.assertEqual(len(rows), 2)

    def test_log_prints_four_decimals(self):
        records = [_Cp("%05d" % i) for i in range(50)]
        lines = []
        run(sizes=(50,), records=records, source="sintetico", log=lines.append)
        rates = [line for line in lines if "capacidad" in line and "omite" not in line]
        self.assertTrue(rates)
        for line in rates:
            self.assertRegex(line.split()[-1], r"^\d\.\d{4}$")


if __name__ == "__main__":
    unittest.main()
