#!/bin/sh
# Housekeeping loop (no cron daemon needed): release unpaid orders every 10 minutes, back the database up once a day.
last_backup=""
while true; do
  python manage.py expire_unpaid
  today=$(date +%Y%m%d)
  if [ "$today" != "$last_backup" ]; then
    python manage.py backup_db && last_backup="$today"
  fi
  sleep 600
done
