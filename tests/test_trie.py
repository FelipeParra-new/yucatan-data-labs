import unittest

from core.record import Record
from core.trie import Trie


def rec(cp, name):
    return Record(cp, name, "Colonia", "Mérida", "Yucatán", "Mérida", "Urbano", "97001")


def names(records):
    return [r.neighborhood for r in records]


class TestTrie(unittest.TestCase):
    def build(self):
        trie = Trie()
        for cp, name in [
            ("97000", "Centro"),
            ("97130", "Montejo"),
            ("97070", "García Ginerés"),
            ("97000", "Centro Histórico"),
            ("97119", "Garcia Gineres Norte"),
            ("97200", "Chuburná"),
        ]:
            trie.insert(name, rec(cp, name))
        return trie

    def test_empty_trie(self):
        trie = Trie()
        self.assertEqual(trie.autocomplete("a", 5), [])
        self.assertEqual(trie.autocomplete("", 5), [])
        self.assertEqual(trie.word_count(), 0)

    def test_prefix_basic_and_alphabetical(self):
        results = self.build().autocomplete("cen", 10)
        self.assertEqual(names(results), ["Centro", "Centro Histórico"])

    def test_prefix_equal_to_full_name_comes_first(self):
        results = self.build().autocomplete("centro", 10)
        self.assertEqual(names(results), ["Centro", "Centro Histórico"])

    def test_accents_and_case_are_ignored(self):
        trie = Trie()
        trie.insert("Mérida", rec("97000", "Mérida"))
        for prefix in ["mer", "MÉR", "Mér", "  mer  "]:
            self.assertEqual(names(trie.autocomplete(prefix, 5)), ["Mérida"], prefix)
        trie2 = Trie()
        trie2.insert("merida", rec("97000", "merida"))
        self.assertEqual(len(trie2.autocomplete("Méri", 5)), 1)

    def test_accented_and_plain_spelling_share_a_path(self):
        results = self.build().autocomplete("garcia gineres", 10)
        self.assertEqual(names(results), ["García Ginerés", "Garcia Gineres Norte"])

    def test_empty_prefix_returns_first_k_alphabetically(self):
        results = self.build().autocomplete("", 3)
        self.assertEqual(names(results), ["Centro", "Centro Histórico", "Chuburná"])

    def test_empty_prefix_with_big_k_returns_everything(self):
        self.assertEqual(len(self.build().autocomplete("", 100)), 6)

    def test_no_results(self):
        trie = self.build()
        self.assertEqual(trie.autocomplete("zzz", 5), [])
        self.assertEqual(trie.autocomplete("cex", 5), [])
        self.assertEqual(trie.autocomplete("centro historico norte", 5), [])

    def test_k_limits_results(self):
        trie = self.build()
        self.assertEqual(len(trie.autocomplete("c", 2)), 2)
        self.assertEqual(len(trie.autocomplete("c", 1)), 1)
        self.assertEqual(trie.autocomplete("c", 0), [])
        self.assertEqual(trie.autocomplete("c", -3), [])

    def test_same_name_in_several_postal_codes_gives_one_result_each(self):
        trie = Trie()
        trie.insert("Centro", rec("97000", "Centro"))
        trie.insert("Centro", rec("97001", "Centro"))
        trie.insert("Centro", rec("97002", "Centro"))
        results = trie.autocomplete("cen", 10)
        self.assertEqual([r.cp for r in results], ["97000", "97001", "97002"])
        self.assertEqual(trie.word_count(), 1)
        self.assertEqual(trie.record_count(), 3)
        self.assertEqual(len(trie.autocomplete("cen", 2)), 2)

    def test_blank_names_are_ignored(self):
        trie = Trie()
        trie.insert("", rec("97000", ""))
        trie.insert("   ", rec("97000", " "))
        self.assertEqual(trie.record_count(), 0)
        self.assertEqual(trie.autocomplete("", 5), [])

    def test_insertion_order_does_not_change_result_order(self):
        words = ["zeta", "alfa", "beta", "alfombra", "al", "b"]
        a = Trie()
        b = Trie()
        for w in words:
            a.insert(w, w)
        for w in reversed(words):
            b.insert(w, w)
        expected = ["al", "alfa", "alfombra", "b", "beta", "zeta"]
        self.assertEqual(a.autocomplete("", 10), expected)
        self.assertEqual(b.autocomplete("", 10), expected)

    def test_shared_prefixes_share_nodes(self):
        trie = Trie()
        trie.insert("casa", "1")
        trie.insert("casas", "2")
        trie.insert("caso", "3")
        # raíz + c,a,s,a + s + o = 7
        self.assertEqual(trie.node_count(), 7)
        self.assertEqual(trie.word_count(), 3)

    def test_very_long_name_does_not_hit_recursion_limit(self):
        trie = Trie()
        long_name = "a" * 5000
        trie.insert(long_name, "largo")
        self.assertEqual(trie.autocomplete("a", 5), ["largo"])
        self.assertEqual(trie.autocomplete("a" * 4999, 5), ["largo"])
        self.assertEqual(trie.autocomplete("a" * 5001, 5), [])

    def test_many_siblings(self):
        trie = Trie()
        letters = "qwertyuiopasdfghjklzxcvbnm"
        for ch in letters:
            trie.insert(ch + "x", ch)
        self.assertEqual(trie.autocomplete("", 100), [c for c in "abcdefghijklmnopqrstuvwxyz"])
        self.assertEqual(trie.autocomplete("m", 5), ["m"])


if __name__ == "__main__":
    unittest.main()
