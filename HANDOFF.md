# 📋 HANDOFF: Weather & PM2.5 Telegram Bot (โปรเจกต์ฝึก DevOps)

> **ถึง Claude ในแชตใหม่:** อ่านไฟล์นี้ให้จบก่อนเริ่มทำงาน แล้วทำงานต่อจากหัวข้อ "ขั้นต่อไป"
> อัปเดตล่าสุด: 2026-12-09

---

## 👤 เกี่ยวกับผู้ใช้
- กำลังจะไปฝึกงานตำแหน่ง **DevOps** และทำโปรเจกต์นี้เพื่อเตรียมตัวและใช้เป็นพอร์ต
- **ตอบเป็นภาษาไทยเสมอ** ส่วนคำศัพท์เทคนิค คำสั่ง และโค้ด ใช้ภาษาอังกฤษได้
- ใช้ **Windows 11** และ PowerShell
- อยากได้โปรเจกต์ที่**ใช้งานได้จริงในชีวิตประจำวัน** ไม่ใช่แค่โปรเจกต์ตัวอย่าง
- ⚠️ **อย่าขอ Telegram bot token จากผู้ใช้:** ให้ผู้ใช้ใส่ token ในไฟล์ `.env` บนเครื่องเอง

## 🎯 เป้าหมายของโปรเจกต์
สร้างบอท Telegram ส่วนตัวที่แจ้งสภาพอากาศและค่าฝุ่น PM2.5 เป็นภาษาไทย แล้วค่อย ๆ เพิ่มเครื่องมือ DevOps ทีละขั้น:

**Python → Docker → CI/CD (GitHub Actions) → Cloud (Terraform) → Kubernetes → Monitoring (Prometheus/Grafana)**

## 🧭 สิ่งที่ตัดสินใจไปแล้ว (และเหตุผล)
| เรื่อง | เลือก | เหตุผล |
|---|---|---|
| แพลตฟอร์มแชต | **Telegram** (ไม่ใช่ LINE) | ฟรีไม่จำกัดข้อความ ใช้ polling ได้โดยไม่ต้องมี URL สาธารณะ ส่วน LINE ฟรีแค่ประมาณ 300 push ต่อเดือน และต้องมี webhook HTTPS (LINE Notify ปิดไปแล้วตั้งแต่ปี 2025) |
| แหล่งข้อมูลอากาศ | **Open-Meteo** | ฟรี ไม่ต้องสมัคร ไม่ต้องใช้ API key มีข้อมูลทั้งอากาศและ PM2.5 |
| การเรียก Telegram | ใช้ **`requests` ตรง ๆ** ไม่ใช้ python-telegram-bot | ได้เห็นว่า HTTP API ทำงานอย่างไร และมี dependency น้อย |
| ระดับ PM2.5 | เกณฑ์**กรมควบคุมมลพิษ (ปี 2023)** | 0–15 ดีมาก / 15–25 ดี / 25–37.5 ปานกลาง / 37.5–75 เริ่มมีผลกระทบ / >75 มีผลกระทบ |
| ที่รันบอท | **แล็ปท็อปก่อน** → GitHub Actions ส่งแจ้งเตือนตอนเช้า → Cloud VM ฟรีเมื่ออยากให้ตอบแชตได้ 24 ชั่วโมง | ได้ใช้งานจริงเร็ว และเรียน DevOps ทีละขั้น |
| ตำแหน่งเริ่มต้น | ภูเก็ต (7.8804, 98.3923) — ผู้ใช้อยู่ภูเก็ต | เปลี่ยนได้ด้วย `CITY_NAME`, `LAT`, `LON` ใน `.env` |

