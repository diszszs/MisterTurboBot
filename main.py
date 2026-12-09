"""Interactive bot: answers commands in Telegram. Runs until you press Ctrl+C."""

import html
import logging
import time
from datetime import datetime

from bot.config import load_config
from bot.expenses import (
    add_expense,
    delete_expense,
    delete_last_expense,
    format_list,
    format_summary,
    init_db,
    list_expenses,
    monthly_summary,
    parse_expense,
    parse_id,
)
from bot.reminders import (
    TZ,
    add_reminder,
    delete_reminder,
    format_calendar,
    format_reminder_list,
    list_reminders,
    month_reminders,
    parse_remind,
    thai_time,
)
from bot.reminders import init_db as init_reminders_db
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
    "/list – ดูรายจ่ายล่าสุดเดือนนี้ (พร้อม id)\n"
    "/delete <id> – ลบรายการที่พิมพ์ผิด\n"
    "/undo – ลบรายการล่าสุด (เผื่อเพิ่งพิมพ์ผิด)\n"
    "/summary – สรุปรายจ่ายเดือนนี้\n"
    "\n"
    "/remind <เวลา> <ข้อความ> – ตั้งเตือน (เช่น /remind 14:30 กินยา หรือ /remind 10/12 09:00 ประชุม)\n"
    "/reminds – ดูรายการเตือนที่รออยู่\n"
    "/calendar – ดูปฏิทินเดือนนี้พร้อมวันที่มีนัด\n"
    "/delremind <id> – ลบรายการเตือน\n"
    "\n"
    "/help – ดูคำสั่งทั้งหมด"
)

EXPENSE_USAGE = "วิธีใช้: /expense <จำนวนเงิน> <รายละเอียด>\nเช่น: /expense 120 ข้าวมันไก่"
REMIND_USAGE = (
    "วิธีใช้: /remind <เวลา> <ข้อความ>\n"
    "เช่น:\n"
    "/remind 14:30 กินยา  (วันนี้ 14:30)\n"
    "/remind 10/12 09:00 ประชุม  (วันที่ 10/12 เวลา 09:00)"
)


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

    # แต่ละ handler คำนวณข้อความตอบ (reply) ก่อน แล้วค่อยส่งทีเดียวตอนท้าย
    # การ try/except จะครอบเฉพาะงาน DB/เน็ตของคำสั่งนั้น ไม่ครอบการส่งข้อความ
    # เพื่อไม่ให้ "ส่งข้อความพลาด" ถูกเข้าใจผิดว่าเป็น "DB มีปัญหา"
    if command in ("/weather", "/อากาศ"):
        try:
            reply = get_report(cfg.city, cfg.lat, cfg.lon)
        except Exception:
            log.exception("Weather fetch failed")
            reply = "😢 ดึงข้อมูลสภาพอากาศไม่สำเร็จ ลองใหม่อีกครั้งนะครับ"
        tg.send_message(chat_id, reply)
    elif command in ("/expense", "/จ่าย"):
        parsed = parse_expense(text)
        if not parsed:
            tg.send_message(chat_id, EXPENSE_USAGE)
            return
        amount, note = parsed
        try:
            add_expense(chat_id, amount, note)
            reply = f"✅ บันทึกแล้ว: {amount:,.2f} บาท – {note}"
        except Exception:
            log.exception("add_expense failed")
            reply = "😢 บันทึกรายจ่ายไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/list", "/รายการ"):
        try:
            reply = format_list(list_expenses(chat_id))
        except Exception:
            log.exception("list_expenses failed")
            reply = "😢 ดึงรายการไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/delete", "/ลบ"):
        expense_id = parse_id(text)
        if expense_id is None:
            tg.send_message(chat_id, "วิธีใช้: /delete <id>\nดู id ได้จาก /list")
            return
        try:
            deleted = delete_expense(chat_id, expense_id)
            reply = f"🗑️ ลบรายการ #{expense_id} แล้วครับ" if deleted else f"ไม่พบรายการ #{expense_id} (ดู id จาก /list)"
        except Exception:
            log.exception("delete_expense failed")
            reply = "😢 ลบไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/undo", "/แก้"):
        try:
            row = delete_last_expense(chat_id)
            if row:
                amount, note = row
                reply = f"↩️ ลบรายการล่าสุดแล้ว: {amount:,.2f} บาท – {note}\nพิมพ์ใหม่ได้เลยครับ"
            else:
                reply = "ยังไม่มีรายการให้ลบครับ"
        except Exception:
            log.exception("delete_last_expense failed")
            reply = "😢 ลบไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/summary", "/สรุป"):
        try:
            month, total, count, rows = monthly_summary(chat_id)
            reply = format_summary(month, total, count, rows)
        except Exception:
            log.exception("summary failed")
            reply = "😢 ดึงสรุปรายจ่ายไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/remind", "/เตือน"):
        parsed = parse_remind(text)
        if not parsed:
            tg.send_message(chat_id, REMIND_USAGE)
            return
        remind_at, message = parsed
        try:
            add_reminder(chat_id, remind_at, message)
            reply = f"⏰ ตั้งเตือนแล้ว: {thai_time(remind_at)} – {message}"
        except Exception:
            log.exception("add_reminder failed")
            reply = "😢 ตั้งเตือนไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/reminds", "/เตือนทั้งหมด"):
        try:
            reply = format_reminder_list(list_reminders(chat_id))
        except Exception:
            log.exception("list_reminders failed")
            reply = "😢 ดึงรายการเตือนไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    elif command in ("/calendar", "/ปฏิทิน"):
        now = datetime.now(TZ)
        try:
            cal_text = format_calendar(now.year, now.month, month_reminders(chat_id, now.year, now.month))
            # ส่งใน <pre> + parse_mode HTML เพื่อให้ตัวเลขเรียงตรงเป็น monospace
            tg.send_message(chat_id, f"<pre>{html.escape(cal_text)}</pre>", parse_mode="HTML")
        except Exception:
            log.exception("calendar failed")
            tg.send_message(chat_id, "😢 ดึงปฏิทินไม่สำเร็จ (ฐานข้อมูลมีปัญหา)")
    elif command in ("/delremind", "/ลบเตือน"):
        reminder_id = parse_id(text)
        if reminder_id is None:
            tg.send_message(chat_id, "วิธีใช้: /delremind <id>\nดู id ได้จาก /reminds")
            return
        try:
            if delete_reminder(chat_id, reminder_id):
                reply = f"🗑️ ลบรายการเตือน #{reminder_id} แล้วครับ"
            else:
                reply = f"ไม่พบรายการเตือน #{reminder_id} (ดู id จาก /reminds)"
        except Exception:
            log.exception("delete_reminder failed")
            reply = "😢 ลบไม่สำเร็จ (ฐานข้อมูลมีปัญหา)"
        tg.send_message(chat_id, reply)
    else:
        tg.send_message(chat_id, HELP)


def main() -> None:
    cfg = load_config()
    tg = TelegramClient(cfg.token)
    try:
        init_db()
        init_reminders_db()
        log.info("Database ready.")
    except Exception:
        log.exception("Database init failed – expense/reminder features may not work")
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
