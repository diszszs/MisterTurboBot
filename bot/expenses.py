"""บันทึกรายจ่ายลง PostgreSQL แล้วสรุปรายเดือน (ใช้ psycopg + SQL ตรง ๆ)."""

import os
import time
from decimal import Decimal, InvalidOperation

import psycopg

# เดือนภาษาไทยไว้โชว์ตอนสรุป
THAI_MONTHS = [
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
]


def _database_url() -> str:
    return os.getenv("DATABASE_URL", "postgresql://turbo:turbo@db:5432/turbo")


def _connect(retries: int = 10, delay: float = 2.0) -> psycopg.Connection:
    """เชื่อม DB แบบลองใหม่ได้ เผื่อ container db ยังสตาร์ทไม่เสร็จ."""
    last_err = None
    for _ in range(retries):
        try:
            return psycopg.connect(_database_url())
        except psycopg.OperationalError as e:  # db ยังไม่พร้อม
            last_err = e
            time.sleep(delay)
    raise last_err


def init_db() -> None:
    """สร้างตาราง expenses ถ้ายังไม่มี (เรียกตอนบอทเริ่มทำงาน)."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id         BIGSERIAL PRIMARY KEY,
                chat_id    BIGINT       NOT NULL,
                amount     NUMERIC(12, 2) NOT NULL,
                note       TEXT         NOT NULL,
                created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
            )
            """
        )
        conn.commit()


# ---------- ส่วนที่ทดสอบได้โดยไม่ต้องต่อ DB ----------

def parse_expense(text: str) -> tuple[Decimal, str] | None:
    """แปลง '/expense 120 ข้าวมันไก่' -> (Decimal('120'), 'ข้าวมันไก่').

    คืน None ถ้ารูปแบบไม่ถูก (ไม่มีจำนวนเงิน หรือจำนวนเงินไม่ใช่ตัวเลขบวก).
    """
    parts = text.split(maxsplit=2)  # ['/expense', '120', 'ข้าวมันไก่']
    if len(parts) < 2:
        return None
    try:
        amount = Decimal(parts[1].replace(",", ""))
    except InvalidOperation:
        return None
    if amount <= 0:
        return None
    note = parts[2].strip() if len(parts) >= 3 and parts[2].strip() else "ไม่ระบุ"
    return amount, note


def parse_id(text: str) -> int | None:
    """แปลง '/delete 5' -> 5. คืน None ถ้าไม่มีเลขหรือไม่ใช่จำนวนเต็ม."""
    parts = text.split()
    if len(parts) < 2:
        return None
    try:
        return int(parts[1])
    except ValueError:
        return None


def format_list(rows: list) -> str:
    """จัดข้อความรายการรายจ่าย (แต่ละแถว: id, amount, note, created_at)."""
    if not rows:
        return "📭 ยังไม่มีรายจ่ายในเดือนนี้ครับ"
    lines = ["📋 รายจ่ายล่าสุดเดือนนี้ (ลบด้วย /delete <id>):", ""]
    for expense_id, amount, note, created_at in rows:
        day = created_at.strftime("%d/%m")
        lines.append(f"#{expense_id} • {amount:,.2f} บาท – {note} ({day})")
    return "\n".join(lines)


def format_summary(month: int, total: Decimal, count: int, rows: list[tuple[str, Decimal]]) -> str:
    """จัดข้อความสรุปรายจ่ายของเดือน."""
    name = THAI_MONTHS[month - 1]
    if count == 0:
        return f"📒 ยังไม่มีรายจ่ายในเดือน{name}เลยครับ\nบันทึกด้วย: /expense 120 ข้าวมันไก่"
    lines = [
        f"📒 สรุปรายจ่ายเดือน{name}",
        f"💰 รวม {total:,.2f} บาท ({count} รายการ)",
        "",
        "รายการสูงสุด:",
    ]
    for note, subtotal in rows:
        lines.append(f"• {note} – {subtotal:,.2f} บาท")
    return "\n".join(lines)


# ---------- ส่วนที่ต่อ DB จริง ----------

def add_expense(chat_id: int | str, amount: Decimal, note: str) -> None:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO expenses (chat_id, amount, note) VALUES (%s, %s, %s)",
            (int(chat_id), amount, note),
        )
        conn.commit()


def list_expenses(chat_id: int | str, limit: int = 10) -> list:
    """คืนรายจ่ายล่าสุดของเดือนนี้ (id, amount, note, created_at) ใหม่สุดก่อน."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, amount, note, created_at
            FROM expenses
            WHERE chat_id = %s
              AND date_trunc('month', created_at) = date_trunc('month', now())
            ORDER BY id DESC
            LIMIT %s
            """,
            (int(chat_id), limit),
        )
        return cur.fetchall()


def delete_expense(chat_id: int | str, expense_id: int) -> int:
    """ลบรายการตาม id (เฉพาะของ chat_id นั้น). คืนจำนวนแถวที่ถูกลบ (0 = ไม่พบ)."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM expenses WHERE id = %s AND chat_id = %s",
            (expense_id, int(chat_id)),
        )
        conn.commit()
        return cur.rowcount


def delete_last_expense(chat_id: int | str) -> tuple[Decimal, str] | None:
    """ลบรายการล่าสุดของ chat_id. คืน (amount, note) ที่ลบ หรือ None ถ้าไม่มี."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM expenses
            WHERE id = (
                SELECT id FROM expenses WHERE chat_id = %s ORDER BY id DESC LIMIT 1
            )
            RETURNING amount, note
            """,
            (int(chat_id),),
        )
        row = cur.fetchone()
        conn.commit()
        return row


def monthly_summary(chat_id: int | str) -> tuple[int, Decimal, int, list[tuple[str, Decimal]]]:
    """คืน (เลขเดือน, ยอดรวม, จำนวนรายการ, 5 อันดับตามหมวดของเดือนปัจจุบัน)."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT COALESCE(SUM(amount), 0), COUNT(*), EXTRACT(MONTH FROM now())::int
            FROM expenses
            WHERE chat_id = %s
              AND date_trunc('month', created_at) = date_trunc('month', now())
            """,
            (int(chat_id),),
        )
        total, count, month = cur.fetchone()

        cur.execute(
            """
            SELECT note, SUM(amount) AS subtotal
            FROM expenses
            WHERE chat_id = %s
              AND date_trunc('month', created_at) = date_trunc('month', now())
            GROUP BY note
            ORDER BY subtotal DESC
            LIMIT 5
            """,
            (int(chat_id),),
        )
        rows = cur.fetchall()
    return month, total, count, rows
