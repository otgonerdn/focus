FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_DB_PATH=/data/db.sqlite3 DJANGO_MEDIA_ROOT=/data/media DJANGO_BACKUP_DIR=/data/backups DJANGO_STATIC_ROOT=/app/staticfiles

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# market/static/market/css/focus.css is committed, so no Node is needed in the image.
COPY . .
RUN DJANGO_DEBUG=1 python manage.py collectstatic --noinput \
    && useradd --create-home app && mkdir -p /data && chown -R app /data /app
USER app
VOLUME /data
EXPOSE 8000
ENTRYPOINT ["sh", "deploy/entrypoint.sh"]
