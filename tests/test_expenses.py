from datetime import datetime
from decimal import Decimal

from bot.expenses import format_list, format_summary, parse_expense, parse_id


def test_parse_expense_basic():
    assert parse_expense("/expense 120 ข้าวมันไก่") == (Decimal("120"), "ข้าวมันไก่")


def test_parse_expense_with_decimal_and_comma():
    assert parse_expense("/expense 1,250.50 ค่าไฟ") == (Decimal("1250.50"), "ค่าไฟ")


def test_parse_expense_defaults_note_when_missing():
    assert parse_expense("/expense 50") == (Decimal("50"), "ไม่ระบุ")


def test_parse_expense_rejects_non_number():
    assert parse_expense("/expense abc กาแฟ") is None


def test_parse_expense_rejects_non_positive():
    assert parse_expense("/expense 0 test") is None
    assert parse_expense("/expense -30 test") is None


def test_parse_expense_rejects_missing_amount():
    assert parse_expense("/expense") is None


def test_format_summary_empty():
    text = format_summary(12, Decimal("0"), 0, [])
    assert "ยังไม่มีรายจ่าย" in text
    assert "ธันวาคม" in text


def test_format_summary_with_rows():
    rows = [("ข้าว", Decimal("300")), ("กาแฟ", Decimal("150.50"))]
    text = format_summary(12, Decimal("450.50"), 2, rows)
    assert "ธันวาคม" in text
    assert "450.50" in text
    assert "2 รายการ" in text
    assert "ข้าว" in text and "300.00" in text


def test_parse_id():
    assert parse_id("/delete 5") == 5
    assert parse_id("/ลบ 42") == 42
    assert parse_id("/delete") is None
    assert parse_id("/delete abc") is None


def test_format_list_empty():
    assert "ยังไม่มีรายจ่าย" in format_list([])


def test_format_list_with_rows():
    rows = [
        (7, Decimal("300"), "ข้าวมันไก่", datetime(2026, 12, 9, 8, 0)),
        (6, Decimal("55"), "กาแฟ", datetime(2026, 12, 8, 9, 0)),
    ]
    text = format_list(rows)
    assert "#7" in text and "ข้าวมันไก่" in text and "300.00" in text
    assert "#6" in text and "กาแฟ" in text
    assert "09/12" in text  # วันที่แบบ dd/mm
