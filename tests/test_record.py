import os
import tempfile
import unittest

from core.record import LoadReport, Record, load_records

LEGAL = "El Catalogo Nacional de Codigos Postales, es elaborado por Correos de Mexico."
HEADER = ("d_codigo|d_asenta|d_tipo_asenta|D_mnpio|d_estado|d_ciudad|d_CP|"
          "c_estado|c_oficina|c_CP|c_tipo_asenta|c_mnpio|id_asenta_cpcons|"
          "d_zona|c_cve_ciudad")


def row(cp, name, kind, mun, state, city, office, zone):
    return "|".join([cp, name, kind, mun, state, city, "", "31", office, "",
                     "09", "050", "1", zone, ""])


class TestLoadRecords(unittest.TestCase):
    def write(self, lines):
        fd, path = tempfile.mkstemp(suffix=".txt")
        os.close(fd)
        self.addCleanup(os.remove, path)
        with open(path, "w", encoding="latin-1", newline="") as f:
            f.write("\r\n".join(lines) + "\r\n")
        return path

    def sample(self):
        return self.write([
            LEGAL,
            HEADER,
            row("97000", "Centro", "Colonia", "Mérida", "Yucatán", "Mérida", "97001", "Urbano"),
            row("97000", "García Ginerés", "Colonia", "Mérida", "Yucatán", "Mérida", "97001", "Urbano"),
            row("06700", "Roma Norte", "Colonia", "Cuauhtémoc", "Ciudad de México", "Ciudad de México", "06001", "Urbano"),
        ])

    def test_loads_all_fields_and_skips_legal_and_header(self):
        records = load_records(self.sample())
        self.assertEqual(len(records), 3)
        r = records[1]
        self.assertIsInstance(r, Record)
        self.assertEqual(r.cp, "97000")
        self.assertEqual(r.neighborhood, "García Ginerés")  # latin-1 bien leído
        self.assertEqual(r.settlement_type, "Colonia")
        self.assertEqual(r.municipality, "Mérida")
        self.assertEqual(r.state, "Yucatán")
        self.assertEqual(r.city, "Mérida")
        self.assertEqual(r.zone, "Urbano")
        self.assertEqual(r.office, "97001")

    def test_cp_keeps_leading_zero_as_text(self):
        records = load_records(self.sample())
        self.assertEqual(records[2].cp, "06700")
        self.assertIsInstance(records[2].cp, str)

    def test_limit(self):
        path = self.sample()
        self.assertEqual(len(load_records(path, 2)), 2)
        self.assertEqual(len(load_records(path, 1000)), 3)
        self.assertEqual(len(load_records(path, None)), 3)
        self.assertEqual(len(load_records(path, 0)), 0)

    def test_dirty_rows_are_counted_not_fatal(self):
        path = self.write([
            LEGAL,
            HEADER,
            row("6700", "Roma Norte", "Colonia", "Cuauhtémoc", "CDMX", "CDMX", "06001", "Urbano"),
            "esto|no|es|una|fila",                 # pocas columnas
            row("", "Sin cp", "Colonia", "X", "Y", "Z", "1", "Urbano"),   # CP vacío
            row("9700A", "CP con letra", "Colonia", "X", "Y", "Z", "1", "Urbano"),
            row("123456", "CP largo", "Colonia", "X", "Y", "Z", "1", "Urbano"),
            "",                                     # línea vacía: ni se cuenta
            row(" 97000 ", "  Centro  ", "Colonia", "Mérida", "Yucatán", "Mérida", "97001", "Urbano"),
        ])
        report = LoadReport()
        records = load_records(path, report=report)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].cp, "06700")   # "6700" rellenado
        self.assertEqual(records[1].cp, "97000")   # espacios recortados
        self.assertEqual(records[1].neighborhood, "Centro")
        self.assertEqual(report.read, 6)
        self.assertEqual(report.loaded, 2)
        self.assertEqual(report.skipped, 4)
        self.assertEqual(report.padded_cp, 1)

    def test_empty_file_or_without_header(self):
        self.assertEqual(len(load_records(self.write([LEGAL]))), 0)
        self.assertEqual(len(load_records(self.write([]))), 0)

    def test_columns_found_by_header_name(self):
        # Mismo contenido con las columnas en otro orden.
        path = self.write([
            LEGAL,
            "D_mnpio|d_codigo|d_asenta|d_tipo_asenta|d_estado|d_ciudad|d_zona|c_oficina",
            "Mérida|97000|Centro|Colonia|Yucatán|Mérida|Urbano|97001",
        ])
        records = load_records(path)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].municipality, "Mérida")
        self.assertEqual(records[0].cp, "97000")
        self.assertEqual(records[0].office, "97001")

    def test_real_file_if_present(self):
        path = os.path.join(os.path.dirname(__file__), "..", "data", "CPdescarga.txt")
        if not os.path.exists(path):
            self.skipTest("data/CPdescarga.txt no está en esta máquina")
        report = LoadReport()
        records = load_records(path, report=report)
        self.assertGreater(len(records), 100000)
        self.assertEqual(report.loaded, len(records))
        for i in range(0, len(records), 997):
            self.assertEqual(len(records[i].cp), 5)


if __name__ == "__main__":
    unittest.main()
