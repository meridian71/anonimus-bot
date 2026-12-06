import unittest

from anonimus_bot.corrector import LanguageToolMatch, NoopCorrector, apply_language_tool_matches


class CorrectorTests(unittest.TestCase):
    def test_apply_matches_right_to_left(self) -> None:
        text = "превет мир. как дела?"
        matches = [
            LanguageToolMatch(offset=0, length=6, replacements=["привет"]),
            LanguageToolMatch(offset=12, length=3, replacements=["как"]),
        ]
        self.assertEqual(apply_language_tool_matches(text, matches), "привет мир. как дела?")

    def test_punctuation_replacement(self) -> None:
        text = "привет мир, как дела"
        matches = [LanguageToolMatch(offset=10, length=1, replacements=[","])]
        self.assertEqual(apply_language_tool_matches(text, matches), "привет мир, как дела")

    def test_no_replacements_removes_match(self) -> None:
        text = "привет мир"
        matches = [LanguageToolMatch(offset=7, length=3, replacements=[])]
        self.assertEqual(apply_language_tool_matches(text, matches), "привет ")

    def test_ignores_invalid_matches(self) -> None:
        text = "abc"
        matches = [
            LanguageToolMatch(offset=-1, length=1, replacements=["x"]),
            LanguageToolMatch(offset=10, length=1, replacements=["x"]),
        ]
        self.assertEqual(apply_language_tool_matches(text, matches), "abc")

    def test_noop_corrector(self) -> None:
        import asyncio

        async def run() -> None:
            corrector = NoopCorrector()
            self.assertEqual(await corrector.correct_text("тест"), "тест")

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
