import os
import unittest

from core.dynamic_array import DynamicArray
from core.history import QueryHistory
from core.record import Record, load_records
from engine import Engine

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "CPdescarga.txt")


def rec(cp, name, municipality="Mérida", state="Yucatán", kind="Colonia",
        city="Mérida", zone="Urbano", office="97001"):
    return Record(cp, name, kind, municipality, state, city, zone, office)


def small_records():
    rows = DynamicArray()
    for r in (
        rec("97000", "Centro"),
        rec("97000", "Garcia Gineres"),
        rec("97110", "Garcia Ginerés"),
        rec("97200", "Montejo"),
        rec("97300", "Centro", "Kanasín", city="Kanasín", office="97370"),
        rec("97370", "San Pedro", "Kanasín", city="Kanasín", kind="Pueblo", zone="Rural",
            office="97001"),   # misma oficina que Mérida: hay arista
        rec("06700", "Roma Norte", "Cuauhtémoc", "Ciudad de México", city="Ciudad de México",
            office="06001"),
    ):
        rows.append(r)
    return rows


class TestEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(small_records())

    def test_search_cp(self):
        found = self.engine.search_cp("97000")
        self.assertEqual(sorted(r.neighborhood for r in found), ["Centro", "Garcia Gineres"])

    def test_search_cp_fills_leading_zero_and_missing_returns_empty(self):
        self.assertEqual(len(self.engine.search_cp("6700")), 1)
        self.assertEqual(len(self.engine.search_cp(6700)), 1)
        for bad in ("99999", "abc", "", None, "123456", 1.5):
            self.assertEqual(self.engine.search_cp(bad), [], repr(bad))

    def test_range_cp_sorted_by_cp(self):
        cps = [r.cp for r in self.engine.range_cp("97000", "97299")]
        self.assertEqual(cps, ["97000", "97000", "97110", "97200"])
        self.assertEqual(self.engine.range_cp("97299", "97000"), [])
        self.assertEqual(self.engine.range_cp("x", "97000"), [])
        self.assertEqual(self.engine.range_cp(None, None), [])
        self.assertEqual(len(self.engine.range_cp("6700", "6700")), 1)

    def test_autocomplete(self):
        names = [r.neighborhood for r in self.engine.autocomplete("garcia", 10)]
        self.assertEqual(len(names), 2)
        self.assertEqual(len(self.engine.autocomplete("garcia", 1)), 1)
        self.assertEqual(self.engine.autocomplete("zzz", 5), [])
        self.assertEqual(self.engine.autocomplete("cen", 0), [])
        self.assertEqual(self.engine.autocomplete(None, 5), [])
        self.assertEqual(self.engine.autocomplete("cen", "5"), [])
        self.assertEqual(self.engine.autocomplete("cen", True), [])

    def test_fuzzy(self):
        results = self.engine.fuzzy("Garcis Gineres", 1)
        self.assertEqual([d for d, _ in results][0], 1)
        self.assertEqual(self.engine.fuzzy("qqqqqq", 1), [])
        self.assertEqual(self.engine.fuzzy(None, 1), [])
        self.assertEqual(self.engine.fuzzy("centro", 1.5), [])

    def test_top_k_counts_records_per_municipality(self):
        self.assertEqual(self.engine.top_k(2), [(4, "Mérida, Yucatán"), (2, "Kanasín, Yucatán")])
        self.assertEqual(len(self.engine.top_k(100)), 3)
        for bad in (0, -1, None, "2", 1.5, True):
            self.assertEqual(self.engine.top_k(bad), [], repr(bad))

    def test_graph_queries(self):
        hops = self.engine.reachable("Mérida, Yucatán", 1)
        self.assertEqual(hops[0], ("Mérida, Yucatán", 0))
        self.assertIn("Kanasín, Yucatán", [name for name, _ in hops])
        route = self.engine.route("Mérida, Yucatán", "Kanasín, Yucatán")
        self.assertEqual(route[1][0], "Mérida, Yucatán")
        self.assertEqual(route[1][-1], "Kanasín, Yucatán")
        # Inexistente: nunca truena.
        self.assertEqual(self.engine.reachable("Atlantis, Yucatán", 2), [])
        self.assertEqual(self.engine.reachable(None, 2), [])
        self.assertIsNone(self.engine.route("Mérida, Yucatán", "Atlantis, Yucatán"))
        self.assertIsNone(self.engine.route(None, None))

    def test_without_graph(self):
        engine = Engine(small_records(), with_graph=False)
        self.assertEqual(engine.reachable("Mérida, Yucatán", 1), [])
        self.assertIsNone(engine.route("Mérida, Yucatán", "Kanasín, Yucatán"))
        self.assertEqual(len(engine.search_cp("97000")), 2)

    def test_default_secondary_indexes(self):
        self.assertEqual(len(self.engine.by_index("city", "KANASIN")), 2)
        self.assertEqual(len(self.engine.by_index("state", "yucatan")), 6)
        self.assertEqual(len(self.engine.by_index("settlement_type", "pueblo")), 1)
        self.assertEqual(self.engine.by_index("city", "Narnia"), [])
        self.assertEqual(self.engine.by_index("no_existe", "x"), [])
        self.assertEqual(self.engine.by_index("city", None), [])

    def test_new_index_in_one_line_covers_existing_records(self):
        engine = Engine(small_records(), with_graph=False)
        self.assertTrue(engine.add_index("zone", lambda r: r.zone))
        self.assertEqual(len(engine.by_index("zone", "rural")), 1)
        self.assertEqual(len(engine.by_index("zone", "Urbano")), 6)
        self.assertFalse(engine.add_index("zone", lambda r: r.zone))   # repetido

    def test_empty_engine_never_crashes(self):
        engine = Engine(DynamicArray())
        self.assertEqual(engine.search_cp("97000"), [])
        self.assertEqual(engine.range_cp("00000", "99999"), [])
        self.assertEqual(engine.autocomplete("a", 5), [])
        self.assertEqual(engine.fuzzy("a", 1), [])
        self.assertEqual(engine.top_k(3), [])
        self.assertEqual(engine.reachable("x", 1), [])
        self.assertIsNone(engine.route("x", "y"))

    def test_execute_with_history(self):
        history = QueryHistory(execute=self.engine.execute)
        first = history.run(("search_cp", "97000"))
        self.assertEqual(len(first), 2)
        history.run(("search_cp", "06700"))
        snapshot = history.undo()
        self.assertEqual(snapshot.query, ("search_cp", "97000"))
        self.assertEqual(len(snapshot.result), 2)
        self.assertEqual(self.engine.execute(("top_k", 1)), [(4, "Mérida, Yucatán")])

    def test_execute_does_not_hide_real_type_errors(self):
        engine = Engine(small_records(), with_graph=False)
        engine.search_cp = lambda cp: 1 + "x"      # error real dentro del método
        with self.assertRaises(TypeError):
            engine.execute(("search_cp", "97000"))

    def test_execute_bad_queries_return_none(self):
        for bad in (None, (), [], "search_cp", ("borrar_todo",), ("search_cp",),
                    ("search_cp", "1", "2"), 5):
            self.assertIsNone(self.engine.execute(bad), repr(bad))


@unittest.skipUnless(os.path.exists(DATA), "data/CPdescarga.txt no está")
class TestEngineRealCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = load_records(DATA, 20000)
        cls.engine = Engine(cls.records, with_graph=False)

    def test_every_cp_is_found_and_matches_a_linear_scan(self):
        for cp in ("01000", "01010", "01020"):
            expected = 0
            for i in range(len(self.records)):
                if self.records[i].cp == cp:
                    expected += 1
            self.assertEqual(len(self.engine.search_cp(cp)), expected)

    def test_range_equals_linear_scan(self):
        expected = 0
        for i in range(len(self.records)):
            if "01000" <= self.records[i].cp <= "01999":
                expected += 1
        self.assertGreater(expected, 0)
        self.assertEqual(len(self.engine.range_cp("01000", "01999")), expected)

    def test_top_k_is_descending(self):
        counts = [c for c, _ in self.engine.top_k(10)]
        for i in range(len(counts) - 1):
            self.assertGreaterEqual(counts[i], counts[i + 1])


if __name__ == "__main__":
    unittest.main()
