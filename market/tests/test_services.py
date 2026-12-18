from datetime import date

from django.test import TestCase

from market.models import (
    Expense, Income, Order, PaymentStatus, PlatformSettings, ProductStatus, Review, StoreStatus, SubStatus,
)
from market.services import (
    ServiceError, advance_sub_order, cancel_unpaid, commission_of, delivery_for, expire_unpaid, filter_products,
    finance_summary, is_valid_phone, mark_paid, market_products, normalize_phone, place_order, register_customer,
    register_seller, reviewable_items, save_report, submit_review, to_free_delivery,
)

from .factories import make_customer, make_product, make_store


class PhoneTests(TestCase):
    def test_normalize_and_validate(self):
        self.assertEqual(normalize_phone('+976 9911-2233'), '99112233')
        self.assertEqual(normalize_phone('99112233'), '99112233')
        self.assertTrue(is_valid_phone('9911 2233'))
        self.assertFalse(is_valid_phone('1234'))
        self.assertFalse(is_valid_phone(''))


class CommissionTests(TestCase):
    def test_rounds_to_whole_tugrik(self):
        self.assertEqual(commission_of(100000, 2.5), 2500)
        self.assertEqual(commission_of(333, 2.5), 8)  # 8.325 -> 8
        self.assertEqual(commission_of(1, 50), 1)     # 0.5 rounds half up

    def test_percent_is_clamped(self):
        self.assertEqual(commission_of(1000, 150), 1000)
        self.assertEqual(commission_of(1000, -5), 0)


class DeliveryTests(TestCase):
    def test_free_over_threshold(self):
        store = make_store(fee=5000, free_over=300000)
        self.assertEqual(delivery_for(store, 299999), 5000)
        self.assertEqual(delivery_for(store, 300000), 0)
        self.assertEqual(to_free_delivery(store, 100000), 200000)
        self.assertEqual(to_free_delivery(store, 300000), 0)

    def test_zero_threshold_never_free(self):
        store = make_store(fee=5000, free_over=0)
        self.assertEqual(delivery_for(store, 10**9), 5000)
        self.assertEqual(to_free_delivery(store, 10), 0)


class RegistrationTests(TestCase):
    def test_customer_and_duplicate(self):
        c = register_customer('99112233', 'Болд', 'secret123')
        self.assertEqual(c.user.username, '99112233')
        self.assertTrue(c.user.check_password('secret123'))  # stored hashed, not plain
        with self.assertRaises(ServiceError):
            register_customer('99112233', 'Өөр', 'secret123')

    def test_seller_starts_with_pending_store(self):
        s = register_seller('88001234', 'Саран', 'secret123', 'Нова Трэнд')
        self.assertEqual(s.store.status, StoreStatus.PENDING)
        self.assertEqual(s.store.slug, 'nova-trend')

    def test_slug_is_unique(self):
        a = register_seller('88000001', 'A', 'secret123', 'Shop')
        b = register_seller('88000002', 'B', 'secret123', 'Shop')
        self.assertNotEqual(a.store.slug, b.store.slug)

    def test_invalid_phone_rejected(self):
        with self.assertRaises(ServiceError):
            register_customer('12', 'X', 'secret123')


class CatalogueTests(TestCase):
    def setUp(self):
        self.active = make_store('99110000', 'Active')
        self.pending = make_store('99110001', 'Pending', status=StoreStatus.PENDING)
        self.p1 = make_product(self.active, 'Red Hoodie', 10000)
        self.p2 = make_product(self.active, 'Blue Shirt', 20000, stock=0)
        self.hidden = make_product(self.active, 'Secret', 5000, status=ProductStatus.HIDDEN)
        self.p3 = make_product(self.pending, 'Unapproved', 7000)

    def test_only_active_shops_and_listed_goods_are_visible(self):
        names = set(market_products().values_list('name', flat=True))
        self.assertEqual(names, {'Red Hoodie', 'Blue Shirt'})

    def test_search_and_price_filter(self):
        qs, _ = filter_products(market_products(), {'q': 'hoodie'})
        self.assertEqual([p.name for p in qs], ['Red Hoodie'])
        qs, _ = filter_products(market_products(), {'min': '15000'})
        self.assertEqual([p.name for p in qs], ['Blue Shirt'])
        qs, applied = filter_products(market_products(), {'in_stock': '1'})
        self.assertEqual([p.name for p in qs], ['Red Hoodie'])
        self.assertTrue(applied['in_stock'])

    def test_garbage_filters_are_ignored(self):
        qs, applied = filter_products(market_products(), {'min': 'abc', 'sort': 'DROP TABLE'})
        self.assertEqual(qs.count(), 2)
        self.assertEqual(applied['sort'], 'popular')


