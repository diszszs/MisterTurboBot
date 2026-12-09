"""One-shot: ส่งการเตือนที่ถึงเวลาแล้ว แล้วจบ (ใช้กับ GitHub Actions cron)."""

from bot.config import load_config
from bot.reminders import due_reminders, mark_sent
from bot.telegram import TelegramClient


def main() -> None:
    cfg = load_config()
    tg = TelegramClient(cfg.token)
    due = due_reminders()
    for reminder_id, chat_id, message in due:
        tg.send_message(chat_id, f"⏰ เตือน: {message}")
        mark_sent(reminder_id)
    print(f"ส่งการเตือน {len(due)} รายการ ✅")


if __name__ == "__main__":
    main()
