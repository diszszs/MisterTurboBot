"""Shared PostgreSQL connection helper (psycopg) used by expenses and reminders."""

import os
import time

import psycopg


def database_url() -> str:
    # ค่า default ตรงกับ local docker; จริง ๆ ใช้ Neon ผ่าน DATABASE_URL ใน .env
    return os.getenv("DATABASE_URL", "postgresql://turbo:turbo@db:5432/turbo")


def connect(retries: int = 10, delay: float = 2.0) -> psycopg.Connection:
    """เชื่อม DB แบบลองใหม่ได้ เผื่อ Neon เพิ่งตื่นจาก sleep หรือ container db ยังไม่พร้อม."""
    last_err = None
    for _ in range(retries):
        try:
            return psycopg.connect(database_url())
        except psycopg.OperationalError as e:
            last_err = e
            time.sleep(delay)
    raise last_err
