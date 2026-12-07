# Anonymous Telegram Q&A bot

Anonymous Q&A bot for Telegram. Questioners ask in private; the bot saves each question and forwards it to a group where all members see the author. Questioners can send text, voice messages, media, files, or forwarded messages. Anyone in the group can answer with `reply`; the bot sends that answer back to the questioner in private. Questioners are hidden from each other.

## Requirements

- Python 3.10+
- `httpx` (`pip install -r requirements.txt`)

## Configuration

Copy `.env.example` to `.env` or export environment variables:

```bash
BOT_TOKEN=...        # from BotFather
GROUP_ID=...         # group chat id, usually -100...
QUESTIONER_IDS=...   # comma-separated Telegram user IDs
ADMIN_IDS=...        # comma-separated IDs allowed to add/remove questioners
QUESTIONERS_FILE=data/questioners.json
```

The bot must be a group admin able to read messages and send messages. Long polling is used; no webhook is configured. Group participants can talk to each other; only replies to a bot's question message are routed to questioners. The bot tries to set its display name to `Виктория Викторовна`.

## Run

```bash
python -m anonimus_bot
```

## Questioner roster

Dynamic add/remove from the group by admins:

```text
/add_questioner <telegram_id>
/remove_questioner <telegram_id>
/list_questioners
```

Only group admins or IDs in `ADMIN_IDS` can manage the roster.

## Answer routing

A group member's answer must be a `reply` in the group to a message sent by the bot. The bot maps `group_message_id -> asker_id`, then delivers the answer to the questioner privately. Anyone in the group can answer a bot question. `SPECIALIST_ID` is not required.

Text answers are checked for spelling and punctuation before delivery. The default corrector uses LanguageTool (`https://api.languagetool.org/v2/check`, `ru-RU`); `LANGUAGE_TOOL_URL` can point to a self-hosted LanguageTool server. If the service is unavailable, the original text is sent. Corrections are applied right-to-left using the first suggested replacement. Non-text answers are not spellchecked.

Answers can be text, voice messages, documents, photos, videos, audio, or forwarded files. Ordinary group communication and group participants' replies to each other are not forwarded to questioners; only replies to the bot's specific question messages are routed. Questioners can reply to a private answer with a clarification; it is forwarded to the group as a reply to the original answer.

## Tests

```bash
python -m unittest discover -s tests
```
