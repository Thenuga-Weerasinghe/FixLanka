# FixLanka: one container runs the API and serves the built React app (frontend/dist).
FROM python:3.12-slim

# ffmpeg converts browser voice recordings for Gemini
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY frontend/dist ./frontend/dist

# Database and uploaded photos live in /data. On Railway, attach a volume at /data so they survive redeploys.
RUN mkdir -p /data/storage
ENV DATABASE_URL=sqlite:////data/civic.db \
    STORAGE_DIR=/data/storage \
    PYTHONUNBUFFERED=1

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
