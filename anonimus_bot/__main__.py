"""CLI entrypoint."""

from __future__ import annotations

import asyncio
import logging
import os

from .bot import AnonimusBot
from .config import Config
from .corrector import LanguageToolCorrector
from .health import start_health_server, stop_health_server
from .store import QuestionerStore
from .telegram import TelegramAPI


def _load_dotenv() -> None:
    """Load a local .env file when python-dotenv is available."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


async def main() -> None:
    _load_dotenv()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    # httpx logs request URLs at INFO level, which would leak the bot token.
    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    config = Config.from_env()
    questioners = QuestionerStore(
        config.questioners_file,
        ids=config.initial_questioner_ids,
    )

    health_server = start_health_server()
    try:
        async with TelegramAPI(config.bot_token) as api:
            bot = AnonimusBot(
                api=api,
                group_id=config.group_id,
                questioners=questioners,
                admin_ids=config.admin_ids,
                superadmin_ids=config.superadmin_ids,
                corrector=LanguageToolCorrector(
                    url=os.environ.get("LANGUAGE_TOOL_URL", "https://api.languagetool.org/v2/check"),
                ),
            )
            await bot.run()
    finally:
        stop_health_server(health_server)


if __name__ == "__main__":
    asyncio.run(main())
