from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from market.models import Delivery, Order, OrderSource, Payout, PaymentMethod, PaymentStatus, PlatformSettings, Review, SubStatus
from market.services import (
    ServiceError, advance_sub_order, confirm_transfer, place_chat_order, place_order, receipt_of, report_transfer, vat_included,
)
from market.trust import MIN_ORDERS, stock_forecast, trust_of, watchlist

from .factories import PASSWORD, make_customer, make_product, make_store

ADDR = 'Улаанбаатар, Сүхбаатар, 1-р хороо, 12 тоот'


def paid_order(customer, product, qty=1, age_hours=0, shipped_after=None, method=PaymentMethod.TRANSFER):
    """A paid transfer order, optionally back-dated and shipped `shipped_after` hours after it was placed."""
    order = place_order(customer, {product.pk: qty}, '99887766', ADDR, payment_method=method)
    if method == PaymentMethod.TRANSFER:
        confirm_transfer(order)
    when = timezone.now() - timedelta(hours=age_hours)
    Order.objects.filter(pk=order.pk).update(created_at=when)
    if shipped_after is not None:
        sub = order.sub_orders.get()
        advance_sub_order(sub)
        sub.refresh_from_db()
        advance_sub_order(sub)
        Delivery.objects.filter(sub_order=sub).update(shipped_at=when + timedelta(hours=shipped_after))
    return order


class TrustScoreTests(TestCase):
    def setUp(self):
        self.store = make_store()
        self.product = make_product(self.store, price=10000, stock=100)
        self.customer = make_customer()

    def test_a_new_shop_has_no_score(self):
        t = trust_of(self.store)
        self.assertTrue(t.is_new)
        self.assertIsNone(t.score)
        self.assertEqual(t.label, 'Шинэ дэлгүүр')

    def test_too_few_orders_still_no_score(self):
        for _ in range(MIN_ORDERS - 1):
            paid_order(self.customer, self.product, age_hours=10, shipped_after=5)
        self.assertTrue(trust_of(self.store).is_new)

    def test_fast_shipping_scores_high(self):
        for _ in range(3):
            paid_order(self.customer, self.product, age_hours=100, shipped_after=6)
        t = trust_of(self.store)
        self.assertGreaterEqual(t.score, 90)
        self.assertEqual(t.level, 'great')
        self.assertEqual(t.late, 0)

    def test_orders_left_waiting_lower_the_score_and_get_flagged(self):
        for _ in range(3):
            paid_order(self.customer, self.product, age_hours=200)   # paid long ago, never shipped
        t = trust_of(self.store)
        self.assertEqual(t.late, 3)
        self.assertEqual(t.score, 0)
        self.assertEqual(t.level, 'watch')
        self.assertTrue(t.reasons)
        self.assertIn(self.store, [w['store'] for w in watchlist()])

    def test_a_recent_unshipped_order_is_not_late_yet(self):
        for _ in range(3):
            paid_order(self.customer, self.product, age_hours=5)
        self.assertEqual(trust_of(self.store).late, 0)

    def test_ratings_count(self):
        orders = [paid_order(self.customer, self.product, age_hours=100, shipped_after=6) for _ in range(3)]
        base = trust_of(self.store).score
        for o in orders:
            Review.objects.create(product=self.product, customer=self.customer, order=o, rating=1)
        self.assertLess(trust_of(self.store).score, base)

    def test_unpaid_orders_do_not_count(self):
        for _ in range(5):
            place_order(self.customer, {self.product.pk: 1}, '99887766', ADDR)
        self.assertEqual(trust_of(self.store).orders, 0)

    def test_self_made_chat_cash_orders_do_not_polish_the_score(self):
        for _ in range(4):
            place_chat_order(self.store, [(self.product.pk, 1)], 'Найз', '99001122', 'Улаанбаатар', ADDR, payment_method=PaymentMethod.COD)
        self.assertEqual(trust_of(self.store).orders, 0)

    def test_healthy_shops_stay_off_the_watchlist(self):
        for _ in range(3):
            paid_order(self.customer, self.product, age_hours=100, shipped_after=6)
        self.assertNotIn(self.store, [w['store'] for w in watchlist()])