class OrderFlowTests(TestCase):
    def setUp(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={'commission_rate': 2.5})
        self.mobi = make_store('99110000', 'Mobi', fee=5000, free_over=1000000)
        self.nova = make_store('99110001', 'Nova', fee=6000, free_over=0)
        self.phone = make_product(self.mobi, 'Phone', 2000000, stock=3)
        self.hoodie = make_product(self.nova, 'Hoodie', 100000, stock=5)
        self.customer = make_customer()

    def _order(self, items=None):
        items = items or {self.phone.pk: 1, self.hoodie.pk: 2}
        return place_order(self.customer, items, '99887766', 'УБ, Сүхбаатар, 1-р хороо')

    def test_cart_splits_into_one_suborder_per_shop(self):
        order = self._order()
        self.assertEqual(order.sub_orders.count(), 2)
        mobi = order.sub_orders.get(store=self.mobi)
        nova = order.sub_orders.get(store=self.nova)
        self.assertEqual(mobi.sub_total, 2000000)
        self.assertEqual(mobi.delivery_fee, 0)            # over the free-delivery threshold
        self.assertEqual(mobi.commission, 50000)          # 2.5%
        self.assertEqual(mobi.payout, 2000000 - 50000)
        self.assertEqual(nova.sub_total, 200000)
        self.assertEqual(nova.delivery_fee, 6000)
        self.assertEqual(nova.commission, 5000)
        self.assertEqual(nova.payout, 200000 - 5000 + 6000)
        self.assertEqual(order.total_amount, 2000000 + 200000 + 6000)
        self.assertEqual(order.payment.amount, order.total_amount)

    def test_stock_is_reserved_and_released_on_cancel(self):
        order = self._order()
        self.phone.refresh_from_db()
        self.hoodie.refresh_from_db()
        self.assertEqual((self.phone.stock, self.hoodie.stock), (2, 3))
        cancel_unpaid(order)
        self.phone.refresh_from_db()
        self.hoodie.refresh_from_db()
        self.assertEqual((self.phone.stock, self.hoodie.stock), (3, 5))
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.FAILED)
        self.assertFalse(order.sub_orders.exclude(status=SubStatus.CANCELLED).exists())

    def test_cannot_buy_more_than_stock(self):
        with self.assertRaises(ServiceError):
            self._order({self.phone.pk: 4})
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.stock, 3)             # nothing was taken
        self.assertEqual(Order.objects.count(), 0)         # and no half-made order is left

    def test_failed_checkout_rolls_back_everything(self):
        with self.assertRaises(ServiceError):
            self._order({self.hoodie.pk: 1, self.phone.pk: 99})
        self.hoodie.refresh_from_db()
        self.assertEqual(self.hoodie.stock, 5)

    def test_payment_is_idempotent_and_books_income(self):
        order = self._order()
        mark_paid(order)
        mark_paid(order)  # a repeated callback must not double count
        self.assertEqual(Income.objects.count(), 2)
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.sold, 1)
        inc = Income.objects.get(store=self.nova)
        self.assertEqual(inc.amount, 206000)
        self.assertEqual(inc.commission, 5000)

    def test_paid_order_cannot_be_cancelled(self):
        order = self._order()
        mark_paid(order)
        with self.assertRaises(ServiceError):
            cancel_unpaid(order)

    def test_cancelled_order_cannot_be_paid(self):
        order = self._order()
        cancel_unpaid(order)
        with self.assertRaises(ServiceError):
            mark_paid(order)

    def test_cancel_reason_is_recorded(self):
        order = self._order()
        cancel_unpaid(order, reason='Үйлчлүүлэгч татгалзсан')
        order.refresh_from_db()
        self.assertEqual(order.cancel_reason, 'Үйлчлүүлэгч татгалзсан')

    def test_cancel_without_reason_leaves_it_blank(self):
        order = self._order()
        cancel_unpaid(order)
        order.refresh_from_db()
        self.assertEqual(order.cancel_reason, '')

    def test_unpaid_orders_expire(self):
        order = self._order()
        Order.objects.filter(pk=order.pk).update(created_at=order.created_at.replace(year=2020))
        self.assertEqual(expire_unpaid(30), 1)
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.stock, 3)

    def test_status_moves_only_forward_and_only_when_paid(self):
        order = self._order()
        sub = order.sub_orders.get(store=self.nova)
        with self.assertRaises(ServiceError):
            advance_sub_order(sub)                         # unpaid
        mark_paid(order)
        self.assertEqual(advance_sub_order(sub).status, SubStatus.PACKED)
        self.assertEqual(advance_sub_order(sub).status, SubStatus.SHIPPED)
        self.assertEqual(advance_sub_order(sub).status, SubStatus.COMPLETED)
        with self.assertRaises(ServiceError):
            advance_sub_order(sub)                         # nothing after completed
        self.assertIsNotNone(sub.delivery.__class__.objects.get(sub_order=sub).delivered_at)

    def test_cannot_skip_a_stage(self):
        order = self._order()
        mark_paid(order)
        sub = order.sub_orders.get(store=self.nova)
        with self.assertRaises(ServiceError):
            advance_sub_order(sub, to=SubStatus.COMPLETED)


