"""Pure formatting helpers for Telegram messages."""

from __future__ import annotations

from typing import Any


def author_display(user: dict[str, Any]) -> str:
    """Return a human-readable author label; never hides the author."""
    username = user.get("username")
    if isinstance(username, str) and username:
        return f"@{username}"
    first = user.get("first_name")
    last = user.get("last_name")
    name = " ".join(part for part in (first, last) if isinstance(part, str) and part)
    return name or "unknown"


def extract_text(message: dict[str, Any]) -> str:
    """Return text/caption for a message, or an empty string."""
    text = message.get("text")
    if isinstance(text, str) and text:
        return text
    caption = message.get("caption")
    if isinstance(caption, str) and caption:
        return caption
    return ""


def format_question(message: dict[str, Any]) -> str:
    """Format a question for group delivery when forwarding is unavailable."""
    user = message.get("from") or {}
    user_id = user.get("id", "unknown")
    author = author_display(user)
    body = extract_text(message) or "(non-text message)"
    return f"Question from {author} (id={user_id}):\n\n{body}"
