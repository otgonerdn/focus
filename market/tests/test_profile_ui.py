"""Lab 11: the profile page shows a clear logged-in status badge and a responsive history table."""
from django.test import TestCase
from django.urls import reverse

from market.models import LoginAttempt

from .factories import make_customer


class ProfileStatusBadgeTests(TestCase):
    def setUp(self):
        self.customer = make_customer(phone='99009900', name='Цэцэг')
        LoginAttempt.objects.create(identifier='99009900', success=True)

    def test_status_badge_and_history_table_render(self):
        self.client.force_login(self.customer.user)
        r = self.client.get(reverse('market:profile'))
        self.assertContains(r, 'Нэвтэрсэн')
        # the history table scrolls horizontally instead of breaking layout on narrow screens
        self.assertContains(r, 'overflow-x-auto')