## ✅ สิ่งที่ทำเสร็จแล้ว
โครงสร้างโปรเจกต์:
```
bot/
  __init__.py
  config.py      อ่าน TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, CITY_NAME, LAT, LON จาก env/.env
  telegram.py    TelegramClient: send_message(), get_updates() (long polling)
  weather.py     fetch_weather(), fetch_air(), pm25_level(), format_report(), get_report()
main.py          บอทแบบโต้ตอบ: /start (แสดง Chat ID), /weather หรือ /อากาศ, /help
                 ถ้าตั้ง TELEGRAM_CHAT_ID แล้ว บอทจะตอบเฉพาะเจ้าของ และลองเชื่อมต่อใหม่เองเมื่อเกิด error
notify.py        ส่งรายงานครั้งเดียวไปที่ TELEGRAM_CHAT_ID แล้วจบ (ไว้ใช้กับการตั้งเวลา)
tests/test_weather.py   pytest 4 ตัว (ระดับ PM2.5, จัดข้อความ, เตือนพกร่ม, weather code ที่ไม่รู้จัก)
requirements.txt        requests==2.32.3, python-dotenv==1.0.1
requirements-dev.txt    + pytest==8.3.4
pytest.ini              pythonpath = .
.env.example, .gitignore (.env อยู่ใน .gitignore แล้ว), README.md (ภาษาไทย)
```

**ตรวจสอบแล้ว:** เรียก API ของ Open-Meteo จริงแล้ว ชื่อข้อมูลทุกตัวตรงกับที่โค้ดใช้

**✅ ตรวจแล้ว (2026-12-09):**
- ติดตั้ง Python 3.12.10 ด้วย winget, สร้าง `.venv`, `pip install -r requirements-dev.txt` สำเร็จ
- `pytest` ผ่านครบ 4/4
- รัน `get_report()` ยิง Open-Meteo จริง ได้รายงานอากาศ+PM2.5 ของภูเก็ตถูกต้อง
- `git init` + commit แรกแล้ว (`.env` ไม่ถูก commit)

**⚠️ ยังไม่ได้ตรวจ:**
- ยังไม่เคยทดสอบกับ Telegram จริง (รอผู้ใช้สร้างบอทกับ BotFather + ใส่ token ใน `.env`)

## 🖥️ สภาพเครื่องตอนนี้
- ✅ Git 2.54, VS Code 1.127, winget
- ✅ **Python 3.12.10** ที่ `C:\Users\diszszs\AppData\Local\Programs\Python\Python312\python.exe` (ต้องเปิด terminal ใหม่ PATH ถึงอัปเดต)
- ✅ `.venv` พร้อมใช้ + `git init` แล้ว (branch `main`)
- ❌ **ยังไม่มี Docker**

## 🚀 ขั้นต่อไป (ทำตามลำดับ)

### ขั้นที่ 0: ให้บอทรันบนเครื่องได้ — ✅ เกือบเสร็จ (เหลือผู้ใช้ต่อ Telegram)
1. ✅ ติดตั้ง Python 3.12.10 (winget)
2. ✅ สร้าง venv + ติดตั้ง dependencies
3. ✅ `pytest` ผ่าน 4/4
4. ⬜ **ผู้ใช้**สร้างบอทกับ `@BotFather` → คัดลอก `.env.example` เป็น `.env` → ใส่ token **เอง**
5. ⬜ รัน `python main.py` → พิมพ์ `/start` ในบอท → นำ Chat ID ใส่ `.env` → ทดสอบ `/weather` และ `python notify.py`
6. ✅ `git init` + commit แรก (ตรวจแล้วว่า `.env` ไม่ถูก commit)

### ขั้นที่ 1: Docker — ✅ เสร็จแล้ว (2026-12-09)
- ✅ `Dockerfile` (python:3.12-slim, deps cache ก่อน copy โค้ด, รันด้วย non-root `appuser`, CMD = `python main.py`)
- ✅ `.dockerignore` (กัน `.env` + ไฟล์ dev เข้า image)
- ✅ `docker-compose.yml` (`env_file: .env`, `restart: unless-stopped`)
- ✅ ติดตั้ง Docker Desktop 4.102 (winget) — WSL2 มีอยู่แล้ว / `docker compose build` + `up -d` ผ่าน / บอทตอบ `/weather` จาก container จริง
- ⚠️ เกร็ด: terminal ที่เปิดก่อนลง Docker ต้องเติม PATH เอง `$env:PATH = "C:\Program Files\Docker\Docker\resources\bin;" + $env:PATH` ไม่งั้นหา `docker-credential-desktop` ไม่เจอตอน build (เปิด terminal ใหม่ก็หาย)
- หมายเหตุ: container นี้รันบน**แล็ปท็อป** จึงตอบแชตได้เฉพาะตอนเปิดเครื่อง + Docker Desktop → อยากให้ตอบ 24 ชม. ต้องขึ้น cloud (ขั้นที่ 3)

