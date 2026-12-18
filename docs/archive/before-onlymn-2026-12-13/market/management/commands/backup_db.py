import sqlite3
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Copy the SQLite database to BACKUP_DIR (safe while the site is running) and keep only the newest copies.'

    def add_arguments(self, parser):
        parser.add_argument('--keep', type=int, default=settings.BACKUP_KEEP, help='how many backups to keep (default %(default)s)')
        parser.add_argument('--dir', default=str(settings.BACKUP_DIR), help='target folder (default %(default)s)')

    def handle(self, *args, **opts):
        if connection.vendor != 'sqlite':
            raise CommandError('backup_db only supports SQLite.')
        from pathlib import Path
        target = Path(opts['dir'])
        target.mkdir(parents=True, exist_ok=True)
        dest = target / f"focus-{datetime.now():%Y%m%d-%H%M%S}.sqlite3"
        # The sqlite3 backup API takes a consistent snapshot even while other connections are writing.
        connection.ensure_connection()
        out = sqlite3.connect(str(dest))
        try:
            connection.connection.backup(out)
        finally:
            out.close()
        old = sorted(target.glob('focus-*.sqlite3'))[:-max(opts['keep'], 1)]
        for f in old:
            f.unlink()
        self.stdout.write(self.style.SUCCESS(f'{dest} ({dest.stat().st_size // 1024} KB), removed {len(old)} old'))
