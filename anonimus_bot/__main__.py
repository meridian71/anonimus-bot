"""CLI entrypoint."""

from __future__ import annotations

import asyncio
import logging

from .bot import AnonimusBot
from .config import Config
from .corrector import LanguageToolCorrector
from .store import QuestionerStore
from .telegram import TelegramAPI


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    config = Config.from_env()
    questioners = QuestionerStore(
        config.questioners_file,
        ids=config.initial_questioner_ids,
    )

    async with TelegramAPI(config.bot_token) as api:
        bot = AnonimusBot(
            api=api,
            group_id=config.group_id,
            questioners=questioners,
            admin_ids=config.admin_ids,
            corrector=LanguageToolCorrector(),
        )
        await bot.run()


if __name__ == "__main__":
    asyncio.run(main())
