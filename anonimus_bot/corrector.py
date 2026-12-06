"""Spelling and punctuation correction for answers."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

logger = logging.getLogger(__name__)


class AnswerCorrector(Protocol):
    async def correct_text(self, text: str) -> str:
        """Return corrected text."""


class NoopCorrector:
    """Pass-through corrector for tests or disabled spellchecking."""

    async def correct_text(self, text: str) -> str:
        return text


@dataclass(frozen=True)
class LanguageToolMatch:
    offset: int
    length: int
    replacements: list[str]


class LanguageToolCorrector:
    """Correct spelling and punctuation via LanguageTool HTTP API."""

    def __init__(
        self,
        *,
        url: str = "https://api.languagetool.org/v2/check",
        language: str = "ru-RU",
        timeout: float = 30.0,
    ) -> None:
        self.url = url
        self.language = language
        self.timeout = timeout

    async def correct_text(self, text: str) -> str:
        if not text:
            return text
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.url,
                    data={"text": text, "language": self.language},
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("LanguageTool correction failed; sending original text: %s", exc)
            return text

        matches = _parse_matches(payload)
        return apply_language_tool_matches(text, matches)


def apply_language_tool_matches(text: str, matches: list[LanguageToolMatch] | list[dict[str, Any]]) -> str:
    """Apply LanguageTool matches to text.

    Replacements are applied from right to left so offsets remain valid.
    The first suggested replacement is used.
    """
    result = text
    for match in sorted(_parse_matches({"matches": matches}), key=lambda m: m.offset, reverse=True):
        if match.offset < 0 or match.offset > len(result):
            continue
        if match.offset + match.length > len(result):
            continue
        replacement = match.replacements[0] if match.replacements else ""
        result = result[: match.offset] + replacement + result[match.offset + match.length :]
    return result


def _parse_matches(payload: dict[str, Any]) -> list[LanguageToolMatch]:
    raw_matches = payload.get("matches", [])
    if not isinstance(raw_matches, list):
        return []

    matches: list[LanguageToolMatch] = []
    for raw in raw_matches:
        if isinstance(raw, LanguageToolMatch):
            matches.append(raw)
            continue
        if not isinstance(raw, dict):
            continue
        try:
            offset = int(raw["offset"])
            length = int(raw["length"])
        except (KeyError, TypeError, ValueError):
            continue

        replacements: list[str] = []
        raw_replacements = raw.get("replacements", [])
        if isinstance(raw_replacements, list):
            for item in raw_replacements:
                if isinstance(item, dict) and isinstance(item.get("value"), str):
                    replacements.append(item["value"])
                elif isinstance(item, str):
                    replacements.append(item)

        matches.append(
            LanguageToolMatch(
                offset=offset,
                length=length,
                replacements=replacements,
            )
        )
    return matches
