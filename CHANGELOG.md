# Changelog

All notable changes to the Telegram anonymous Q&A bot project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Initial task requirements for an anonymous Telegram bot:
  - Two questioners who do not know each other and must not.
  - Group containing the user, the specialist, and the director.
  - Questioners send questions via the bot; the bot forwards them to the group.
  - The specialist replies; the bot forwards the reply to the corresponding questioner.
  - The user provides Telegram IDs of the questioners and the group ID.
- Deepened prompt and expert review phase:
  - What a leading specialist would do beyond the initial request.
  - Most original source materials used instead of prepared information.
  - Concrete methods and tools.
  - Independent proofs of correctness.
  - Rewritten prompt and its execution.
- Anonymous bot solution design:
  - Bot saves the question.
  - Bot forwards the question to the group.
  - Specialist replies via reply.
  - Bot forwards the answer to the questioner.

### Changed

- Clarified final anonymity model:
  - Anonymity applies only between questioners.
  - Questioners must not see each other.
  - Questioners can be added or removed.

### Fixed

- None.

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
