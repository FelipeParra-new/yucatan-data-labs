"""La demo corre contra el Engine y no escribe cifras a mano.

Los registros son sintéticos: no se abre el catálogo. `wait` es un callable,
así que la prueba no se queda esperando Enter.
"""

import time
import unittest

from benchmark.demo import (
    BATCH,
    HISTORY,
    format_ms,
    format_query,
    run_demo,
)
from core.dynamic_array import DynamicArray
from core.record import Record
from engine import Engine


def rec(cp, name, municipality="Mérida", state="Yucatán", office="97001"):
    return Record(cp, name, "Colonia", municipality, state, municipality, "Urbano", office)


def sample_records():
    """Mérida conectada con varios municipios por oficina; Campeche aislado.

    Seis colonias en 97000 (la demo muestra cinco), seis nombres que
    empiezan por «merid» y un «Garcia» a una edición de «Garcis».
    """
    rows = DynamicArray()
    for record in (
        rec("97000", "Centro"),
        rec("97000", "Santiago"),
        rec("97000", "Santa Ana"),
        rec("97000", "Mejorada"),
        rec("97000", "San Juan"),
        rec("97000", "Merida"),
        rec("97010", "Merida Centro"),
        rec("97020", "Merida Norte"),
        rec("97100", "Garcia"),
        rec("97110", "Merida Sur"),
        rec("97200", "Merida Poniente"),
        rec("97250", "Merida Oriente"),
        rec("97300", "Centro", "Kanasín"),
        rec("98001", "Centro", "Progreso"),
        rec("98002", "Centro", "Ucú"),
        rec("98003", "Centro", "Umán"),
        rec("98004", "Centro", "Conkal"),
        rec("98005", "Centro", "Tixkokob"),
        rec("98006", "Centro", "Acanceh"),
        rec("24000", "Centro", "Campeche", "Campeche", office="24001"),
        rec("06700", "Roma Norte", "Cuauhtémoc", "Ciudad de México", office="06001"),
    ):
        rows.append(record)
    return rows


def _groups(lines):
    groups = []
    current = None
    for line in lines:
        if line.startswith("  "):
            current.append(line)
        else:
            current = [line]
            groups.append(current)
    return groups