### ขั้นที่ 2: GitHub + CI/CD — ✅ ส่วนแจ้งเตือนเช้าเสร็จแล้ว (2026-12-09)
- ✅ repo: **https://github.com/diszszs/MisterTurboBot** (public) — push `main` แล้ว
- ✅ `ci.yml`: lint (ruff) + pytest ทุกครั้งที่ push/PR → รันผ่าน (success)
- ✅ `notify.yml`: cron `0 0 * * *` UTC = 07:00 ไทย + `workflow_dispatch` → ทดสอบด้วยมือผ่าน บอทเด้งรายงานจาก cloud จริง
- ✅ Secrets ตั้งแล้ว: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (ตั้งด้วย `gh secret set --body` ระวัง pipe ใน PS 5.1 เติม newline ทำให้ token พัง → ได้ 404 Not Found)
- ⚠️ หมายเหตุ cron ของ GitHub: อาจดีเลย์ไม่กี่นาที และถ้า repo **ไม่มี activity 60 วัน** scheduled workflow จะถูกปิดอัตโนมัติ (push อะไรสักอย่างเป็นระยะ หรือย้ายไป cloud ในขั้นที่ 3)
- ⬜ ยังไม่ทำ: build Docker image → push GHCR + scan ด้วย Trivy (รอหลังทำขั้นที่ 1 Docker)

### ขั้นที่ 3: Cloud — 🚧 กำลังทำ (แนวทาง Hybrid เพราะผู้ใช้ไม่ผูกบัตร)
ผู้ใช้**ไม่ต้องการผูกบัตร** → VM ฟรี (Oracle/GCP/AWS) ใช้ไม่ได้ทุกเจ้า เลยเปลี่ยนเป็น **Hybrid ฟรี 100% ไม่ใช้บัตร**:
- ✅ **ฐานข้อมูลย้ายขึ้น Neon** (serverless Postgres ฟรี ไม่ใช้บัตร, region Singapore) — host `ep-green-union-...ap-southeast-1.aws.neon.tech`
  - `docker-compose.yml` ตัด local `db` service ออก เหลือ `bot` เดี่ยว อ่าน `DATABASE_URL` (Neon) จาก `.env`
  - ตั้ง GitHub Secret `DATABASE_URL` แล้ว (ให้ GitHub Actions ต่อ Neon ได้)
  - Neon จะ sleep เมื่อ idle แล้วตื่นตอนมี query → โค้ด `_connect()` มี retry รองรับ
- ✅ **ฟีเจอร์ reminders เสร็จแล้ว:** workflow `reminders.yml` (cron ทุก 15 นาที) รัน `send_reminders.py` เช็ก Neon แล้วยิงเตือน — ทดสอบจาก GitHub Actions จริงแล้ว ทำงาน 24ชม.โดยไม่ต้องเปิดแล็ปท็อป
- ⬜ (ทางเลือกอนาคต) ถ้ายอมผูกบัตร/ใช้ virtual debit ค่อยทำ Terraform + VM จริงเพื่อโชว์พอร์ต IaC
- หมายเหตุ: บอทโต้ตอบ (`/expense` ฯลฯ) ยังรันบนแล็ปท็อปผ่าน Docker — แต่ตอนนี้ข้อมูลอยู่บน cloud แล้ว ย้าย host เมื่อไรก็ไม่หาย

