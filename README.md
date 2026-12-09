# 🌤️ Weather & PM2.5 Telegram Bot

บอท Telegram ส่วนตัวที่แจ้งสภาพอากาศและค่าฝุ่น PM2.5 เป็นภาษาไทย
สร้างเป็นโปรเจกต์ฝึก DevOps: Python → Docker → CI/CD → Cloud → Kubernetes → Monitoring

## ฟีเจอร์
- `/weather` ดูอุณหภูมิ ความชื้น โอกาสฝนตก และค่า PM2.5 พร้อมระดับตามเกณฑ์กรมควบคุมมลพิษ
- `notify.py` ส่งรายงานอัตโนมัติ (ใช้กับการตั้งเวลา เช่น ทุกเช้า 7 โมง)
- ข้อมูลจาก [Open-Meteo](https://open-meteo.com/) ใช้ฟรี ไม่ต้องสมัครหรือใช้ API key

## โครงสร้าง
```
bot/
  config.py     อ่านค่าตั้งค่าจาก environment variables / .env
  telegram.py   เรียก Telegram Bot API ด้วย HTTP ธรรมดา
  weather.py    ดึงข้อมูลอากาศ + PM2.5 แล้วจัดข้อความภาษาไทย
main.py         บอทแบบโต้ตอบ (long polling) รันค้างไว้
notify.py       ส่งรายงานครั้งเดียวแล้วจบ
tests/          unit tests (pytest)
```

## วิธีรันบนเครื่อง (Windows PowerShell)
1. สร้างบอทกับ `@BotFather` ใน Telegram แล้วเก็บ token ไว้
2. ติดตั้ง dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements-dev.txt
   ```
3. คัดลอก `.env.example` เป็น `.env` แล้วใส่ `TELEGRAM_BOT_TOKEN`
4. รันบอท แล้วพิมพ์ `/start` ในบอทเพื่อดู Chat ID:
   ```powershell
   python main.py
   ```
5. ใส่ Chat ID ลงใน `TELEGRAM_CHAT_ID` ใน `.env` แล้วรันใหม่ (บอทจะตอบเฉพาะคุณ)
6. ทดสอบส่งรายงานอัตโนมัติ: `python notify.py`

## รัน tests
```powershell
pytest
```

## ความปลอดภัย
- อย่า commit ไฟล์ `.env` (มีอยู่ใน `.gitignore` แล้ว)
- ถ้า token หลุด ให้พิมพ์ `/revoke` กับ `@BotFather` เพื่อออก token ใหม่

## Roadmap
- [x] ขั้นที่ 0: บอทใช้งานได้บนเครื่อง
- [ ] ขั้นที่ 1: Dockerfile + docker-compose
- [ ] ขั้นที่ 2: GitHub Actions (test + ส่งแจ้งเตือนทุกเช้า)
- [ ] ขั้นที่ 3: Deploy ขึ้น Cloud VM ด้วย Terraform
- [ ] ขั้นที่ 4: Kubernetes
- [ ] ขั้นที่ 5: Prometheus + Grafana
