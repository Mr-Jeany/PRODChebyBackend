FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --upgrade pip setuptools wheel \
 && pip install --no-cache-dir -r requirements.txt \
 && pip install --no-cache-dir gunicorn

COPY . .

EXPOSE 8080
ENV GUNICORN_APP=app:app
ENV FLASK_ENV=production

# Уберите SQLite переменные, используйте только PostgreSQL
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "app:app", "--workers", "3", "--timeout", "60"]