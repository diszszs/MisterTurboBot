"""Interactive bot: answers commands in Telegram. Runs until you press Ctrl+C."""

import logging
import time

from bot.config import load_config
from bot.expenses import add_expense, format_summary, init_db, monthly_summary, parse_expense
from bot.telegram import TelegramClient
from bot.weather import get_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
# Hide request URLs from logs: they contain the bot token.
logging.getLogger("urllib3").setLevel(logging.WARNING)
log = logging.getLogger("bot")

HELP = (
    "สวัสดีครับ 👋 ผมคือ MisterTurboBot ผู้ช่วยส่วนตัวของคุณ\n\n"
    "คำสั่งที่ใช้ได้:\n"
    "/weather – ดูสภาพอากาศและค่าฝุ่นตอนนี้\n"
    "/expense <เงิน> <รายละเอียด> – บันทึกรายจ่าย (เช่น /expense 120 ข้าวมันไก่)\n"
    "/summary – สรุปรายจ่ายเดือนนี้\n"
    "/help – ดูคำสั่งทั้งหมด"
)

EXPENSE_USAGE = "วิธีใช้: /expense <จำนวนเงิน> <รายละเอียด>\nเช่น: /expense 120 ข้าวมันไก่"


def handle(cfg, tg: TelegramClient, message: dict) -> None:
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    command = text.split()[0].split("@")[0] if text else ""  # "/weather@MyBot 1" -> "/weather"
    log.info("Received %r from chat %s", command, chat_id)

    if command == "/start":
        tg.send_message(chat_id, f"{HELP}\n\n🆔 Chat ID ของคุณคือ: {chat_id}\n(นำไปใส่ใน TELEGRAM_CHAT_ID ในไฟล์ .env)")
        return

    # Once TELEGRAM_CHAT_ID is set, the bot only serves you.
    if cfg.chat_id and str(chat_id) != str(cfg.chat_id):
        log.info("Ignored message from unknown chat %s", chat_id)
        return

    if command in ("/weather", "/อากาศ"):
        try:
            tg.send_message(chat_id, get_report(cfg.city, cfg.lat, cfg.lon))
        except Exception:
            log.exception("Weather fetch failed")
            tg.send_message(chat_id, "😢 ดึงข้อมูลสภาพอากาศไม่สำเร็จ ลองใหม่อีกครั้งนะครับ")
    elif command in ("/expense", "/จ่าย"):
        parsed = parse_expense(text)
        if not parsed:
            tg.send_message(chat_id, EXPENSE_USAGE)
            return
        amount, note = parsed
        try:
            add_expense(chat_id, amount, note)
            tg.send_message(chat_id, f"✅ บันทึกแล้ว: {amount:,.2f} บาท – {note}")
        except Exception:
            log.exception("add_expense failed")
            tg.send_message(chat_id, "😢 บันทึกรายจ่ายไม่สำเร็จ (ฐานข้อมูลมีปัญหา)")
    elif command in ("/summary", "/สรุป"):
        try:
            month, total, count, rows = monthly_summary(chat_id)
            tg.send_message(chat_id, format_summary(month, total, count, rows))
        except Exception:
            log.exception("summary failed")
            tg.send_message(chat_id, "😢 ดึงสรุปรายจ่ายไม่สำเร็จ (ฐานข้อมูลมีปัญหา)")
    else:
        tg.send_message(chat_id, HELP)


def main() -> None:
    cfg = load_config()
    tg = TelegramClient(cfg.token)
    try:
        init_db()
        log.info("Database ready.")
    except Exception:
        log.exception("Database init failed – expense features may not work")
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
