"""ตั้งเตือนเรื่องที่ต้องทำ เก็บลง PostgreSQL แล้วให้ cron ยิงเตือนเมื่อถึงเวลา."""

import calendar as _calendar
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bot.db import connect as _connect

TZ = ZoneInfo("Asia/Bangkok")

THAI_MONTHS = [
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
]

_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")   # HH:MM 00:00–23:59
_DATE_RE = re.compile(r"^(\d{1,2})/(\d{1,2})$")           # DD/MM


def init_db() -> None:
    """สร้างตาราง reminders ถ้ายังไม่มี."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id         BIGSERIAL PRIMARY KEY,
                chat_id    BIGINT       NOT NULL,
                remind_at  TIMESTAMPTZ  NOT NULL,
                message    TEXT         NOT NULL,
                sent       BOOLEAN      NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
            )
            """
        )
        conn.commit()


# ---------- ส่วนที่ทดสอบได้โดยไม่ต้องต่อ DB ----------

def parse_remind(text: str, now: datetime | None = None) -> tuple[datetime, str] | None:
    """แปลงคำสั่งเป็น (เวลาเตือนแบบ tz-aware, ข้อความ).

    รองรับ 2 แบบ (เวลาไทย):
      /remind 14:30 กินยา          -> วันนี้ 14:30 (ถ้าเลยแล้วเลื่อนเป็นพรุ่งนี้)
      /remind 10/12 09:00 ประชุม   -> วันที่ 10/12 เวลา 09:00 (ถ้าเลยแล้วปีถัดไป)
    คืน None ถ้ารูปแบบไม่ถูกหรือไม่มีข้อความ.
    """
    now = now or datetime.now(TZ)
    parts = text.split(maxsplit=1)
    if len(parts) < 2:
        return None
    tokens = parts[1].split()

    # แบบมีวันที่: DD/MM HH:MM <ข้อความ>
    if len(tokens) >= 3 and _DATE_RE.match(tokens[0]) and _TIME_RE.match(tokens[1]):
        day, month = (int(x) for x in tokens[0].split("/"))
        hour, minute = (int(x) for x in tokens[1].split(":"))
        message = " ".join(tokens[2:]).strip()
        if not message:
            return None
        try:
            remind_at = datetime(now.year, month, day, hour, minute, tzinfo=TZ)
        except ValueError:
            return None
        if remind_at < now:
            remind_at = remind_at.replace(year=now.year + 1)
        return remind_at, message

    # แบบเวลาอย่างเดียว: HH:MM <ข้อความ>
    if len(tokens) >= 2 and _TIME_RE.match(tokens[0]):
        hour, minute = (int(x) for x in tokens[0].split(":"))
        message = " ".join(tokens[1:]).strip()
        if not message:
            return None
        remind_at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if remind_at <= now:
            remind_at += timedelta(days=1)
        return remind_at, message

    return None


def thai_time(dt: datetime) -> str:
    """แปลงเวลา tz-aware เป็นข้อความเวลาไทย 'dd/mm HH:MM'."""
    return dt.astimezone(TZ).strftime("%d/%m %H:%M")


def format_calendar(year: int, month: int, reminders: list) -> str:
    """วาดปฏิทินเดือนนั้นเป็นข้อความ (ไว้ส่งใน <pre> ให้เป็น monospace).

    reminders: list ของ (remind_at tz-aware, message). วันที่มีนัดจะมี '*' กำกับ.
    (เลขวันเป็น ASCII จึงเรียงตรงคอลัมน์ ส่วนหัวใช้ Su–Sa ให้ชิดกับเลข)
    """
    appt_days = {
        r.astimezone(TZ).day
        for r, _ in reminders
        if r.astimezone(TZ).year == year and r.astimezone(TZ).month == month
    }

    lines = [f"📅 {THAI_MONTHS[month - 1]} {year}", "", "Su Mo Tu We Th Fr Sa"]
    for week in _calendar.Calendar(firstweekday=6).monthdayscalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append("   ")
            else:
                cells.append(f"{day:2d}" + ("*" if day in appt_days else " "))
        lines.append("".join(cells).rstrip())

    lines += ["", "* = มีนัด", "🔖 นัดเดือนนี้:"]
    month_appts = [
        (r.astimezone(TZ), msg)
        for r, msg in reminders
        if r.astimezone(TZ).year == year and r.astimezone(TZ).month == month
    ]
    if not month_appts:
        lines.append("(ไม่มีนัดเดือนนี้)")
    else:
        for local, msg in sorted(month_appts):
            lines.append(f"{local.day:2d}/{local.month:02d} {local.strftime('%H:%M')}  {msg}")
    return "\n".join(lines)


def format_reminder_list(rows: list) -> str:
    """จัดข้อความรายการเตือน (แต่ละแถว: id, remind_at, message)."""
    if not rows:
        return "📭 ไม่มีรายการเตือนที่รออยู่ครับ"
    lines = ["⏰ รายการเตือนที่รออยู่ (ลบด้วย /delremind <id>):", ""]
    for reminder_id, remind_at, message in rows:
        lines.append(f"#{reminder_id} • {thai_time(remind_at)} – {message}")
    return "\n".join(lines)


# ---------- ส่วนที่ต่อ DB จริง ----------

def add_reminder(chat_id: int | str, remind_at: datetime, message: str) -> None:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO reminders (chat_id, remind_at, message) VALUES (%s, %s, %s)",
            (int(chat_id), remind_at, message),
        )
        conn.commit()


def list_reminders(chat_id: int | str, limit: int = 20) -> list:
    """รายการเตือนที่ยังไม่ถูกส่ง เรียงตามเวลาที่จะเตือน."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, remind_at, message
            FROM reminders
            WHERE chat_id = %s AND sent = FALSE
            ORDER BY remind_at
            LIMIT %s
            """,
            (int(chat_id), limit),
        )
        return cur.fetchall()


def month_reminders(chat_id: int | str, year: int, month: int) -> list:
    """นัดที่ยังรออยู่ (ยังไม่ถูกส่ง) ของเดือนนั้นตามเวลาไทย — ใช้วาดปฏิทิน.

    กรอง sent = FALSE เพื่อให้ตรงกับ /reminds (พอเตือนถูกส่งแล้วก็หายจากปฏิทินด้วย).
    """
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT remind_at, message
            FROM reminders
            WHERE chat_id = %s
              AND sent = FALSE
              AND EXTRACT(YEAR  FROM remind_at AT TIME ZONE 'Asia/Bangkok') = %s
              AND EXTRACT(MONTH FROM remind_at AT TIME ZONE 'Asia/Bangkok') = %s
            ORDER BY remind_at
            """,
            (int(chat_id), year, month),
        )
        return cur.fetchall()


def delete_reminder(chat_id: int | str, reminder_id: int) -> int:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM reminders WHERE id = %s AND chat_id = %s",
            (reminder_id, int(chat_id)),
        )
        conn.commit()
        return cur.rowcount


def due_reminders() -> list:
    """รายการเตือนของทุกคนที่ถึงเวลาแล้วและยังไม่ถูกส่ง (ใช้โดย cron)."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, chat_id, message
            FROM reminders
            WHERE sent = FALSE AND remind_at <= now()
            ORDER BY remind_at
            """
        )
        return cur.fetchall()


def mark_sent(reminder_id: int) -> None:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("UPDATE reminders SET sent = TRUE WHERE id = %s", (reminder_id,))
        conn.commit()
