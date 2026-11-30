"""Pruebas del grafo de municipios (Gabriel)."""

import os
import unittest

from core.graph import (Graph, LinkedQueue, build_municipality_graph, lower_median,
                        municipality_key)
from core.record import load_records

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "CPdescarga.txt")


class FakeRecord:
    def __init__(self, cp, municipality, state, office):
        self.cp = cp
        self.municipality = municipality
        self.state = state
        self.office = office


def small_graph():
    """A-B-C-D en línea (pesos 1) más el atajo A-D de peso 10; E aislado.
        A -1- B -1- C -1- D,  A -10- D,  E"""
    g = Graph()
    g.add_edge("A", "B", 1)
    g.add_edge("B", "C", 1)
    g.add_edge("C", "D", 1)
    g.add_edge("A", "D", 10)
    g.add_node("E")
    return g


class TestLinkedQueue(unittest.TestCase):
    def test_fifo_and_empty(self):
        q = LinkedQueue()
        self.assertIsNone(q.dequeue())
        for x in (1, 2, 3):
            q.enqueue(x)
        self.assertEqual([q.dequeue(), q.dequeue()], [1, 2])
        q.enqueue(4)
        self.assertEqual([q.dequeue(), q.dequeue(), q.dequeue()], [3, 4, None])
        self.assertTrue(q.is_empty())
        self.assertEqual(q.size(), 0)


class TestEdges(unittest.TestCase):
    def test_duplicate_edge_is_one_with_min_weight(self):
        g = Graph()
        self.assertTrue(g.add_edge("A", "B", 5))
        self.assertFalse(g.add_edge("B", "A", 3))
        self.assertFalse(g.add_edge("A", "B", 9))
        self.assertEqual(g.edge_count(), 1)
        self.assertEqual(g.neighbors("A"), [("B", 3)])
        self.assertEqual(g.neighbors("B"), [("A", 3)])

    def test_self_loop_and_negative_weight(self):
        g = Graph()
        self.assertFalse(g.add_edge("A", "A", 1))
        self.assertEqual(g.edge_count(), 0)
        with self.assertRaises(ValueError):
            g.add_edge("A", "B", -1)

    def test_lookup_ignores_accents_and_case_but_keeps_name(self):
        g = Graph()
        g.add_edge("Mérida, Yucatán", "Progreso, Yucatán", 1)
        self.assertEqual(g.index_of("merida, YUCATAN"), g.index_of("Mérida, Yucatán"))
        self.assertEqual(g.neighbors("progreso, yucatan"), [("Mérida, Yucatán", 1)])
        self.assertEqual(g.node_count(), 2)

    def test_missing_node(self):
        g = small_graph()
        self.assertEqual(g.neighbors("Z"), [])
        self.assertEqual(g.degree("Z"), 0)
        self.assertIsNone(g.index_of("Z"))


class TestBfsHops(unittest.TestCase):
    def setUp(self):
        self.g = small_graph()

    def test_name_of(self):
        self.assertEqual(self.g.name_of(0), "A")
        for index in (-1, self.g.node_count(), None, True, 1.0):
            with self.subTest(index=index):
                self.assertIsNone(self.g.name_of(index))

    def test_zero_hops_is_only_start(self):
        self.assertEqual(self.g.bfs_hops("A", 0), [("A", 0)])

    def test_levels(self):
        result = dict(self.g.bfs_hops("A", 1))
        self.assertEqual(result, {"A": 0, "B": 1, "D": 1})
        result = dict(self.g.bfs_hops("B", 2))
        self.assertEqual(result, {"B": 0, "A": 1, "C": 1, "D": 2})

    def test_n_bigger_than_diameter(self):
        self.assertEqual(dict(self.g.bfs_hops("A", 100)), {"A": 0, "B": 1, "C": 2, "D": 1})

    def test_isolated_node(self):
        self.assertEqual(self.g.bfs_hops("E", 3), [("E", 0)])

    def test_missing_node_and_negative_n(self):
        self.assertEqual(self.g.bfs_hops("Z", 2), [])
        self.assertEqual(self.g.bfs_hops("A", -1), [])
        self.assertEqual(Graph().bfs_hops("A", 1), [])

    def test_non_integer_n(self):
        for n in (None, 1.5, "2", True):
            with self.subTest(n=n):
                self.assertEqual(self.g.bfs_hops("A", n), [])

    def test_levels_never_decrease(self):
        levels = [hops for _, hops in self.g.bfs_hops("C", 5)]
        self.assertEqual(levels, sorted(levels))


