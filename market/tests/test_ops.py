import sqlite3
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TransactionTestCase

from market.models import Order, PaymentStatus
from market.services import place_order

from .factories import make_customer, make_product, make_store


class OpsCommandTests(TransactionTestCase):
    def test_expire_unpaid_command_releases_stock(self):
        from datetime import timedelta
        from django.utils import timezone
        store = make_store()
        p = make_product(store, stock=5)
        o = place_order(make_customer(), {p.pk: 2}, '99887766', 'УБ')
        Order.objects.filter(pk=o.pk).update(created_at=timezone.now() - timedelta(hours=30))
        out = StringIO()
        call_command('expire_unpaid', stdout=out)
        o.refresh_from_db()
        p.refresh_from_db()
        self.assertEqual(o.payment_status, PaymentStatus.FAILED)
        self.assertEqual(p.stock, 5)
        self.assertIn('1 unpaid', out.getvalue())

    def test_backup_makes_a_readable_copy_and_prunes_old_ones(self):
        make_store()
        with tempfile.TemporaryDirectory() as d:
            for i in range(3):
                (Path(d) / f'focus-2000010{i}-000000.sqlite3').write_bytes(b'old')
            call_command('backup_db', dir=d, keep=2, stdout=StringIO())
            files = sorted(Path(d).glob('focus-*.sqlite3'))
            self.assertEqual(len(files), 2)
            newest = files[-1]
            db = sqlite3.connect(str(newest))
            try:
                n = db.execute('select count(*) from market_store').fetchone()[0]
            finally:
                db.close()
            self.assertEqual(n, 1)
