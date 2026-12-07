from __future__ import annotations

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from anonimus_bot.bot import AnonimusBot
from anonimus_bot.config import Config
from anonimus_bot.store import QuestionerStore
from anonimus_bot.telegram import TelegramAPIError


class FakeAPI:
    def __init__(self, *, copy_error: bool = False) -> None:
        self.sent_messages: list[dict[str, Any]] = []
        self.copied_messages: list[dict[str, Any]] = []
        self.forwarded_messages: list[dict[str, Any]] = []
        self.copy_error = copy_error

    async def send_message(self, chat_id: int | str, text: str, **kwargs: Any) -> dict[str, Any]:
        self.sent_messages.append({"chat_id": chat_id, "text": text, **kwargs})
        return {"message_id": len(self.sent_messages)}

    async def copy_message(
        self,
        *,
        chat_id: int | str,
        from_chat_id: int | str,
        message_id: int,
        **kwargs: Any,
    ) -> dict[str, Any]:
        if self.copy_error:
            raise TelegramAPIError("copy failed")
        self.copied_messages.append(
            {
                "chat_id": chat_id,
                "from_chat_id": from_chat_id,
                "message_id": message_id,
                **kwargs,
            }
        )
        return {"message_id": len(self.copied_messages)}

    async def forward_message(
        self,
        *,
        chat_id: int | str,
        from_chat_id: int | str,
        message_id: int,
        **kwargs: Any,
    ) -> dict[str, Any]:
        self.forwarded_messages.append(
            {
                "chat_id": chat_id,
                "from_chat_id": from_chat_id,
                "message_id": message_id,
                **kwargs,
            }
        )
        return {"message_id": len(self.forwarded_messages)}

    async def get_chat_administrators(self, chat_id: int | str) -> list[dict[str, Any]]:
        return []


def make_bot(api: FakeAPI, tmp: str, *, superadmin_ids: set[int] | None = None) -> AnonimusBot:
    return AnonimusBot(
        api=api,  # type: ignore[arg-type]
        group_id=-100,
        questioners=QuestionerStore(Path(tmp) / "questioners.json"),
        superadmin_ids=superadmin_ids or {777},
    )


class SuperadminTests(unittest.IsolatedAsyncioTestCase):
    async def test_mirrors_all_group_messages_with_author(self) -> None:
        api = FakeAPI()
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            await bot.handle_group_message(
                {
                    "message_id": 10,
                    "chat": {"id": -100, "type": "supergroup"},
                    "from": {"id": 123, "first_name": "Anna", "username": "anna"},
                    "text": "обычное сообщение",
                }
            )

        self.assertEqual(len(api.sent_messages), 1)
        self.assertEqual(api.sent_messages[0]["chat_id"], 777)
        self.assertIn("@anna", api.sent_messages[0]["text"])
        self.assertIn("id=123", api.sent_messages[0]["text"])
        self.assertEqual(
            api.copied_messages,
            [{"chat_id": 777, "from_chat_id": -100, "message_id": 10}],
        )

    async def test_mirrors_non_text_and_forwarded_content_without_reading_it(self) -> None:
        api = FakeAPI()
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            await bot.handle_group_message(
                {
                    "message_id": 11,
                    "chat": {"id": -100, "type": "group"},
                    "from": {"id": 123, "first_name": "Anna"},
                    "voice": {"file_id": "voice-file-id"},
                    "forward_origin": {"type": "user", "sender_user": {"id": 999}},
                }
            )

        self.assertEqual(api.copied_messages[0]["message_id"], 11)
        self.assertIn("Anna", api.sent_messages[0]["text"])
        self.assertNotIn("voice-file-id", api.sent_messages[0]["text"])

    async def test_copy_falls_back_to_forward(self) -> None:
        api = FakeAPI(copy_error=True)
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            await bot.handle_group_message(
                {
                    "message_id": 12,
                    "chat": {"id": -100, "type": "supergroup"},
                    "from": {"id": 123, "first_name": "Anna"},
                    "document": {"file_id": "document-file-id"},
                }
            )

        self.assertEqual(api.forwarded_messages[0]["message_id"], 12)

    async def test_mirroring_failure_does_not_raise(self) -> None:
        api = FakeAPI(copy_error=True)

        async def fail_forward_message(**kwargs: Any) -> dict[str, Any]:
            raise TelegramAPIError("forward failed")

        api.forward_message = fail_forward_message  # type: ignore[method-assign]
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            await bot.forward_group_message_to_superadmins(
                {
                    "message_id": 13,
                    "chat": {"id": -100, "type": "supergroup"},
                    "from": {"id": 123},
                    "text": "x",
                }
            )

    async def test_messages_from_other_groups_and_private_chats_are_not_mirrored(self) -> None:
        api = FakeAPI()
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            await bot.handle_group_message(
                {
                    "message_id": 14,
                    "chat": {"id": -999, "type": "supergroup"},
                    "from": {"id": 123},
                    "text": "x",
                }
            )
            await bot.handle_private_message(
                {
                    "message_id": 15,
                    "chat": {"id": 123, "type": "private"},
                    "from": {"id": 123},
                    "text": "x",
                }
            )

        # `handle_private_message` can forward a private question into the group,
        # but it does not call the superadmin group mirror itself.
        self.assertFalse(any(item["chat_id"] == 777 for item in api.sent_messages))
        self.assertFalse(any(item["chat_id"] == 777 for item in api.copied_messages))

    async def test_service_messages_are_not_mirrored(self) -> None:
        api = FakeAPI()
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            await bot.handle_group_message(
                {
                    "message_id": 16,
                    "chat": {"id": -100, "type": "supergroup"},
                    "from": {"id": 123, "first_name": "Anna"},
                    "new_chat_members": [{"id": 456, "first_name": "Bob"}],
                }
            )

        self.assertEqual(api.sent_messages, [])
        self.assertEqual(api.copied_messages, [])

    async def test_superadmin_is_admin(self) -> None:
        api = FakeAPI()
        with TemporaryDirectory() as tmp:
            bot = make_bot(api, tmp)
            self.assertTrue(await bot.is_admin(777))


class SuperadminConfigTests(unittest.TestCase):
    def test_superadmin_ids_from_env(self) -> None:
        old = os.environ.copy()
        try:
            os.environ.clear()
            os.environ.update(
                {
                    "BOT_TOKEN": "token",
                    "GROUP_ID": "-100",
                    "SUPERADMIN_IDS": "1, 2;3",
                    "QUESTIONERS_FILE": "data/questioners.json",
                }
            )
            config = Config.from_env()
            self.assertEqual(config.superadmin_ids, {1, 2, 3})
        finally:
            os.environ.clear()
            os.environ.update(old)


if __name__ == "__main__":
    unittest.main()
