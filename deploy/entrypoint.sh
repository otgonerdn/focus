#!/bin/sh
# Container start: bring the database up to date, then serve with gunicorn.
set -e
python manage.py migrate --noinput
exec gunicorn focus.wsgi:application --bind 0.0.0.0:8000 --workers "${WEB_CONCURRENCY:-2}" --access-logfile -