class StockForecastTests(TestCase):
    def setUp(self):
        self.store = make_store()
        self.customer = make_customer()

    def test_no_sales_no_forecast(self):
        p = make_product(self.store, stock=10)
        self.assertEqual(stock_forecast(self.store), {})
        self.assertNotIn(p.pk, stock_forecast(self.store))

    def test_days_left_follow_the_sales_rate(self):
        p = make_product(self.store, stock=100, price=1000)
        p.created_at = timezone.now() - timedelta(days=60)
        p.save()
        paid_order(self.customer, p, qty=30, age_hours=24)   # 30 sold in the last 30 days -> 1 a day
        p.refresh_from_db()
        f = stock_forecast(self.store)[p.pk]
        self.assertAlmostEqual(f.per_day, 1.0, places=1)
        self.assertEqual(f.days_left, p.stock)     # 70 left at one a day
        self.assertFalse(f.warn)

    def test_fast_sellers_warn(self):
        p = make_product(self.store, stock=40, price=1000)
        p.created_at = timezone.now() - timedelta(days=60)
        p.save()
        paid_order(self.customer, p, qty=30, age_hours=24)
        p.refresh_from_db()   # 10 left, 1 a day
        f = stock_forecast(self.store)[p.pk]
        self.assertEqual(f.days_left, 10)
        self.assertTrue(f.warn)
        self.assertIn('10', f.text)

    def test_sales_older_than_30_days_are_ignored(self):
        p = make_product(self.store, stock=50, price=1000)
        paid_order(self.customer, p, qty=5, age_hours=24 * 45)
        self.assertEqual(stock_forecast(self.store), {})


class ChatOrderServiceTests(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.other = make_store('99110001', 'Other')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        self.foreign = make_product(self.other, 'Foreign', 5000, stock=5)
        s = PlatformSettings.load()
        s.bank_name, s.bank_account, s.bank_holder = 'Khan', '5000000000', 'Focus'
        s.save()

    def chat(self, lines=None, **kw):
        args = dict(buyer_name='Дорж', phone='99001122', region='Улаанбаатар', address=ADDR)
        args.update(kw)
        return place_chat_order(self.store, [(self.p.pk, 2)] if lines is None else lines, **args)

    def test_order_has_no_account_and_reserves_stock(self):
        o = self.chat()
        self.assertIsNone(o.customer)
        self.assertEqual(o.source, OrderSource.CHAT)
        self.assertEqual(o.buyer, 'Дорж')
        self.assertEqual(o.total_amount, 2 * 20000 + 5000)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 3)
        self.assertTrue(o.pay_token)

    def test_only_own_goods_may_be_sold(self):
        with self.assertRaises(ServiceError):
            self.chat([(self.foreign.pk, 1)])

    def test_needs_goods_and_a_name(self):
        with self.assertRaises(ServiceError):
            self.chat([])
        with self.assertRaises(ServiceError):
            self.chat(buyer_name='  ')

    def test_qpay_is_not_allowed_for_chat_orders(self):
        with self.assertRaises(ServiceError):
            self.chat(payment_method=PaymentMethod.QPAY)

    def test_same_product_twice_is_summed(self):
        o = self.chat([(self.p.pk, 1), (self.p.pk, 2)])
        self.assertEqual(o.sub_orders.get().items.get().quantity, 3)

    def test_not_enough_stock_is_refused(self):
        with self.assertRaises(ServiceError):
            self.chat([(self.p.pk, 99)])

    def test_tokens_are_unique(self):
        self.assertNotEqual(self.chat().pay_token, self.chat([(self.p.pk, 1)]).pay_token)


