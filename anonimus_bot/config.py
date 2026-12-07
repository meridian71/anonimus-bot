"""Runtime configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    bot_token: str
    group_id: int
    admin_ids: set[int]
    superadmin_ids: set[int]
    initial_questioner_ids: set[int]
    questioners_file: Path

    @classmethod
    def from_env(cls) -> "Config":
        token = _require("BOT_TOKEN").strip()
        group_id = int(_require("GROUP_ID"))
        return cls(
            bot_token=token,
            group_id=group_id,
            admin_ids=parse_id_set(os.environ.get("ADMIN_IDS", "")),
            superadmin_ids=parse_id_set(os.environ.get("SUPERADMIN_IDS", "")),
            initial_questioner_ids=parse_id_set(os.environ.get("QUESTIONER_IDS", "")),
            questioners_file=Path(os.environ.get("QUESTIONERS_FILE", "data/questioners.json")),
        )


def parse_id_set(raw: str | None) -> set[int]:
    if not raw:
        return set()
    ids: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            ids.add(int(part))
        except ValueError:
            continue
    return ids


def _require(name: str) -> str:
    value = os.environ.get(name)
    if value is None or value == "":
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _optional_int(raw: str | None) -> int | None:
    if raw is None or raw.strip() == "":
        return None
    return int(raw)
