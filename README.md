# Anonymous Telegram Q&A bot

Anonymous Q&A bot for Telegram. Questioners ask in private; the bot saves each question and forwards it to a group where all members see the author. Questioners can send text, voice messages, media, files, or forwarded messages. Anyone in the group can answer with `reply`; the bot sends that answer back to the questioner in private. Questioners are hidden from each other.

## Requirements

- Python 3.10+
- `httpx`, `python-dotenv` (`pip install -r requirements.txt`)

## Configuration

Copy `.env.example` to `.env` and fill in real values. The bot loads `.env` automatically; exported environment variables still work and take priority.

```bash
BOT_TOKEN=...        # from BotFather
GROUP_ID=...         # group chat id, usually -100...
QUESTIONER_IDS=...   # comma-separated Telegram user IDs
ADMIN_IDS=...        # comma-separated IDs allowed to add/remove questioners
SUPERADMIN_IDS=...   # comma-separated IDs receiving every group message + admin rights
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

Only group admins or IDs in `ADMIN_IDS` can manage the roster. IDs in `SUPERADMIN_IDS` can also manage it.

## Superadmin: mirror every group message

For each numeric ID in `SUPERADMIN_IDS`, every received group message in `GROUP_ID` is copied to the superadmin in private.  
A header names the original author: readable name / `@username` + numeric Telegram `id`.  
Text, voice, media, files, forwarded messages, commands, replies, and ordinary chatter are mirrored when Telegram permits copying; service messages may not be copyable.  
Superadmins receive **group messages**, not private messages. Source contents are not written to bot persistence or logs.

If `copyMessage` fails, the bot tries `forwardMessage`; if both fail, it logs only a sanitized error type. Failed mirroring does not block normal question/answer routing.  
Superadmins also have admin rights for `/add_questioner`, `/remove_questioner`, `/list_questioners`.

## Answer routing

A group member's answer must be a `reply` in the group to a message sent by the bot. The bot maps `group_message_id -> asker_id`, then delivers the answer to the questioner privately. Anyone in the group can answer a bot question. `SPECIALIST_ID` is not required.

Text answers are checked for spelling and punctuation before delivery. The default corrector uses LanguageTool (`https://api.languagetool.org/v2/check`, `ru-RU`); `LANGUAGE_TOOL_URL` can point to a self-hosted LanguageTool server. If the service is unavailable, the original text is sent. Corrections are applied right-to-left using the first suggested replacement. Non-text answers are not spellchecked.

Answers can be text, voice messages, documents, photos, videos, audio, or forwarded files. Ordinary group communication and group participants' replies to each other are not forwarded to questioners; only replies to the bot's specific question messages are routed. Questioners can reply to a private answer with a clarification; it is forwarded to the group as a reply to the original answer.

## Free no-credit-card deployment: Uppcoder Spark

Free **Uppcoder Spark** is a permanently free tier: no expiry, no card, persistent database/disk, nightly backups, always-on hosting, encrypted disks, HTTPS address. It fits this bot's minimal persistent `questioners.json`.

1. Register / sign up: `https://portal.uppcoder.com/`.
2. Confirm email.
3. **Billing → Available Plans → Spark → Start free**.
4. Create a **Blank** Python app / stack.
5. Deploy this repository: on the app card press **Connect** under repository, paste `https://github.com/meridian71/anonimus-bot`, pick branch `main`, add a GitHub token if the repository is private. **Pull** fetches new commits later.
6. The repository contains `app.py` and `startup-app.sh`; either start command works (`python app.py` or `python -m anonimus_bot`). The health server listens on `PORT`, default `8000`.
7. Set secrets:
   ```text
   BOT_TOKEN=...
   GROUP_ID=...
   QUESTIONERS_FILE=data/questioners.json
   QUESTIONER_IDS=
   ADMIN_IDS=
   SUPERADMIN_IDS=
   LANGUAGE_TOOL_URL=https://api.languagetool.org/v2/check
   ```
8. Add the bot to the Telegram group as admin. Manage questioners from group with `/add_questioner`, `/remove_questioner`, `/list_questioners`.

Official no-credit-card checklist: `https://portal.uppcoder.com/guides/free-app-hosting-no-credit-card`.

## Render Free deploy (one click)

`render.yaml` describes a free Render Web Service. Sign in to Render with GitHub and open:

```text
https://render.com/deploy?repo=https://github.com/meridian71/anonimus-bot
```

Apply the blueprint, then fill the secret env vars when prompted: `BOT_TOKEN`, `GROUP_ID`, `SUPERADMIN_IDS`, `ADMIN_IDS`, `QUESTIONER_IDS`.

## Render Free keep-alive (sleep prevention, not persistence)

This repository includes `.github/workflows/keep-alive.yml`, adapted from the reference GitHub Actions scheduler:

- scheduled ping every **10 minutes**;
- `workflow_dispatch`;
- `GET /health`;
- `RENDER_URL` repository variable pointing to the Render service root;
- no secrets are printed.

The bot exposes `GET /health` on `PORT` (or `10000`). On Render Free:

1. Create a **Web Service** with plan **Free**.
2. Build: `pip install -r requirements.txt`.
3. Start: `python -m anonimus_bot`.
4. Set `RENDER_URL=https://<app>.onrender.com` as a GitHub Actions repository **variable**, not in Git.
5. Keep the workflow on the repository default branch.
6. Set bot env vars in Render, including `BOT_TOKEN`, `GROUP_ID`, `QUESTIONERS_FILE`, etc.

Render Free spins down after 15 idle minutes. Pings can reduce/avoid idle sleep while scheduled pings run. They do **not** prevent redeploys/random restarts, make the filesystem persistent, recover lost in-memory routing, or guarantee scheduling precision. `QUESTIONERS_FILE` on Render Free can lose added/removed questioners whenever local files are lost. Use paid persistent disk or external minimal numeric-ID storage for reliability. Free instance hours, monthly limits, and scheduled-workflow limits still apply.

## Tests

```bash
python -m unittest discover -s tests
```
