"""Persistent questioner roster and in-memory thread mapping."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Thread:
    """A question forwarded to the group."""

    group_message_id: int
    asker_id: int
    asker_name: str
    question: str


@dataclass(frozen=True)
class AnswerLink:
    """Map a private answer sent to a questioner back to the group answer."""

    asker_id: int
    private_chat_id: int
    private_message_id: int
    group_message_id: int
    question_group_message_id: int


class QuestionerStore:
    """Set of Telegram user IDs allowed to ask questions."""

    def __init__(self, path: str | os.PathLike[str], ids: Iterable[int] | None = None) -> None:
        self.path = Path(path)
        self._ids: set[int] = {int(x) for x in (ids or ())}
        self.load()

    def load(self) -> None:
        """Load IDs from JSON if the file exists; ignore malformed data."""
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if isinstance(raw, list):
            self._ids = {int(x) for x in raw if _is_int_like(x)}
        elif isinstance(raw, dict):
            ids = raw.get("ids", [])
            if isinstance(ids, list):
                self._ids = {int(x) for x in ids if _is_int_like(x)}

    def save(self) -> None:
        """Atomically persist sorted IDs."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = sorted(self._ids)
        fd, tmp_name = tempfile.mkstemp(prefix=self.path.name + ".", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            os.replace(tmp_name, self.path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def add(self, user_id: int) -> bool:
        before = len(self._ids)
        self._ids.add(int(user_id))
        changed = len(self._ids) != before
        if changed:
            self.save()
        return changed

    def remove(self, user_id: int) -> bool:
        user_id = int(user_id)
        if user_id not in self._ids:
            return False
        self._ids.remove(user_id)
        self.save()
        return True

    def __contains__(self, user_id: object) -> bool:
        try:
            return int(user_id) in self._ids  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return False

    def __iter__(self):
        return iter(sorted(self._ids))

    @property
    def ids(self) -> set[int]:
        return set(self._ids)


class ThreadStore:
    """In-memory mapping: group message_id -> original asker."""

    def __init__(self) -> None:
        self._threads: dict[int, Thread] = {}

    def add(self, thread: Thread) -> None:
        self._threads[thread.group_message_id] = thread

    def get_by_group_message_id(self, message_id: int) -> Thread | None:
        return self._threads.get(int(message_id))

    def __len__(self) -> int:
        return len(self._threads)


class AnswerStore:
    """In-memory mapping: private answer in asker chat -> group answer."""

    def __init__(self) -> None:
        self._links: dict[tuple[int, int], AnswerLink] = {}

    def add(self, link: AnswerLink) -> None:
        self._links[(int(link.private_chat_id), int(link.private_message_id))] = link

    def get_by_private_message(self, private_chat_id: int, private_message_id: int) -> AnswerLink | None:
        return self._links.get((int(private_chat_id), int(private_message_id)))

    def __len__(self) -> int:
        return len(self._links)


def _is_int_like(value: object) -> bool:
    try:
        int(value)  # type: ignore[arg-type]
        return True
    except (TypeError, ValueError):
        return False