### ขั้นที่ 4–5: Kubernetes และ Monitoring
- รันบน kind/minikube ด้วย Helm chart แล้วลองใช้ Argo CD
- เพิ่ม Prometheus metrics, Grafana dashboard และ alert เมื่อบอทล่ม

## 🎯 ฟีเจอร์ที่ผู้ใช้อยากได้ (ยืนยันแล้ว 2026-12-09) — บอท Turbo ตัวเดียวทำทั้งหมด
บอทนี้จะเป็น "ผู้ช่วยส่วนตัว" ไม่ใช่แค่บอทอากาศ ผู้ใช้อยากได้ 4 อย่าง:
1. 🌤️ **แจ้งอากาศ + PM2.5 ทุกเช้า** — ✅ เสร็จ (GitHub Actions cron)
2. 💸 **แจ้งรายจ่ายประจำเดือน** — ✅ เสร็จ (2026-12-09): `/expense <เงิน> <หมวด>` บันทึกลง PostgreSQL, `/summary` สรุปเดือนปัจจุบัน (รวม + 5 อันดับตามหมวด) ดู `bot/expenses.py`
3. ✅ **เตือนเรื่องที่ต้องทำ (reminders)** — ✅ เสร็จ (2026-12-09): `/remind 14:30 กินยา` หรือ `/remind 10/12 09:00 ประชุม` เก็บลง Neon; `send_reminders.py` + workflow `reminders.yml` (cron ทุก 15 นาที) ยิงเตือนที่ถึงเวลา → ทำงาน 24ชม.แม้ปิดแล็ปท็อป (ทดสอบจาก GitHub Actions จริงแล้ว); `/reminds` ดู, `/delremind <id>` ลบ
4. 🛒 **แจ้งเตือนเมื่อสินค้าที่อยากซื้อลดราคา** — ⬜ ยังไม่ทำ: เก็บลิงก์/ราคาเป้าหมาย + ดึงราคามาเทียบตาม schedule

**แนวทางสถาปัตยกรรม:** ฟีเจอร์ 2–4 ต้องเก็บ state → ตรงนี้คือจุดที่ **PostgreSQL** เข้ามา (สอดคล้อง DevOps roadmap: อีก container หนึ่ง, มี volume, backup) และต้องมี "scheduled job" (เริ่มจาก GitHub Actions cron → ภายหลังเป็น CronJob บน Kubernetes) แยกโค้ดเป็น handler ต่อคำสั่ง (`/expense`, `/remind`, `/watch`) เพื่อให้เพิ่มทีละตัวได้

**✅ PostgreSQL เข้าโปรเจกต์แล้ว (2026-12-09):**
- `docker-compose.yml` เพิ่ม service `db` (postgres:16-alpine, volume `pgdata`, healthcheck, bot `depends_on: db healthy`)
- `bot/expenses.py` ใช้ `psycopg[binary]` + SQL ตรง ๆ: `init_db()` (สร้างตาราง), `add_expense()`, `monthly_summary()`, และ helper บริสุทธิ์ `parse_expense()`/`format_summary()` (เทสต์ได้โดยไม่ต้องต่อ DB)
- `config.py` อ่าน `DATABASE_URL` (default `postgresql://turbo:turbo@db:5432/turbo` ตรงกับ compose)
- `main.py` เรียก `init_db()` ตอนเริ่ม + handler `/expense`, `/summary`
- tests เพิ่ม `tests/test_expenses.py` (รวมทั้งหมด 12 ผ่าน), CI ไม่ต้องมี DB จริงเพราะเทสต์เฉพาะ pure functions
- ⚠️ รัน local ต้องรันผ่าน `docker compose` (บอทต่อ DB ผ่านชื่อ host `db`) — จะรัน `python main.py` บน host ตรง ๆ ต้องตั้ง `DATABASE_URL` ชี้ localhost เอง

## 💡 ไอเดียเสริมอื่น ๆ
- แจ้งเตือนเมื่อเว็บไซต์ล่ม (uptime monitor)
- เพิ่มการส่งข้อความผ่าน LINE (แยกส่วน "ส่งข้อความ" ออกมาเป็น interface)
