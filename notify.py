"""One-shot: send today's report to TELEGRAM_CHAT_ID, then exit.

Used for scheduled runs (GitHub Actions, cron) so you don't need a laptop running all day.
"""

from bot.config import load_config
from bot.telegram import TelegramClient
from bot.weather import get_report


def main() -> None:
    cfg = load_config()
    if not cfg.chat_id:
        raise SystemExit("ไม่พบ TELEGRAM_CHAT_ID: รัน main.py แล้วพิมพ์ /start ในบอทเพื่อดู Chat ID")
    TelegramClient(cfg.token).send_message(cfg.chat_id, get_report(cfg.city, cfg.lat, cfg.lon))
    print("ส่งรายงานสภาพอากาศเรียบร้อย ✅")


if __name__ == "__main__":
    main()
