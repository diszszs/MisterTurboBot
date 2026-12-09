# ---- ใช้ Python เวอร์ชัน slim (เล็ก เบา) เป็นฐาน ----
FROM python:3.12-slim

# ไม่ให้ Python เขียนไฟล์ .pyc และให้ log ออกทันที (ไม่ buffer)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# ติดตั้ง dependencies ก่อน copy โค้ด เพื่อให้ Docker cache layer นี้ไว้
# (ถ้าแก้โค้ดแต่ requirements เดิม จะไม่ต้องติดตั้งใหม่ = build เร็ว)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy เฉพาะโค้ดที่ container ต้องใช้จริง
COPY bot/ ./bot/
COPY main.py notify.py ./

# ---- ความปลอดภัย: สร้าง user ธรรมดา ไม่รันด้วย root ----
RUN useradd --create-home --uid 1000 appuser
USER appuser

# รันบอทแบบ long-polling ค้างไว้ (ตอบแชตได้ตลอด)
CMD ["python", "main.py"]
