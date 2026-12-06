"""Thin async wrapper around Telegram Bot API."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx


class TelegramAPIError(RuntimeError):
    """Raised when Telegram API returns an error or transport fails."""


class TelegramAPI:
    def __init__(
        self,
        token: str,
        *,
        client: httpx.AsyncClient | None = None,
        max_retries: int = 3,
    ) -> None:
        self.api_url = f"https://api.telegram.org/bot{token}"
        self._client = client
        self._owns_client = client is None
        self.max_retries = max_retries

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(60.0))
        return self._client

    async def __aenter__(self) -> "TelegramAPI":
        _ = self.client
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def call(self, method: str, **params: Any) -> Any:
        """Call a Bot API method. Retry once on 429 with retry_after."""
        url = f"{self.api_url}/{method}"
        attempts = max(1, self.max_retries + 1)
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                response = await self.client.post(url, json=params)
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt + 1 >= attempts:
                    break
                await asyncio.sleep(min(1.0 * (attempt + 1), 5.0))
                continue

            if response.status_code == 429:
                retry_after = _retry_after(response)
                await asyncio.sleep(min(retry_after, 30.0))
                continue

            if response.status_code >= 400:
                raise TelegramAPIError(
                    f"Telegram API {method} HTTP {response.status_code}: {response.text[:500]}"
                )

            try:
                data = response.json()
            except ValueError as exc:
                raise TelegramAPIError(f"Telegram API {method} returned non-JSON response") from exc

            if not isinstance(data, dict) or not data.get("ok"):
                description = data.get("description") if isinstance(data, dict) else None
                raise TelegramAPIError(f"Telegram API {method} failed: {description or data}")

            return data.get("result")

        raise TelegramAPIError(f"Telegram API {method} transport failed: {last_error}")

    async def get_me(self) -> dict[str, Any]:
        result = await self.call("getMe")
        if not isinstance(result, dict):
            raise TelegramAPIError("getMe returned unexpected payload")
        return result

    async def set_my_name(self, name: str, language_code: str | None = None) -> bool:
        params: dict[str, Any] = {"name": name}
        if language_code is not None:
            params["language_code"] = language_code
        return bool(await self.call("setMyName", **params))

    async def send_message(self, chat_id: int | str, text: str, **kwargs: Any) -> dict[str, Any]:
        result = await self.call("sendMessage", chat_id=chat_id, text=text, **kwargs)
        if not isinstance(result, dict):
            raise TelegramAPIError("sendMessage returned unexpected payload")
        return result

    async def forward_message(
        self,
        *,
        chat_id: int | str,
        from_chat_id: int | str,
        message_id: int,
        **kwargs: Any,
    ) -> dict[str, Any]:
        result = await self.call(
            "forwardMessage",
            chat_id=chat_id,
            from_chat_id=from_chat_id,
            message_id=message_id,
            **kwargs,
        )
        if not isinstance(result, dict):
            raise TelegramAPIError("forwardMessage returned unexpected payload")
        return result

    async def copy_message(
        self,
        *,
        chat_id: int | str,
        from_chat_id: int | str,
        message_id: int,
        **kwargs: Any,
    ) -> dict[str, Any]:
        result = await self.call(
            "copyMessage",
            chat_id=chat_id,
            from_chat_id=from_chat_id,
            message_id=message_id,
            **kwargs,
        )
        if not isinstance(result, dict):
            raise TelegramAPIError("copyMessage returned unexpected payload")
        return result

    async def get_updates(
        self,
        *,
        offset: int | None = None,
        timeout: int = 30,
        allowed_updates: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"timeout": timeout}
        if offset is not None:
            params["offset"] = offset
        if allowed_updates is not None:
            params["allowed_updates"] = allowed_updates
        result = await self.call("getUpdates", **params)
        if not isinstance(result, list):
            raise TelegramAPIError("getUpdates returned unexpected payload")
        return result

    async def get_chat_administrators(self, chat_id: int | str) -> list[dict[str, Any]]:
        result = await self.call("getChatAdministrators", chat_id=chat_id)
        if not isinstance(result, list):
            raise TelegramAPIError("getChatAdministrators returned unexpected payload")
        return result


def _retry_after(response: httpx.Response) -> float:
    try:
        data = response.json()
        if isinstance(data, dict):
            params = data.get("parameters")
            if isinstance(params, dict):
                value = params.get("retry_after")
                if isinstance(value, (int, float)):
                    return max(0.0, float(value))
    except ValueError:
        pass
    return 1.0