class ChatOrderLinkTests(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        s = PlatformSettings.load()
        s.bank_name, s.bank_account, s.bank_holder = 'Khan', '5000000000', 'Focus'
        s.save()
        self.order = place_chat_order(self.store, [(self.p.pk, 1)], 'Дорж', '99001122', 'Улаанбаатар', ADDR)
        self.url = reverse('market:order_link', args=[self.order.pay_token])

    def test_link_is_public_and_shows_the_bank_details(self):
        r = self.client.get(self.url)
        self.assertContains(r, '5000000000')
        self.assertContains(r, self.order.order_number)
        self.assertContains(r, 'Дорж')

    def test_wrong_token_is_a_404(self):
        self.assertEqual(self.client.get(reverse('market:order_link', args=['nope'])).status_code, 404)

    def test_a_web_order_cannot_be_opened_through_a_token(self):
        web = place_order(make_customer(), {self.p.pk: 1}, '99887766', ADDR)
        self.assertEqual(self.client.get(reverse('market:order_link', args=[web.pay_token])).status_code, 404)

    def test_buyer_reports_the_transfer_then_admin_confirms(self):
        self.client.post(reverse('market:link_report', args=[self.order.pay_token]), {'note': 'Khan 14:20'})
        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.payment.reported_at)
        confirm_transfer(self.order)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, PaymentStatus.PAID)

    def test_buyer_confirms_receipt_through_the_link_and_the_shop_is_owed(self):
        confirm_transfer(self.order)
        sub = self.order.sub_orders.get()
        advance_sub_order(sub)
        sub.refresh_from_db()
        advance_sub_order(sub)
        sub.refresh_from_db()
        self.assertEqual(sub.status, SubStatus.SHIPPED)
        self.client.post(reverse('market:link_received', args=[self.order.pay_token, sub.pk]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, SubStatus.COMPLETED)
        self.assertTrue(Payout.objects.filter(sub_order=sub, amount=sub.payout).exists())

    def test_receipt_is_for_the_order_owner_only_via_the_link(self):
        self.assertEqual(self.client.get(reverse('market:link_receipt', args=[self.order.pay_token])).status_code, 404)   # not paid yet
        confirm_transfer(self.order)
        r = self.client.get(reverse('market:link_receipt', args=[self.order.pay_token]))
        self.assertContains(r, 'Hoodie')

    def test_buyer_can_cancel_an_unpaid_chat_order(self):
        self.client.post(reverse('market:link_cancel', args=[self.order.pay_token]))
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, PaymentStatus.FAILED)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 5)

    def test_cash_chat_order_shows_the_parcel_progress_not_waiting_for_payment(self):
        o = place_chat_order(self.store, [(self.p.pk, 1)], 'Дорж', '99001122', 'Улаанбаатар', ADDR, payment_method=PaymentMethod.COD)
        r = self.client.get(reverse('market:order_link', args=[o.pay_token]))
        self.assertNotContains(r, 'Төлбөр хүлээгдэж байна')
        self.assertContains(r, 'Захиалга хүлээн авсан')

    def test_cod_chat_order_page_says_pay_the_courier(self):
        o = place_chat_order(self.store, [(self.p.pk, 1)], 'Дорж', '99001122', 'Улаанбаатар', ADDR, payment_method=PaymentMethod.COD)
        r = self.client.get(reverse('market:order_link', args=[o.pay_token]))
        self.assertContains(r, 'бэлнээр төлнө')
        self.assertNotContains(r, '5000000000')



class SellerChatViewTests(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        self.client.login(username='99110000', password=PASSWORD)
        s = PlatformSettings.load()
        s.bank_name, s.bank_account, s.bank_holder = 'Khan', '5000000000', 'Focus'
        s.save()

    def data(self, **kw):
        d = {'product': [str(self.p.pk)], 'qty': ['2'], 'buyer_name': 'Дорж', 'phone': '9900 1122', 'region': 'Улаанбаатар',
             'district': 'Баянгол', 'khoroo': '3-р хороо', 'details': '5 тоот', 'note': '', 'payment_method': 'transfer'}
        d.update(kw)
        return d

    def test_page_renders(self):
        r = self.client.get(reverse('market:seller_chat'))
        self.assertContains(r, 'Чатаар ирсэн захиалга')
        self.assertContains(r, 'Hoodie')

    def test_create_shows_the_link_to_send(self):
        r = self.client.post(reverse('market:seller_chat'), self.data(), follow=True)
        order = Order.objects.get(source=OrderSource.CHAT)
        self.assertEqual(order.buyer_name, 'Дорж')
        self.assertIn('Баянгол', order.address)
        self.assertContains(r, order.pay_token)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 3)

    def test_errors_keep_the_page_and_create_nothing(self):
        r = self.client.post(reverse('market:seller_chat'), self.data(product=[''], qty=['1']))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Order.objects.exists())

    def test_invalid_phone_is_reported(self):
        r = self.client.post(reverse('market:seller_chat'), self.data(phone='123'))
        self.assertContains(r, '8 оронтой')
        self.assertFalse(Order.objects.exists())

    def test_cancel_returns_stock(self):
        self.client.post(reverse('market:seller_chat'), self.data())
        order = Order.objects.get()
        self.client.post(reverse('market:seller_chat_cancel', args=[order.pk]))
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.FAILED)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 5)

    def test_another_seller_cannot_cancel_it(self):
        self.client.post(reverse('market:seller_chat'), self.data())
        order = Order.objects.get()
        make_store('99110009', 'Rival')
        self.client.logout()
        self.client.login(username='99110009', password=PASSWORD)
        self.assertEqual(self.client.post(reverse('market:seller_chat_cancel', args=[order.pk])).status_code, 404)

    def test_customers_cannot_open_the_page(self):
        make_customer('99000001')
        self.client.logout()
        self.client.login(username='99000001', password=PASSWORD)
        self.assertNotEqual(self.client.get(reverse('market:seller_chat')).status_code, 200)