def _group(lines, prefix):
    for group in _groups(lines):
        if group[0].startswith(prefix):
            return group
    raise AssertionError("no está %r" % prefix)


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.records = sample_records()
        self.engine = Engine(self.records)
        self.lines = []
        self.snapshots = []

    def wait(self):
        self.snapshots.append(list(self.lines))

    def play(self):
        return run_demo(self.records, self.wait, self.lines.append)

    def test_format_ms_does_not_print_a_positive_time_as_zero(self):
        self.assertEqual(format_ms(0), "0.000")
        self.assertEqual(format_ms(1.2), "1.200")
        self.assertNotEqual(format_ms(0.0004), "0.000")
        self.assertEqual(float(format_ms(0.0004)), 0.0004)

    def test_ready_comes_before_the_blocks_and_each_block_waits(self):
        self.play()
        self.assertEqual(len(self.snapshots), 4)
        self.assertEqual(self.snapshots[0], ["Listo"])
        self.assertEqual(self.snapshots[1], ["Listo", "Román"])
        self.assertTrue(any(line.startswith('search_cp("97000")') for line in self.snapshots[2]))
        self.assertFalse(any(line.startswith("top_k(") for line in self.snapshots[2]))
        self.assertTrue(any(line.startswith("top_k(") for line in self.snapshots[3]))
        self.assertFalse(any(line.startswith("reachable(") for line in self.snapshots[3]))
        self.assertEqual(
            [line for line in self.lines if line in ("Román", "Felipe", "Gabriel")],
            ["Román", "Felipe", "Gabriel"],
        )
        self.assertTrue(self.lines[-1].startswith("Tiempo total:"))

    def test_each_query_shows_at_most_five_lines_from_the_engine(self):
        self.play()
        found = self.engine.search_cp("97000")
        search = _group(self.lines, 'search_cp("97000")')
        self.assertGreater(len(found), 5)
        self.assertIn("· %d resultados" % len(found), search[0])
        self.assertEqual(len(search) - 1, 5)
        self.assertTrue(search[1].startswith("  97000  Centro"))

        padded = _group(self.lines, 'search_cp("6700")')
        self.assertEqual(len(self.engine.search_cp("6700")), 1)
        self.assertIn("· 1 resultado", padded[0])
        self.assertIn("06700", padded[1])
        self.assertIn("Roma Norte", padded[1])

        ranged = self.engine.range_cp("97000", "97299")
        span = _group(self.lines, 'range_cp("97000", "97299")')
        self.assertGreater(len(ranged), 3)
        self.assertIn("· %d registros" % len(ranged), span[0])
        self.assertEqual(len(span) - 1, 3)
        for line, record in zip(span[1:], ranged[:3]):
            self.assertIn(record.cp, line)
            self.assertIn(record.neighborhood, line)

        reached = self.engine.reachable("Mérida, Yucatán", 2)
        hops = _group(self.lines, 'reachable("Mérida, Yucatán", 2)')
        self.assertGreater(len(reached), 5)
        self.assertIn("· %d municipios" % len(reached), hops[0])
        self.assertEqual(
            [line[2:] for line in hops[1:]],
            [name for name, _hops in reached[:5]],
        )

        for group in _groups(self.lines):
            self.assertLessEqual(len(group) - 1, 5, group[0])

    def test_routes_history_and_batch_come_from_the_run(self):
        self.play()
        kanasin = _group(self.lines, 'route("Mérida, Yucatán", "Kanasín, Yucatán")')
        distance, path = self.engine.route("Mérida, Yucatán", "Kanasín, Yucatán")
        self.assertEqual(kanasin[1], "  %s" % distance)
        self.assertIn("Kanasín, Yucatán", kanasin[2])
        self.assertNotIn("sin camino", "\n".join(kanasin))

        missing = _group(self.lines, 'route("Mérida, Yucatán", "Campeche, Campeche")')
        self.assertIsNone(self.engine.route("Mérida, Yucatán", "Campeche, Campeche"))
        self.assertEqual(missing[1:], ["  sin camino"])

        undo = _group(self.lines, "undo")
        redo = _group(self.lines, "redo")
        self.assertIn(format_query(HISTORY[1]), undo[1])
        self.assertIn(format_query(HISTORY[2]), redo[1])

        batch = _group(self.lines, "process_all")
        self.assertEqual(len(batch) - 1, len(BATCH))
        self.assertIn("rout", batch[2])
        self.assertIn("None", batch[2])
        self.assertIn("Kanasín, Yucatán", batch[3])

    def test_printed_total_is_the_sum_of_the_query_times(self):
        total = self.play()
        shown = []
        printed = None
        for line in self.lines:
            if line.startswith("Tiempo total:"):
                printed = float(line.split()[2])
            elif " ms" in line:
                shown.append(float(line.split(" ms")[0].split()[-1]))
        self.assertAlmostEqual(sum(shown), printed, places=6)
        self.assertAlmostEqual(total, printed, places=6)

    def test_waiting_does_not_count_toward_the_total(self):
        def wait():
            time.sleep(0.05)

        started = time.perf_counter()
        total = run_demo(self.records, wait, lambda _line: None)
        wall_ms = (time.perf_counter() - started) * 1000.0
        self.assertGreater(wall_ms - total, 180)
        self.assertLess(total, 100)

    def test_empty_records_print_ready_and_no_path(self):
        lines = []
        run_demo(DynamicArray(), lambda: None, lines.append)
        text = "\n".join(lines)
        self.assertIn("Listo", text)
        self.assertIn("sin camino", text)
        self.assertIn("None", text)
        self.assertTrue(lines[-1].startswith("Tiempo total:"))
