# 백엔드(FastAPI) 이미지 — build context: test-harness/devkit
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY meeting_room ./meeting_room

EXPOSE 8000
CMD ["uvicorn", "meeting_room.main:app", "--host", "0.0.0.0", "--port", "8000"]
