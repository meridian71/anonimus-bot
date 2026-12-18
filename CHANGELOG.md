# Changelog

All notable changes to the Telegram anonymous Q&A bot project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `render.yaml` Render Free blueprint (web service, `/health`, secret env placeholders).
- **Superadmin** support:
  - `SUPERADMIN_IDS` numeric comma-separated Telegram IDs.
  - Every received message in `GROUP_ID` is mirrored to each superadmin in private.
  - Author header includes readable name / `@username` + numeric Telegram `id`.
  - Text, voice, media, files, forwarded messages, commands, replies, and ordinary chatter are copied when Telegram permits; service messages may not be copyable.
  - `copyMessage`, fallback `forwardMessage`; failures are sanitized and do not block normal routing.
  - Superadmins receive group messages, not private messages; no extra content persistence/logging.
  - Superadmins have admin rights for `/add_questioner`, `/remove_questioner`, `/list_questioners`.
- Admin/superadmin UX:
  - `/start` greeting in private chat.
  - Admin commands work in private chat (not only in group): `/add_questioner`, `/remove_questioner`, `/list_questioners`.
  - Admin/superadmin get reply-keyboard buttons for commands; questioners/others do not.
  - Unknown private users are ignored (only admins/superadmins/questioners can use the bot).
- Runtime/deploy:
  - `.env` auto-loaded via `python-dotenv` (env vars still take priority).
  - `app.py` and `startup-app.sh` for Uppcoder/host startup.
  - Health server default port `8000` (`PORT` env supported).
  - `httpx`/`httpcore` logs set to WARNING to avoid leaking bot token in request URLs.
  - Uppcoder deploy/restart can be driven via portal API token (`/api/stack_manager/*`, `/api/provisioning/.../source` pull).
- Render Free keep-alive support:
  - Minimal `GET /health` HTTP server on `PORT` / `10000`.
  - `.github/workflows/keep-alive.yml` scheduled ping every 10 minutes.
  - `RENDER_URL` repository variable support.
  - Keep-alive prevents idle sleep where pings run, but not ephemeral disk loss, random restarts, or scheduling guarantees.
- Initial task requirements for an anonymous Telegram bot:
  - Two questioners who do not know each other and must not.
  - Group containing the user, the specialist, and the director.
  - Questioners send questions via the bot; the bot forwards them to the group.
  - The specialist replies; the bot forwards the reply to the corresponding questioner.
  - The user provides Telegram IDs of the questioners and the group ID.
- Allowed questioner content types:
  - Text questions.
  - Voice messages.
  - Media.
  - Files / documents.
  - Forwarded messages.
  - Questioner clarifications on a received answer are forwarded to the group as replies to the original answer.
- Group behavior:
  - Group participants can communicate with each other.
  - Anyone in the group can answer a bot question.
  - Ordinary group chatter is not forwarded to questioners.
  - Only replies to a bot's specific question message are routed to the questioner.
  - `SPECIALIST_ID` is not required.
- Answer behavior:
  - Answers can be text, voice messages, media, files, or forwarded content.
  - Text answers are checked for spelling and punctuation before delivery.
  - `LANGUAGE_TOOL_URL` can point to a self-hosted LanguageTool server.
  - Answer recipients receive answers in private from the bot.
  - Bot display name is set to `Fin`.
  - Questioners can reply to a received answer; clarification is forwarded to the group as a reply to the original answer.
- Data minimization:
  - Persistent roster contains Telegram user IDs only.
  - In-flight mapping contains message IDs + asker ID only.
  - Question and answer contents are not written to bot logs or persistent bot storage.
  - Bot token remains in environment/secrets, not repository.
- Anonymity model:
  - Questioners must not see each other.
  - All group members see the author of the question.
  - Questioners can be added or removed.
- Deepened prompt and expert review phase:
  - What a leading specialist would do beyond the initial request.
  - Most original source materials used instead of prepared information.
  - Concrete methods and tools.
  - Independent proofs of correctness.
  - Rewritten prompt and its execution.
- Anonymous bot solution design:
  - Bot saves only minimal in-flight routing IDs.
  - Bot does not persist question/answer contents in its own storage.
  - Bot forwards the question to the group.
  - Specialist replies via reply.
  - Bot forwards the answer to the questioner.
- Deployment guidance:
  - Recommended free no-credit-card always-on secure deployment: Uppcoder Spark + persistent encrypted disk + secrets + private app + minimal `QUESTIONERS_FILE`.
  - Dynamic questioner add/remove remains available from Telegram for group admins.
  - Persistent server data is minimized to numeric Telegram IDs; `BOT_TOKEN` stays in environment/secrets.
  - Optional self-hosted LanguageTool can keep spelling/punctuation correction inside your infrastructure.

### Changed

- Clarified final anonymity model:
  - Anonymity applies only between questioners.
  - Questioners must not see each other.
  - Questioners can be added or removed.
- Replaced Oracle Cloud recommendation with **Uppcoder Spark** because Oracle registration requires credit card; Uppcoder Spark free tier has no card, no expiry, persistent database/disk, and always-on hosting.

### Fixed

- `keep-alive.yml` no longer fails when `RENDER_URL` is not configured (skips cleanly); the bot is deployed on Uppcoder, so Render keep-alive is optional.

## [0.1.0] - 2026-12-06

### Added

- Initial changelog for the project.

### Changed

- Finalized requirements:
  - All group members see the author of the question.
  - No anonymity in the group.
  - Specialist sees the author.
  - Specialist replies to a specific question via reply.
  - Answer is sent to the questioner.

- Finalized implementation constraints:
  - Whitelist / add-remove questioners.
  - Error handling, content types, limits.

### Fixed

- None.
