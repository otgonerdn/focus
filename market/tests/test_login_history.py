"""Lab 10: register -> wrong password -> correct login -> history shows on the profile page -> logout, end to end."""
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from market.models import LoginAttempt
from .factories import PASSWORD


class LoginHistoryIntegrationTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_full_register_login_history_logout_flow(self):
        phone = '99112233'

        # 1. register a brand-new customer through the real view
        r = self.client.post(reverse('market:register'), {'full_name': 'Сараа', 'phone': phone, 'password': PASSWORD})
        self.assertRedirects(r, reverse('market:home'))
        self.client.post(reverse('market:logout'))

        # 2. one failed attempt (wrong password)
        r = self.client.post(reverse('market:login'), {'phone': phone, 'password': 'wrong-pass'})
        self.assertContains(r, 'буруу байна')
        self.assertEqual(LoginAttempt.objects.filter(identifier=phone, success=False).count(), 1)

        # 3. a correct login
        r = self.client.post(reverse('market:login'), {'phone': phone, 'password': PASSWORD})
        self.assertRedirects(r, reverse('market:home'))
        self.assertEqual(LoginAttempt.objects.filter(identifier=phone, success=True).count(), 1)

        # 4. the profile page's history table shows both attempts, newest first
        r = self.client.get(reverse('market:profile'))
        self.assertContains(r, 'Нэвтрэх түүх')
        attempts = list(r.context['login_history'])
        self.assertEqual(len(attempts), 2)
        self.assertTrue(attempts[0].success)   # the correct login, most recent
        self.assertFalse(attempts[1].success)  # the earlier wrong-password try

        # 5. logging out ends the session; the profile page is no longer reachable
        self.client.post(reverse('market:logout'))
        r = self.client.get(reverse('market:profile'))
        self.assertNotEqual(r.status_code, 200)
