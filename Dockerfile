FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home --shell /usr/sbin/nologin mekwok \
    && mkdir -p instance/uploads \
    && chown -R mekwok:mekwok /app

USER mekwok

EXPOSE 8000

CMD ["sh", "-c", "flask --app wsgi:app bootstrap-db && gunicorn --workers 1 --threads 2 --timeout 60 --access-logfile - --bind 0.0.0.0:${PORT:-8000} wsgi:app"]
