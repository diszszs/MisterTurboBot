"""Fetch weather and PM2.5 from Open-Meteo (free, no API key) and format a Thai report."""

import requests

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TIMEOUT = 10  # seconds

# WMO weather codes -> Thai description
WEATHER_CODES = {
    0: "☀️ ท้องฟ้าแจ่มใส",
    1: "🌤️ มีเมฆเล็กน้อย",
    2: "⛅ มีเมฆบางส่วน",
    3: "☁️ เมฆมาก",
    45: "🌫️ มีหมอก",
    48: "🌫️ มีหมอกน้ำค้างแข็ง",
    51: "🌦️ ฝนปรอยเล็กน้อย",
    53: "🌦️ ฝนปรอย",
    55: "🌦️ ฝนปรอยหนาแน่น",
    61: "🌧️ ฝนตกเล็กน้อย",
    63: "🌧️ ฝนตกปานกลาง",
    65: "🌧️ ฝนตกหนัก",
    80: "🌦️ ฝนตกเป็นช่วง ๆ",
    81: "🌧️ ฝนตกเป็นช่วง ๆ ปานกลาง",
    82: "⛈️ ฝนตกเป็นช่วง ๆ หนักมาก",
    95: "⛈️ พายุฝนฟ้าคะนอง",
    96: "⛈️ พายุฝนฟ้าคะนองและลูกเห็บ",
    99: "⛈️ พายุฝนฟ้าคะนองและลูกเห็บหนัก",
}


def pm25_level(pm25: float) -> str:
    """Thai Pollution Control Department PM2.5 levels (µg/m³, 2023 standard)."""
    if pm25 <= 15:
        return "🔵 ดีมาก"
    if pm25 <= 25:
        return "🟢 ดี"
    if pm25 <= 37.5:
        return "🟡 ปานกลาง"
    if pm25 <= 75:
        return "🟠 เริ่มมีผลกระทบต่อสุขภาพ ควรใส่หน้ากาก"
    return "🔴 มีผลกระทบต่อสุขภาพ ควรเลี่ยงกิจกรรมกลางแจ้ง"


def fetch_weather(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "Asia/Bangkok",
        "forecast_days": 1,
    }
    resp = requests.get(WEATHER_URL, params=params, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def fetch_air(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "pm2_5",
        "timezone": "Asia/Bangkok",
    }
    resp = requests.get(AIR_URL, params=params, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def format_report(city: str, weather: dict, air: dict) -> str:
    cur = weather["current"]
    daily = weather["daily"]
    pm25 = air["current"]["pm2_5"]
    rain = daily["precipitation_probability_max"][0]

    lines = [
        f"🌏 สภาพอากาศวันนี้ – {city}",
        "",
        WEATHER_CODES.get(cur["weather_code"], "🌡️ สภาพอากาศทั่วไป"),
        f"🌡️ ตอนนี้ {cur['temperature_2m']:.0f}°C "
        f"(ต่ำสุด {daily['temperature_2m_min'][0]:.0f}° / สูงสุด {daily['temperature_2m_max'][0]:.0f}°)",
        f"💧 ความชื้น {cur['relative_humidity_2m']}%",
        f"☔ โอกาสฝนตก {rain}%",
        f"😷 PM2.5: {pm25:.1f} µg/m³ – {pm25_level(pm25)}",
    ]
    if rain is not None and rain >= 50:
        lines += ["", "☂️ อย่าลืมพกร่มนะ!"]
    return "\n".join(lines)


def get_report(city: str, lat: float, lon: float) -> str:
    return format_report(city, fetch_weather(lat, lon), fetch_air(lat, lon))
