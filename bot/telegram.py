"""Minimal Telegram Bot API client using plain HTTP (https://core.telegram.org/bots/api)."""

import time

import requests


class TelegramClient:
    def __init__(self, token: str, max_retries: int = 3):
        self.base = f"https://api.telegram.org/bot{token}"
        self.max_retries = max_retries

    def _call(self, method: str, params: dict, http_timeout: int = 15):
        for attempt in range(self.max_retries):
            try:
                resp = requests.post(f"{self.base}/{method}", json=params, timeout=http_timeout)
                data = resp.json()
                if not data.get("ok"):
                    # Logical error (e.g. bad token/chat) – retrying won't help.
                    # Never include the URL in errors: it contains the token.
                    raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
                return data["result"]
            except requests.exceptions.RequestException:
                # Transient network error (SSL hiccup, timeout, DNS…): wait and retry.
                time.sleep(1 + attempt)
        # Give up after retries. Raise a clean message WITHOUT chaining `last_err`,
        # because its text embeds the request URL (and therefore the token).
        raise RuntimeError(f"Telegram {method} failed after {self.max_retries} network retries") from None

    def send_message(self, chat_id: int | str, text: str, parse_mode: str | None = None) -> dict:
        params = {"chat_id": chat_id, "text": text}
        if parse_mode:
            params["parse_mode"] = parse_mode  # เช่น "HTML" เพื่อใช้ <pre> ให้เป็น monospace
        return self._call("sendMessage", params)

    def get_updates(self, offset: int | None = None, wait: int = 30) -> list[dict]:
        """Long polling: Telegram holds the request up to `wait` seconds until a message arrives."""
        params = {"timeout": wait, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        return self._call("getUpdates", params, http_timeout=wait + 10)
