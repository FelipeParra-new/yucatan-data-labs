"""Pilas de historial y cola de lotes (Gabriel)."""

import unittest

from core.history import BatchQueue, QueryHistory


def shout(query):
    return str(query).upper()


class HistoryTests(unittest.TestCase):
    def test_undo_on_an_empty_stack_returns_none(self):
        history = QueryHistory(shout)
        self.assertIsNone(history.undo())
        self.assertIsNone(history.redo())
        self.assertIsNone(history.current())
        history.run("merida")
        self.assertIsNone(history.undo())
        self.assertEqual(history.current().query, "merida")

    def test_undo_and_redo_round_trip(self):
        history = QueryHistory(shout)
        self.assertEqual(history.run("a"), "A")
        self.assertEqual(history.run("b"), "B")
        restored = history.undo()
        self.assertEqual(restored.query, "a")
        self.assertEqual(restored.result, "A")
        again = history.redo()
        self.assertEqual(again.query, "b")
        self.assertEqual(again.result, "B")

    def test_a_new_query_clears_redo(self):
        history = QueryHistory(shout)
        history.run("a")
        history.run("b")
        history.undo()
        history.run("c")
        self.assertIsNone(history.redo())
        self.assertEqual(history.current().query, "c")
        self.assertEqual(history.current().result, "C")
        back = history.undo()
        self.assertEqual(back.query, "a")

    def test_empty_batch_returns_empty_list(self):
        batch = BatchQueue(shout)
        self.assertEqual(batch.process_all(), [])
        self.assertEqual(len(batch), 0)

    def test_batch_is_fifo(self):
        batch = BatchQueue(shout)
        batch.enqueue("uno")
        batch.enqueue("dos")
        batch.enqueue("tres")
        self.assertEqual(len(batch), 3)
        self.assertEqual(batch.process_all(), ["UNO", "DOS", "TRES"])
        self.assertEqual(len(batch), 0)
        self.assertEqual(batch.process_all(), [])

    def test_a_failing_query_keeps_the_rest_of_the_batch(self):
        def fn(query):
            if query == "bad":
                raise ValueError("consulta invalida")
            return query

        batch = BatchQueue(fn)
        batch.enqueue("97000")
        batch.enqueue("bad")
        batch.enqueue("01000")
        self.assertEqual(batch.process_all(), ["97000", None, "01000"])
        self.assertEqual(batch.errors, [("bad", "consulta invalida")])
        self.assertEqual(len(batch), 0)

        batch.enqueue("97000")
        self.assertEqual(batch.process_all(), ["97000"])
        self.assertEqual(batch.errors, [])

    def test_history_without_engine_stores_the_query(self):
        history = QueryHistory()
        self.assertEqual(history.run("97000"), "97000")
        history.run("97100")
        self.assertEqual(history.undo().query, "97000")


if __name__ == "__main__":
    unittest.main()
