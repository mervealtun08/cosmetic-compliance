FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 KOZMETIK_KOK=/app
# PDF raporda Türkçe karakter için DejaVu yazı tipi
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir -e .

# Kural kütüphanesi ve sözlükleri (salt okunur girdi). Mevzuat ham metinleri (sources/raw) imaja girmez.
COPY rules ./rules
COPY definitions ./definitions
COPY schema ./schema
COPY sources/*.json ./sources/

EXPOSE 8000
CMD ["python", "-m", "kozmetik.cli", "web", "--host", "0.0.0.0", "--port", "8000"]
