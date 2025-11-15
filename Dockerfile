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

RUN mkdir -p /app/data
EXPOSE 8080
ENV GUNICORN_APP=app:app
ENV DATABASE_URL=sqlite:///main.db
ENV FLASK_END=production

CMD ["bash", "-lc", "test -f main.db || ( [ -f main.db ] && cp main.db /app/data/main.db || true ); exec gunicorn --bind 0.0.0.0:8080 \"${GUNICORN_APP}\" --workers 3 --timeout 60"]
