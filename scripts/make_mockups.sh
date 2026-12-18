#!/bin/sh
# Rebuilds docs/mockups/*.png from the real site on a scratch database (your own db.sqlite3 and the demo server's /tmp/focus-mock.sqlite3 are never touched):
# fresh demo data -> one order waiting for the buyer to confirm receipt -> a throw-away server on :8200 -> screenshots.
set -e
cd "$(dirname "$0")/.."
export DJANGO_DB_PATH=/tmp/focus-mockshots.sqlite3 DJANGO_SERVE_MEDIA=1 DJANGO_DEBUG=1
PY=.venv/bin/python

pkill -f "runserver 127.0.0.1:8200" 2>/dev/null || true
rm -f "$DJANGO_DB_PATH" "$DJANGO_DB_PATH-shm" "$DJANGO_DB_PATH-wal"
$PY manage.py migrate -v0
$PY manage.py seed_demo --photos --more > /dev/null   # demo photos (Unsplash) and ~60 goods of 6 shops, so the screens show a living market
SHIPPED_ORDER=$($PY manage.py shell -c "
from market.models import *
s = SubOrder.objects.filter(order__customer__user__username='99887766', status=SubStatus.PENDING, order__payment_status=PaymentStatus.PAID).order_by('id').first()
s.status = SubStatus.SHIPPED; s.save()
print(s.order.order_number)" | tail -1)
export SHIPPED_ORDER

$PY manage.py runserver 127.0.0.1:8200 --noreload > /tmp/focus-mock-server.log 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
until curl -s -o /dev/null http://127.0.0.1:8200/products/; do sleep 1; done

rm -f docs/mockups/*.png docs/mockups/mobile/*.png
node scripts/capture_mockups.mjs