class ReviewTests(TestCase):
    def setUp(self):
        self.store = make_store()
        self.product = make_product(self.store, price=10000, stock=5)
        self.customer = make_customer()
        self.other = make_customer('99000000', 'Бусад')
        self.order = place_order(self.customer, {self.product.pk: 1}, '99887766', 'Хаяг')

    def _deliver(self):
        mark_paid(self.order)
        sub = self.order.sub_orders.get()
        for _ in range(3):
            advance_sub_order(sub)

    def test_cannot_review_unpaid_or_undelivered(self):
        with self.assertRaises(ServiceError):
            submit_review(self.customer, self.order, self.product.pk, 5, 'ok')
        mark_paid(self.order)
        with self.assertRaises(ServiceError):
            submit_review(self.customer, self.order, self.product.pk, 5, 'ok')

    def test_review_once_after_delivery(self):
        self._deliver()
        self.assertEqual(len(reviewable_items(self.order, self.customer)), 1)
        r = submit_review(self.customer, self.order, self.product.pk, 4, 'Сайн')
        self.assertEqual(r.rating, 4)
        with self.assertRaises(ServiceError):
            submit_review(self.customer, self.order, self.product.pk, 5, 'dahin')
        self.assertEqual(self.product.rating(), {'avg': 4.0, 'count': 1})

    def test_someone_else_cannot_review(self):
        self._deliver()
        with self.assertRaises(ServiceError):
            submit_review(self.other, self.order, self.product.pk, 5, 'x')

    def test_rating_range_and_length(self):
        self._deliver()
        with self.assertRaises(ServiceError):
            submit_review(self.customer, self.order, self.product.pk, 6, '')
        with self.assertRaises(ServiceError):
            submit_review(self.customer, self.order, self.product.pk, 3, 'x' * 501)
        self.assertEqual(Review.objects.count(), 0)


class FinanceTests(TestCase):
    def setUp(self):
        self.store = make_store(fee=5000, rate=2.5)
        self.product = make_product(self.store, price=100000, stock=20)
        self.customer = make_customer()

    def test_net_profit_is_income_minus_commission_minus_expense(self):
        order = place_order(self.customer, {self.product.pk: 4}, '99887766', 'Хаяг')   # 400000 + 5000 delivery
        mark_paid(order)
        today = date.today()
        Expense.objects.create(store=self.store, amount=50000, category='ads', date=today)
        Income.objects.create(store=self.store, amount=10000, source=Income.MANUAL, date=today)
        s = finance_summary(self.store, today.strftime('%Y-%m'))
        self.assertEqual(s['income'], 405000 + 10000)
        self.assertEqual(s['commission'], 10000)           # 2.5% of 400000
        self.assertEqual(s['expense'], 50000)
        self.assertEqual(s['net_profit'], 415000 - 10000 - 50000)

    def test_report_snapshot_is_updated_not_duplicated(self):
        period = date.today().strftime('%Y-%m')
        Expense.objects.create(store=self.store, amount=1000, date=date.today())
        r1 = save_report(self.store, period)
        Expense.objects.create(store=self.store, amount=500, date=date.today())
        r2 = save_report(self.store, period)
        self.assertEqual(r1.pk, r2.pk)
        self.assertEqual(r2.total_expense, 1500)
        self.assertEqual(r2.net_profit, -1500)

    def test_period_filter_excludes_other_months(self):
        Expense.objects.create(store=self.store, amount=1000, date=date(2020, 1, 15))
        self.assertEqual(finance_summary(self.store, '2020-02')['expense'], 0)
        self.assertEqual(finance_summary(self.store, '2020-01')['expense'], 1000)
        self.assertEqual(finance_summary(self.store)['expense'], 1000)

    def test_store_specific_commission_overrides_platform(self):
        special = make_store('99110055', 'Special', rate=10)
        p = make_product(special, 'X', 10000, stock=5)
        order = place_order(self.customer, {p.pk: 1}, '99887766', 'Хаяг')
        self.assertEqual(order.sub_orders.get().commission, 1000)