class VatReceiptTests(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 11000, stock=5)
        self.customer = make_customer()

    def test_vat_is_one_eleventh_of_a_gross_price(self):
        self.assertEqual(vat_included(11000), 1000)
        self.assertEqual(vat_included(110), 10)
        self.assertEqual(vat_included(0), 0)
        self.assertEqual(vat_included(100), 9)    # 9.09 rounds down
        self.assertEqual(vat_included(105), 10)   # 9.545 rounds up

    def test_vat_is_shown_only_for_vat_payers(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.COD)
        [b] = receipt_of(order)
        self.assertFalse(b['vat_payer'])
        self.assertEqual(b['vat'], 0)
        self.store.vat_payer, self.store.tin = True, '1234567'
        self.store.save()
        [b] = receipt_of(order)
        self.assertEqual(b['total'], 11000 + 5000)
        self.assertEqual(b['vat'], vat_included(16000))
        self.assertEqual(b['net'] + b['vat'], b['total'])

    def test_receipt_page_for_the_buyer(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.COD)
        self.client.login(username='99887766', password=PASSWORD)
        r = self.client.get(reverse('market:receipt', args=[order.order_number]))
        self.assertContains(r, 'Hoodie')
        self.assertContains(r, 'Борлуулалтын баримт')

    def test_no_receipt_for_an_unpaid_transfer_order(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR)
        self.client.login(username='99887766', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:receipt', args=[order.order_number])).status_code, 404)

    def test_other_customers_cannot_read_it(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.COD)
        make_customer('99000002')
        self.client.login(username='99000002', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:receipt', args=[order.order_number])).status_code, 404)

    def test_seller_sees_only_their_own_part(self):
        other = make_store('99110005', 'Other')
        q = make_product(other, 'Cap', 3000, stock=5)
        order = place_order(self.customer, {self.p.pk: 1, q.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.COD)
        self.client.login(username='99110000', password=PASSWORD)
        r = self.client.get(reverse('market:seller_receipt', args=[order.pk]))
        self.assertContains(r, 'Hoodie')
        self.assertNotContains(r, 'Cap')

    def test_tin_is_validated_in_the_settings_form(self):
        self.client.login(username='99110000', password=PASSWORD)
        base = {'name': 'Mine', 'description': '', 'phone': '', 'delivery_fee': 5000, 'free_delivery_over': 0, 'countryside_fee': 0}
        r = self.client.post(reverse('market:seller_shop'), {**base, 'vat_payer': 'on', 'tin': ''})
        self.assertContains(r, 'ТТД-аа оруулна уу')
        r = self.client.post(reverse('market:seller_shop'), {**base, 'tin': 'abc'})
        self.assertContains(r, '5–12 оронтой')
        self.client.post(reverse('market:seller_shop'), {**base, 'vat_payer': 'on', 'tin': '1234567'})
        self.store.refresh_from_db()
        self.assertTrue(self.store.vat_payer)
        self.assertEqual(self.store.tin, '1234567')


class TrustViewsTests(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)

    def test_store_list_and_product_page_show_the_trust_chip(self):
        self.assertContains(self.client.get(reverse('market:stores')), 'Шинэ дэлгүүр')
        self.assertContains(self.client.get(reverse('market:product', args=[self.p.pk])), 'Шинэ дэлгүүр')

    def test_seller_dashboard_shows_trust_and_forecast(self):
        self.client.login(username='99110000', password=PASSWORD)
        r = self.client.get(reverse('market:seller'))
        self.assertContains(r, 'Итгэлцлийн оноо')
        self.assertContains(r, 'Нөөц дуусах таамаг')

    def test_admin_dashboard_lists_the_watchlist(self):
        from django.contrib.auth import get_user_model
        get_user_model().objects.create_user('boss', password=PASSWORD, is_staff=True)
        customer = make_customer()
        for _ in range(3):
            paid_order(customer, self.p, age_hours=200)
        self.client.login(username='boss', password=PASSWORD)
        r = self.client.get(reverse('market:manage'))
        self.assertContains(r, 'Анхаарах дэлгүүр')
        self.assertContains(r, 'Mine')

