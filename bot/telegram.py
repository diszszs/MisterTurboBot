"""Minimal Telegram Bot API client using plain HTTP (https://core.telegram.org/bots/api)."""

import requests


class TelegramClient:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def _call(self, method: str, params: dict, http_timeout: int = 15):
        resp = requests.post(f"{self.base}/{method}", json=params, timeout=http_timeout)
        data = resp.json()
        if not data.get("ok"):
            # Never include the URL in errors: it contains the token.
            raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
        return data["result"]

    def send_message(self, chat_id: int | str, text: str) -> dict:
        return self._call("sendMessage", {"chat_id": chat_id, "text": text})

    def get_updates(self, offset: int | None = None, wait: int = 30) -> list[dict]:
        """Long polling: Telegram holds the request up to `wait` seconds until a message arrives."""
        params = {"timeout": wait, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        return self._call("getUpdates", params, http_timeout=wait + 10)
