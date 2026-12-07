"""Anonymous Telegram Q&A bot logic."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from .corrector import AnswerCorrector, NoopCorrector
from .formatting import author_display
from .store import AnswerLink, AnswerStore, QuestionerStore, Thread, ThreadStore
from .telegram import TelegramAPI, TelegramAPIError

logger = logging.getLogger(__name__)


BOT_DISPLAY_NAME = "Fin"

_CONTENT_KEYS = (
    "text",
    "caption",
    "photo",
    "voice",
    "audio",
    "video",
    "video_note",
    "document",
    "animation",
    "sticker",
    "location",
    "venue",
    "contact",
    "poll",
    "dice",
    "game",
    "story",
    "invoice",
    "successful_payment",
    "paid_media",
)


class AnonimusBot:
    def __init__(
        self,
        *,
        api: TelegramAPI,
        group_id: int,
        questioners: QuestionerStore,
        admin_ids: set[int] | None = None,
        superadmin_ids: set[int] | None = None,
        corrector: AnswerCorrector | None = None,
    ) -> None:
        self.api = api
        self.group_id = int(group_id)
        self.questioners = questioners
        self.admin_ids = {int(x) for x in (admin_ids or set())}
        self.superadmin_ids = {int(x) for x in (superadmin_ids or set())}
        self.corrector: AnswerCorrector = corrector or NoopCorrector()
        self.threads = ThreadStore()
        self.answer_links = AnswerStore()
        self.bot_id: int | None = None

    async def run(self) -> None:
        me = await self.api.get_me()
        self.bot_id = int(me["id"])
        logger.info("Started as @%s id=%s", me.get("username"), self.bot_id)

        # Telegram private-message sender is always the bot itself.
        # Set bot display name to exactly "Fin"; no @username is added to message text.
        try:
            await self.api.set_my_name(BOT_DISPLAY_NAME)
        except TelegramAPIError:
            logger.warning("setMyName failed; bot display name may remain unchanged", exc_info=True)

        offset: int | None = None
        while True:
            try:
                updates = await self.api.get_updates(
                    offset=offset,
                    timeout=30,
                    allowed_updates=["message"],
                )
            except TelegramAPIError:
                logger.exception("getUpdates failed; retrying")
                await asyncio.sleep(1.0)
                continue

            for update in updates:
                try:
                    update_id = int(update["update_id"])
                except (KeyError, TypeError, ValueError):
                    continue
                offset = update_id + 1
                try:
                    await self.handle_update(update)
                except Exception:
                    logger.exception("Failed to handle update id=%s", update_id)

    async def handle_update(self, update: dict[str, Any]) -> None:
        message = update.get("message")
        if not isinstance(message, dict):
            return

        chat = message.get("chat") or {}
        chat_type = chat.get("type")

        if chat_type == "private":
            await self.handle_private_message(message)
            return

        if chat_type in ("group", "supergroup"):
            await self.handle_group_message(message)
            return

    async def handle_private_message(self, message: dict[str, Any]) -> None:
        user = message.get("from") or {}
        try:
            user_id = int(user["id"])
        except (KeyError, TypeError, ValueError):
            return

        text = message.get("text") or ""
        if isinstance(text, str) and text.startswith("/start"):
            if user_id in self.superadmin_ids:
                await self.api.send_message(
                    chat_id=user_id,
                    text=(
                        "Привет, суперадмин. Я бот Fin.\n"
                        "Буду присылать сюда сообщения из группы.\n\n"
                        "Команды:\n"
                        "/add_questioner <id>\n"
                        "/remove_questioner <id>\n"
                        "/list_questioners"
                    ),
                )
                return
            if await self.is_admin(user_id):
                await self.api.send_message(
                    chat_id=user_id,
                    text=(
                        "Привет. Вы админ бота Fin.\n\n"
                        "Команды:\n"
                        "/add_questioner <id>\n"
                        "/remove_questioner <id>\n"
                        "/list_questioners"
                    ),
                )
                return
            if user_id in self.questioners:
                await self.api.send_message(
                    chat_id=user_id,
                    text="Привет. Напишите ваш вопрос, и я передам его в группу.",
                )
                return
            return

        # Admin commands work in private chat (from the bot), not only in group.
        if isinstance(text, str) and text.startswith("/") and await self.is_admin(user_id):
            if await self.handle_admin_command(message):
                return

        if user_id not in self.questioners:
            return

        if await self.forward_questioner_reply(message, user_id):
            return

        await self.forward_question(message)

    async def handle_group_message(self, message: dict[str, Any]) -> None:
        chat = message.get("chat") or {}
        try:
            chat_id = int(chat["id"])
        except (KeyError, TypeError, ValueError):
            return
        if chat_id != self.group_id:
            return

        await self.forward_group_message_to_superadmins(message)
        text = message.get("text") or ""
        if isinstance(text, str) and text.startswith("/"):
            if await self.handle_admin_command(message):
                return

        await self.handle_group_reply(message)

    async def forward_group_message_to_superadmins(self, message: dict[str, Any]) -> None:
        """Mirror every received group message to superadmins, naming the author."""
        if not self.superadmin_ids:
            return

        try:
            source_message_id = int(message["message_id"])
        except (KeyError, TypeError, ValueError):
            return

        if not _has_visible_content(message):
            return

        author = _format_group_author(message)
        for superadmin_id in sorted(self.superadmin_ids):
            try:
                await self.api.send_message(
                    chat_id=superadmin_id,
                    text=f"Автор: {author}",
                )
                try:
                    await self.api.copy_message(
                        chat_id=superadmin_id,
                        from_chat_id=self.group_id,
                        message_id=source_message_id,
                    )
                except TelegramAPIError:
                    await self.api.forward_message(
                        chat_id=superadmin_id,
                        from_chat_id=self.group_id,
                        message_id=source_message_id,
                    )
            except TelegramAPIError as exc:
                logger.warning(
                    "Failed to mirror group message to superadmin id=%s: %s",
                    superadmin_id,
                    type(exc).__name__,
                )

    async def forward_question(self, message: dict[str, Any]) -> None:
        user = message.get("from") or {}
        chat = message.get("chat") or {}
        try:
            asker_id = int(user["id"])
            source_chat_id = int(chat["id"])
            message_id = int(message["message_id"])
        except (KeyError, TypeError, ValueError):
            return

        try:
            sent = await self.api.forward_message(
                chat_id=self.group_id,
                from_chat_id=source_chat_id,
                message_id=message_id,
            )
        except TelegramAPIError:
            logger.exception("forwardMessage failed; falling back to copyMessage")
            sent = await self.api.copy_message(
                chat_id=self.group_id,
                from_chat_id=source_chat_id,
                message_id=message_id,
            )

        try:
            group_message_id = int(sent["message_id"])
        except (KeyError, TypeError, ValueError):
            logger.warning("forwardMessage response missing message_id")
            return

        self.threads.add(
            Thread(
                group_message_id=group_message_id,
                asker_id=asker_id,
            )
        )

    async def handle_group_reply(self, message: dict[str, Any]) -> None:
        if self.bot_id is None:
            return

        reply = message.get("reply_to_message")
        if not isinstance(reply, dict):
            return

        try:
            reply_message_id = int(reply["message_id"])
            reply_chat_id = int((reply.get("chat") or {}).get("id", self.group_id))
            reply_from_id = int((reply.get("from") or {}).get("id", -1))
            answer_message_id = int(message["message_id"])
        except (KeyError, TypeError, ValueError):
            return

        if reply_chat_id != self.group_id:
            return
        if reply_from_id != self.bot_id:
            return

        thread = self.threads.get_by_group_message_id(reply_message_id)
        if thread is None:
            return

        # Answer can be any non-service message type: text, voice, document, photo, video, audio, forwarded file, etc.
        # Text answers are checked for spelling and punctuation before delivery.
        try:
            raw_text = message.get("text")
            if isinstance(raw_text, str):
                corrected_text = await self.corrector.correct_text(raw_text)
                sent_answer = await self.api.send_message(chat_id=thread.asker_id, text=corrected_text)
            else:
                # Non-text answers cannot be spellchecked; deliver the original message content.
                sent_answer = await self.api.copy_message(
                    chat_id=thread.asker_id,
                    from_chat_id=self.group_id,
                    message_id=answer_message_id,
                )
        except TelegramAPIError:
            logger.exception("Failed to deliver answer to asker_id=%s", thread.asker_id)
            return

        try:
            private_message_id = int(sent_answer["message_id"])
        except (KeyError, TypeError, ValueError):
            logger.warning("Answer delivery response missing message_id")
            return

        self.answer_links.add(
            AnswerLink(
                asker_id=thread.asker_id,
                private_chat_id=thread.asker_id,
                private_message_id=private_message_id,
                group_message_id=answer_message_id,
                question_group_message_id=thread.group_message_id,
            )
        )

    async def forward_questioner_reply(self, message: dict[str, Any], user_id: int) -> bool:
        """Forward a questioner's reply to an answer back to the group as a reply.

        A questioner can press reply on the private answer sent by the bot and clarify.
        The clarification can be text, voice, media, a file, or a forwarded message; it is copied as-is to the group
        and set as a reply to the original answer in the group.
        """
        if self.bot_id is None:
            return False

        reply = message.get("reply_to_message")
        if not isinstance(reply, dict):
            return False

        try:
            reply_message_id = int(reply["message_id"])
            reply_chat_id = int((reply.get("chat") or {}).get("id", user_id))
            reply_from_id = int((reply.get("from") or {}).get("id", -1))
        except (KeyError, TypeError, ValueError):
            return False

        if reply_chat_id != user_id:
            return False
        if reply_from_id != self.bot_id:
            return False

        answer_link = self.answer_links.get_by_private_message(user_id, reply_message_id)
        if answer_link is None:
            return False

        try:
            source_chat_id = int(message["chat"]["id"])
            clarification_message_id = int(message["message_id"])
        except (KeyError, TypeError, ValueError):
            return False

        try:
            await self.api.copy_message(
                chat_id=self.group_id,
                from_chat_id=source_chat_id,
                message_id=clarification_message_id,
                reply_parameters={"message_id": answer_link.group_message_id},
            )
        except TelegramAPIError:
            logger.exception("Failed to forward questioner clarification to group")
            return True

        return True

    async def handle_admin_command(self, message: dict[str, Any]) -> bool:
        chat = message.get("chat") or {}
        user = message.get("from") or {}
        text = message.get("text") or ""
        if not isinstance(text, str) or not text.startswith("/"):
            return False

        command, arg = _parse_command(text)
        if command not in {"/add_questioner", "/remove_questioner", "/list_questioners"}:
            return False

        try:
            chat_id = int(chat["id"])
            sender_id = int(user["id"])
        except (KeyError, TypeError, ValueError):
            return True

        if not await self.is_admin(sender_id):
            await self.api.send_message(
                chat_id=chat_id,
                text="Only admins can manage questioners.",
            )
            return True

        if command == "/list_questioners":
            ids = sorted(self.questioners.ids)
            body = "\n".join(str(x) for x in ids) if ids else "(empty)"
            await self.api.send_message(
                chat_id=chat_id,
                text=f"Questioners ({len(ids)}):\n{body}",
            )
            return True

        try:
            target_id = int(arg)
        except ValueError:
            await self.api.send_message(
                chat_id=chat_id,
                text=f"Usage: {command} <telegram_id>",
            )
            return True

        if command == "/add_questioner":
            changed = self.questioners.add(target_id)
            await self.api.send_message(
                chat_id=chat_id,
                text=f"Added questioner {target_id}." if changed else f"Questioner {target_id} already exists.",
            )
            return True

        changed = self.questioners.remove(target_id)
        await self.api.send_message(
            chat_id=chat_id,
            text=f"Removed questioner {target_id}." if changed else f"Questioner {target_id} not found.",
        )
        return True

    async def is_admin(self, user_id: int) -> bool:
        if user_id in self.admin_ids or user_id in self.superadmin_ids:
            return True
        try:
            admins = await self.api.get_chat_administrators(self.group_id)
        except TelegramAPIError:
            return False
        return any(int((a.get("user") or {}).get("id", -1)) == user_id for a in admins)


def _has_visible_content(message: dict[str, Any]) -> bool:
    """Return True when a group message carries user-visible content to mirror."""
    return any(key in message for key in _CONTENT_KEYS)


def _format_group_author(message: dict[str, Any]) -> str:
    """Return readable author name plus a stable numeric Telegram ID."""
    sender_chat = message.get("sender_chat")
    if isinstance(sender_chat, dict) and sender_chat:
        username = sender_chat.get("username")
        title = sender_chat.get("title")
        name = title if isinstance(title, str) and title else None
        if name is None and isinstance(username, str) and username:
            name = f"@{username}"
        chat_id = sender_chat.get("id", "unknown")
        return f"{name or 'unknown'} (id={chat_id})"

    user = message.get("from") or {}
    if not isinstance(user, dict):
        user = {}
    try:
        user_id: int | str = int(user["id"])
    except (KeyError, TypeError, ValueError):
        user_id = "unknown"
    return f"{author_display(user)} (id={user_id})"


def _parse_command(text: str) -> tuple[str, str]:
    parts = text.split(maxsplit=1)
    command = parts[0].split("@", 1)[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    return command, arg
