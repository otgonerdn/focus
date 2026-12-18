from django.core.management.base import BaseCommand

from market.services import expire_unpaid


class Command(BaseCommand):
    help = 'Cancel orders that were not paid in time and give their stock back. Run it every few minutes (cron).'

    def add_arguments(self, parser):
        parser.add_argument('--minutes', type=int, default=30, help='hold time of a gateway order')
        parser.add_argument('--transfer-hours', type=int, default=None, help='hold time of a bank-transfer order (default from settings)')

    def handle(self, *args, **opts):
        n = expire_unpaid(opts['minutes'], opts['transfer_hours'])
        self.stdout.write(f'{n} unpaid order(s) released')
