import tempfile
import unittest
from pathlib import Path

from anonimus_bot.store import AnswerLink, AnswerStore, QuestionerStore, Thread, ThreadStore


class QuestionerStoreTests(unittest.TestCase):
    def test_add_remove_persist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "questioners.json"
            store = QuestionerStore(path)

            self.assertTrue(store.add(123))
            self.assertFalse(store.add(123))
            self.assertIn(123, store)
            self.assertEqual(store.ids, {123})

            # reload from disk
            reloaded = QuestionerStore(path)
            self.assertIn(123, reloaded)

            self.assertTrue(reloaded.remove(123))
            self.assertFalse(reloaded.remove(123))
            self.assertNotIn(123, reloaded)

    def test_ignores_malformed_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "questioners.json"
            path.write_text("not json", encoding="utf-8")
            store = QuestionerStore(path)
            self.assertEqual(store.ids, set())

    def test_seed_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = QuestionerStore(Path(tmp) / "q.json", ids=[1, 2, 2])
            self.assertEqual(store.ids, {1, 2})


class AnswerStoreTests(unittest.TestCase):
    def test_private_answer_mapping(self) -> None:
        store = AnswerStore()
        link = AnswerLink(
            asker_id=5,
            private_chat_id=5,
            private_message_id=100,
            group_message_id=200,
            question_group_message_id=50,
        )
        store.add(link)
        self.assertEqual(len(store), 1)
        self.assertEqual(store.get_by_private_message(5, 100), link)
        self.assertIsNone(store.get_by_private_message(5, 999))
        self.assertIsNone(store.get_by_private_message(999, 100))


class ThreadStoreTests(unittest.TestCase):
    def test_mapping(self) -> None:
        threads = ThreadStore()
        threads.add(
            Thread(
                group_message_id=10,
                asker_id=5,
                asker_name="user",
                question="hi",
            )
        )
        self.assertEqual(len(threads), 1)
        thread = threads.get_by_group_message_id(10)
        self.assertIsNotNone(thread)
        assert thread is not None
        self.assertEqual(thread.asker_id, 5)
        self.assertIsNone(threads.get_by_group_message_id(999))


if __name__ == "__main__":
    unittest.main()
