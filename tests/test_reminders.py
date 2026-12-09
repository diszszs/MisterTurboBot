from datetime import datetime
from zoneinfo import ZoneInfo

from bot.reminders import TZ, format_calendar, format_reminder_list, parse_remind, thai_time

NOW = datetime(2026, 12, 9, 10, 0, tzinfo=TZ)  # 9 ธ.ค. 2026 เวลา 10:00 ไทย


def test_parse_time_only_today():
    remind_at, msg = parse_remind("/remind 14:30 กินยา", now=NOW)
    assert msg == "กินยา"
    assert (remind_at.month, remind_at.day, remind_at.hour, remind_at.minute) == (12, 9, 14, 30)


def test_parse_time_only_rolls_to_tomorrow_when_past():
    # 08:00 ผ่านไปแล้ว (ตอนนี้ 10:00) -> ต้องเป็นพรุ่งนี้
    remind_at, _ = parse_remind("/remind 08:00 วิ่ง", now=NOW)
    assert remind_at.day == 10


def test_parse_with_date():
    remind_at, msg = parse_remind("/remind 25/12 09:00 คริสต์มาส", now=NOW)
    assert msg == "คริสต์มาส"
    assert (remind_at.month, remind_at.day, remind_at.hour) == (12, 25, 9)


def test_parse_past_date_rolls_to_next_year():
    remind_at, _ = parse_remind("/remind 01/01 09:00 ปีใหม่", now=NOW)
    assert remind_at.year == 2027


def test_parse_rejects_bad_time():
    assert parse_remind("/remind 25:00 x", now=NOW) is None
    assert parse_remind("/remind abc x", now=NOW) is None


def test_parse_rejects_missing_message():
    assert parse_remind("/remind 14:30", now=NOW) is None
    assert parse_remind("/remind", now=NOW) is None


def test_thai_time_converts_timezone():
    utc = datetime(2026, 12, 9, 7, 30, tzinfo=ZoneInfo("UTC"))  # = 14:30 ไทย
    assert thai_time(utc) == "09/12 14:30"


def test_format_reminder_list_empty():
    assert "ไม่มีรายการเตือน" in format_reminder_list([])


def test_format_reminder_list_with_rows():
    rows = [(3, datetime(2026, 12, 10, 9, 0, tzinfo=TZ), "ประชุม")]
    text = format_reminder_list(rows)
    assert "#3" in text and "ประชุม" in text and "10/12 09:00" in text


def test_format_calendar_marks_appointment_days():
    reminders = [
        (datetime(2026, 12, 9, 17, 15, tzinfo=TZ), "Test1"),
        (datetime(2026, 12, 25, 9, 0, tzinfo=TZ), "คริสต์มาส"),
    ]
    text = format_calendar(2026, 12, reminders)
    assert "ธันวาคม 2026" in text
    assert "Su Mo Tu We Th Fr Sa" in text
    assert " 9*" in text and "25*" in text   # วันที่มีนัดมี *
    assert "10 " in text                      # วันที่ไม่มีนัดไม่มี *
    assert "Test1" in text and "คริสต์มาส" in text
    assert "9/12 17:15" in text


def test_format_calendar_empty_month():
    text = format_calendar(2026, 11, [])
    assert "พฤศจิกายน 2026" in text
    assert "ไม่มีนัดเดือนนี้" in text


def test_format_calendar_ignores_other_months():
    reminders = [(datetime(2027, 1, 5, 9, 0, tzinfo=TZ), "ปีหน้า")]
    text = format_calendar(2026, 12, reminders)
    assert "ไม่มีนัดเดือนนี้" in text
    assert "ปีหน้า" not in text
