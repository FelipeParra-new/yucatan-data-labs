import unittest

from core.text import normalize, normalize_cp


class TestNormalize(unittest.TestCase):
    def test_accents_and_case(self):
        self.assertEqual(normalize("Mérida"), "merida")
        self.assertEqual(normalize("NIÑO"), "nino")
        self.assertEqual(normalize("Güemes"), "guemes")

    def test_spaces(self):
        self.assertEqual(normalize("  San   José  "), "san jose")

    def test_empty(self):
        self.assertEqual(normalize(""), "")
        self.assertEqual(normalize("   "), "")


class TestNormalizeCp(unittest.TestCase):
    def test_pads_with_zeros(self):
        self.assertEqual(normalize_cp("6700"), "06700")
        self.assertEqual(normalize_cp(6700), "06700")

    def test_valid(self):
        self.assertEqual(normalize_cp("97000"), "97000")
        self.assertEqual(normalize_cp(" 97000 "), "97000")

    def test_invalid(self):
        self.assertIsNone(normalize_cp("abc"))
        self.assertIsNone(normalize_cp(""))
        self.assertIsNone(normalize_cp("123456"))
        self.assertIsNone(normalize_cp("-5"))
        self.assertIsNone(normalize_cp("d_codigo"))


if __name__ == "__main__":
    unittest.main()
