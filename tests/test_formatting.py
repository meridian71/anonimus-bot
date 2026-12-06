import unittest

from anonimus_bot.formatting import author_display, extract_text, format_question


class FormattingTests(unittest.TestCase):
    def test_author_display(self) -> None:
        self.assertEqual(author_display({"id": 1, "username": "alice"}), "@alice")
        self.assertEqual(
            author_display({"id": 1, "first_name": "Alice", "last_name": "Smith"}),
            "Alice Smith",
        )
        self.assertEqual(author_display({"id": 1}), "unknown")

    def test_extract_text(self) -> None:
        self.assertEqual(extract_text({"text": "hello"}), "hello")
        self.assertEqual(extract_text({"caption": "photo caption"}), "photo caption")
        self.assertEqual(extract_text({}), "")

    def test_format_question_not_anonymous_in_group(self) -> None:
        message = {"from": {"id": 42, "username": "bob"}, "text": "question"}
        formatted = format_question(message)
        self.assertIn("@bob", formatted)
        self.assertIn("id=42", formatted)
        self.assertIn("question", formatted)


if __name__ == "__main__":
    unittest.main()
