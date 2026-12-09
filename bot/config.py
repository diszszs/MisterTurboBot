"""Read settings from environment variables (or a local .env file)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class Config:
    token: str
    chat_id: str | None
    city: str
    lat: float
    lon: float
    database_url: str


def load_config() -> Config:
    load_dotenv()  # does nothing if there is no .env file (e.g. in Docker / GitHub Actions)
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("ไม่พบ TELEGRAM_BOT_TOKEN: คัดลอก .env.example เป็น .env แล้วใส่ token ของบอท")
    return Config(
        token=token,
        chat_id=os.getenv("TELEGRAM_CHAT_ID") or None,
        city=os.getenv("CITY_NAME", "ภูเก็ต"),
        lat=float(os.getenv("LAT", "7.8804")),
        lon=float(os.getenv("LON", "98.3923")),
        # ค่า default นี้ตรงกับ service "db" ใน docker-compose
        database_url=os.getenv("DATABASE_URL", "postgresql://turbo:turbo@db:5432/turbo"),
    )
