"""BFS, Dijkstra y la definición de arista (Gabriel)."""

import unittest

from core.graph import Graph, build_from_records, choose_strategy, municipality_key


class Rec:
    def __init__(self, cp, municipality, state, office, neighborhood="Centro"):
        self.cp = cp
        self.municipality = municipality
        self.state = state
        self.office = office
        self.neighborhood = neighborhood


class GraphTests(unittest.TestCase):
    def test_empty_graph_does_not_crash(self):
        graph = Graph()
        self.assertEqual(graph.bfs_hops("Mérida, Yucatán", 2), [])
        self.assertIsNone(graph.shortest_path("Mérida, Yucatán", "Umán, Yucatán"))
        self.assertIsNone(graph.shortest_path("Mérida, Yucatán", "Mérida, Yucatán"))
        self.assertEqual(graph.node_count(), 0)
        self.assertEqual(graph.edge_count(), 0)

    def test_bfs_zero_hops_is_only_the_origin(self):
        graph = self._line()
        self.assertEqual(graph.bfs_hops("A", 0), ["A"])

    def test_bfs_past_the_diameter_stays_in_the_component(self):
        graph = self._line()
        hops = graph.bfs_hops("A", 50)
        self.assertEqual(hops[0], "A")
        self.assertEqual(set(hops), {"A", "B", "C"})
        self.assertNotIn("Z", hops)

    def test_isolated_node(self):
        graph = self._line()
        self.assertEqual(graph.bfs_hops("Z", 0), ["Z"])
        self.assertEqual(graph.bfs_hops("Z", 4), ["Z"])
        self.assertIsNone(graph.shortest_path("A", "Z"))

    def test_missing_municipality(self):
        graph = self._line()
        self.assertEqual(graph.bfs_hops("No existe", 3), [])
        self.assertIsNone(graph.shortest_path("A", "No existe"))
        self.assertIsNone(graph.shortest_path("No existe", "A"))

    def test_negative_hops(self):
        graph = self._line()
        self.assertEqual(graph.bfs_hops("A", -1), [])

    def test_dijkstra_prefers_the_light_path(self):
        graph = self._line()
        route = graph.shortest_path("A", "C")
        self.assertEqual(route.nodes, ["A", "B", "C"])
        self.assertEqual(route.distance, 2)

    def test_dijkstra_to_self(self):
        graph = self._line()
        route = graph.shortest_path("B", "B")
        self.assertEqual(route.nodes, ["B"])
        self.assertEqual(route.distance, 0)

    def test_dijkstra_no_path(self):
        graph = self._line()
        self.assertIsNone(graph.shortest_path("C", "Z"))

    def test_self_loop_is_ignored_and_duplicate_keeps_min_weight(self):
        graph = Graph()
        graph.add_edge("A", "A", 4)
        graph.add_edge("A", "B", 5)
        graph.add_edge("A", "B", 2)
        self.assertEqual(graph.edge_count(), 1)
        self.assertEqual(graph.node_count(), 2)
        self.assertEqual(graph.shortest_path("A", "B").distance, 2)

    def test_same_name_in_two_states_stays_two_nodes(self):
        rows = [
            Rec("01000", "Benito Juárez", "Ciudad de México", "01001"),
            Rec("77500", "Benito Juárez", "Quintana Roo", "77501"),
        ]
        graph = build_from_records(rows, strategy="office")
        self.assertEqual(graph.node_count(), 2)
        self.assertEqual(graph.edge_count(), 0)
        key = "Benito Juárez, Ciudad de México"
        self.assertEqual(graph.bfs_hops(key, 5), [key])
        self.assertIsNone(municipality_key(Rec("1", "", "Yucatán", "1")))

    def test_shared_office_is_an_edge_and_weight_is_median_gap(self):
        rows = [
            Rec("97000", "Mérida", "Yucatán", "97000"),
            Rec("97010", "Mérida", "Yucatán", "97000"),
            Rec("97100", "Kanasín", "Yucatán", "97000"),
            Rec("97200", "Umán", "Yucatán", "99999"),
        ]
        graph = build_from_records(rows, strategy="office")
        self.assertEqual(graph.report.strategy, "office")
        self.assertEqual(graph.edge_count(), 1)
        # Mediana inferior de Mérida: (97000, 97010) → 97000. Kanasín: 97100.
        route = graph.shortest_path("Mérida, Yucatán", "Kanasín, Yucatán")
        self.assertEqual(route.nodes[0], "Mérida, Yucatán")
        self.assertEqual(route.nodes[-1], "Kanasín, Yucatán")
        self.assertEqual(route.distance, 100)
        self.assertIsNone(graph.shortest_path("Mérida, Yucatán", "Umán, Yucatán"))
        self.assertEqual(graph.bfs_hops("Umán, Yucatán", 3), ["Umán, Yucatán"])

    def test_prefix_plan_b_connects_without_a_shared_office(self):
        rows = [
            Rec("97000", "Mérida", "Yucatán", "11111"),
            Rec("97050", "Kanasín", "Yucatán", "22222"),
        ]
        graph = build_from_records(rows, strategy="prefix")
        self.assertEqual(graph.report.strategy, "prefix")
        self.assertEqual(graph.edge_count(), 1)
        self.assertIsNotNone(graph.shortest_path("Mérida, Yucatán", "Kanasín, Yucatán"))

    def test_auto_uses_prefix_when_shared_offices_are_rare(self):
        rows = [
            Rec("97000", "Mérida", "Yucatán", "11111"),
            Rec("97050", "Kanasín", "Yucatán", "22222"),
        ]
        graph = build_from_records(rows, strategy="auto")
        self.assertEqual(graph.report.strategy, "prefix")
        self.assertEqual(choose_strategy(0), "prefix")
        self.assertEqual(choose_strategy(30), "office")

    def test_dirty_row_is_skipped(self):
        rows = [
            Rec("97000", "Mérida", "Yucatán", "97000"),
            Rec("no-es-cp", "Umán", "Yucatán", "97000"),
            Rec("97100", "", "Yucatán", "97000"),
        ]
        graph = build_from_records(rows, strategy="office")
        self.assertEqual(graph.node_count(), 1)
        self.assertEqual(graph.report.skipped, 2)

    def _line(self):
        graph = Graph()
        graph.add_edge("A", "B", 1)
        graph.add_edge("B", "C", 1)
        graph.add_edge("A", "C", 5)
        graph.add_node("Z")
        return graph


if __name__ == "__main__":
    unittest.main()
