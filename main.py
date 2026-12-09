"""Interactive bot: answers commands in Telegram. Runs until you press Ctrl+C."""

import logging
import time

from bot.config import load_config
from bot.telegram import TelegramClient
from bot.weather import get_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
# Hide request URLs from logs: they contain the bot token.
logging.getLogger("urllib3").setLevel(logging.WARNING)
log = logging.getLogger("bot")

HELP = (
    "สวัสดีครับ 👋 ผมคือบอทแจ้งสภาพอากาศ\n\n"
    "คำสั่งที่ใช้ได้:\n"
    "/weather – ดูสภาพอากาศและค่าฝุ่นตอนนี้\n"
    "/help – ดูคำสั่งทั้งหมด"
)


def handle(cfg, tg: TelegramClient, message: dict) -> None:
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip().split("@")[0]  # "/weather@MyBot" -> "/weather"
    log.info("Received %r from chat %s", text, chat_id)

    if text == "/start":
        tg.send_message(chat_id, f"{HELP}\n\n🆔 Chat ID ของคุณคือ: {chat_id}\n(นำไปใส่ใน TELEGRAM_CHAT_ID ในไฟล์ .env)")
        return

    # Once TELEGRAM_CHAT_ID is set, the bot only serves you.
    if cfg.chat_id and str(chat_id) != str(cfg.chat_id):
        log.info("Ignored message from unknown chat %s", chat_id)
        return

    if text in ("/weather", "/อากาศ"):
        try:
            tg.send_message(chat_id, get_report(cfg.city, cfg.lat, cfg.lon))
        except Exception:
            log.exception("Weather fetch failed")
            tg.send_message(chat_id, "😢 ดึงข้อมูลสภาพอากาศไม่สำเร็จ ลองใหม่อีกครั้งนะครับ")
    else:
        tg.send_message(chat_id, HELP)


def main() -> None:
    cfg = load_config()
    tg = TelegramClient(cfg.token)
    offset = None
    log.info("Bot started. Press Ctrl+C to stop.")
    while True:
        try:
            for update in tg.get_updates(offset):
                offset = update["update_id"] + 1
                if "message" in update:
                    handle(cfg, tg, update["message"])
        except KeyboardInterrupt:
            log.info("Bot stopped.")
            break
        except Exception as e:
            log.error("Polling error: %s – retrying in 5s", e)
            time.sleep(5)


if __name__ == "__main__":
    main()