class TestShortestPath(unittest.TestCase):
    def setUp(self):
        self.g = small_graph()

    def test_prefers_lighter_longer_route(self):
        self.assertEqual(self.g.shortest_path("A", "D"), (3, ["A", "B", "C", "D"]))

    def test_same_node(self):
        self.assertEqual(self.g.shortest_path("C", "C"), (0, ["C"]))

    def test_no_path(self):
        self.assertIsNone(self.g.shortest_path("A", "E"))

    def test_missing_nodes(self):
        self.assertIsNone(self.g.shortest_path("A", "Z"))
        self.assertIsNone(self.g.shortest_path("Z", "A"))
        self.assertIsNone(Graph().shortest_path("A", "B"))

    def test_stale_heap_entries(self):
        # D se mete al heap primero con 10 (por A) y luego con 3: la
        # entrada de 10 queda obsoleta y no debe cambiar el resultado.
        self.assertEqual(self.g.shortest_path("D", "A")[0], 3)


class TestBuild(unittest.TestCase):
    def test_office_or_prefix_and_median_weight(self):
        records = [
            FakeRecord("97000", "Mérida", "Yucatán", "97001"),
            FakeRecord("97100", "Mérida", "Yucatán", "97001"),
            FakeRecord("97200", "Mérida", "Yucatán", "97001"),
            FakeRecord("97300", "Progreso", "Yucatán", "97001"),   # oficina compartida
            FakeRecord("97050", "Kanasín", "Yucatán", "97371"),    # prefijo 970 con Mérida
            FakeRecord("24000", "Campeche", "Campeche", "24001"),  # aislado
        ]
        g = build_municipality_graph(records)
        self.assertEqual(g.node_count(), 4)
        self.assertEqual(g.edge_count(), 2)
        # Mediana baja de 97000, 97100, 97200 = 97100.
        self.assertEqual(dict(g.neighbors("Mérida, Yucatán")),
                         {"Progreso, Yucatán": 200, "Kanasín, Yucatán": 50})
        self.assertEqual(g.neighbors("Campeche, Campeche"), [])

    def test_shared_office_and_prefix_is_one_edge(self):
        records = [
            FakeRecord("97000", "A", "Y", "1"),
            FakeRecord("97010", "B", "Y", "1"),
            FakeRecord("97020", "B", "Y", "2"),
            FakeRecord("97030", "A", "Y", "2"),
        ]
        self.assertEqual(build_municipality_graph(records).edge_count(), 1)

    def test_lower_median(self):
        self.assertEqual(lower_median([1, 2, 3, 4]), 2)
        self.assertEqual(lower_median([5]), 5)
        self.assertIsNone(lower_median([]))
        self.assertEqual(municipality_key(FakeRecord("1", "M", "E", "")), "M, E")


@unittest.skipUnless(os.path.exists(DATA_PATH), "falta data/CPdescarga.txt")
class TestRealCatalog(unittest.TestCase):
    """Valores de referencia calculados aparte con dict y heapq
    (benchmark/explore_edges.py y su verificación)."""

    @classmethod
    def setUpClass(cls):
        cls.g = build_municipality_graph(load_records(DATA_PATH, None))

    def test_size(self):
        self.assertEqual(self.g.node_count(), 2478)
        self.assertEqual(self.g.edge_count(), 14241)

    def check(self, end, distance, edges):
        result = self.g.shortest_path("Mérida, Yucatán", end)
        self.assertIsNotNone(result)
        self.assertEqual(result[0], distance)
        self.assertEqual(len(result[1]) - 1, edges)   # la ruta exacta puede empatar

    def test_reference_routes(self):
        self.check("Ucú, Yucatán", 168, 1)
        self.check("Progreso, Yucatán", 141, 1)
        self.check("Valladolid, Yucatán", 597, 5)
        self.check("Tizimín, Yucatán", 518, 5)

    def test_no_path_to_other_states(self):
        self.assertIsNone(self.g.shortest_path("Mérida, Yucatán", "Benito Juárez, Quintana Roo"))
        self.assertIsNone(self.g.shortest_path("Mérida, Yucatán", "Campeche, Campeche"))

    def test_reference_bfs(self):
        for n, reached in ((1, 24), (2, 77), (3, 105)):
            self.assertEqual(len(self.g.bfs_hops("merida, yucatan", n)) - 1, reached)


if __name__ == "__main__":
    unittest.main()
