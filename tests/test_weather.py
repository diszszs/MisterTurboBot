from bot.weather import format_report, pm25_level

WEATHER = {
    "current": {"temperature_2m": 31.4, "relative_humidity_2m": 65, "weather_code": 2},
    "daily": {
        "temperature_2m_min": [25.2],
        "temperature_2m_max": [34.8],
        "precipitation_probability_max": [60],
    },
}
AIR = {"current": {"pm2_5": 42.3}}


def test_pm25_levels():
    assert "ดีมาก" in pm25_level(10)
    assert pm25_level(20).endswith("ดี")
    assert "ปานกลาง" in pm25_level(30)
    assert "หน้ากาก" in pm25_level(50)
    assert "เลี่ยง" in pm25_level(100)


def test_format_report_contains_key_info():
    text = format_report("กรุงเทพฯ", WEATHER, AIR)
    assert "กรุงเทพฯ" in text
    assert "31°C" in text
    assert "ต่ำสุด 25°" in text and "สูงสุด 35°" in text
    assert "42.3" in text
    assert "พกร่ม" in text  # rain chance >= 50%


def test_no_umbrella_when_dry():
    dry = {**WEATHER, "daily": {**WEATHER["daily"], "precipitation_probability_max": [10]}}
    assert "พกร่ม" not in format_report("กรุงเทพฯ", dry, AIR)


def test_unknown_weather_code_has_fallback():
    odd = {**WEATHER, "current": {**WEATHER["current"], "weather_code": 1234}}
    assert "สภาพอากาศทั่วไป" in format_report("กรุงเทพฯ", odd, AIR)
