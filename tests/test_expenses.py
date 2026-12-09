from decimal import Decimal

from bot.expenses import format_summary, parse_expense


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
