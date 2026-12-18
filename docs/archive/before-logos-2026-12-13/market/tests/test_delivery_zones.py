from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from market import locations
from market.models import Order, PaymentMethod, Product
from market.services import ServiceError, delivery_for, place_order, zone_summary, CartService

from .factories import PASSWORD, make_customer, make_product, make_store

ADDRESS = {'region': 'Улаанбаатар', 'district': 'Сүхбаатар', 'khoroo': '1-р хороо', 'details': 'Peace Tower 12 тоот'}


class LocationTests(SimpleTestCase):
    def test_there_are_21_aimags_and_the_capital(self):
        self.assertEqual(len(locations.AIMAGS), 21)
        self.assertEqual(len(set(locations.AIMAGS)), 21)
        self.assertEqual(len(locations.REGIONS), 22)
        self.assertEqual(locations.REGIONS[0], 'Улаанбаатар')

    def test_zones(self):
        self.assertEqual(locations.zone_of('Улаанбаатар'), 'city')
        self.assertEqual(locations.zone_of(' Улаанбаатар '), 'city')
        self.assertEqual(locations.zone_of('Дархан-Уул'), 'countryside')
        self.assertEqual(locations.zone_of('Ховд'), 'countryside')
        self.assertEqual(locations.zone_of(''), 'countryside')   # unknown is never treated as the cheap city zone

    def test_region_check(self):
        self.assertTrue(locations.is_region('Төв'))
        self.assertFalse(locations.is_region('Нью-Йорк'))
        self.assertFalse(locations.is_region(''))

    def test_compose_address_skips_empty_parts(self):
        self.assertEqual(locations.compose_address('Төв', 'Зуунмод', '', ' 3-р баг, 12 тоот '), 'Төв, Зуунмод, 3-р баг, 12 тоот')


class ZoneFeeTests(TestCase):
    def setUp(self):
        self.store = make_store(fee=5000, free_over=100000)
        self.store.delivers_countryside, self.store.countryside_fee = True, 15000
        self.store.save()

    def test_city_keeps_the_free_threshold_countryside_never_does(self):
        self.assertEqual(delivery_for(self.store, 150000, 'city'), 0)
        self.assertEqual(delivery_for(self.store, 50000, 'city'), 5000)
        self.assertEqual(delivery_for(self.store, 150000, 'countryside'), 15000)
        self.assertEqual(delivery_for(self.store, 1, 'countryside'), 15000)


class ZoneOrderTests(TestCase):
    def setUp(self):
        self.near = make_store('99110000', 'CityOnly', fee=5000)
        self.far = make_store('99110001', 'Everywhere', fee=6000)
        self.far.delivers_countryside, self.far.countryside_fee = True, 12000
        self.far.save()
        self.p_near = make_product(self.near, 'A', 10000, stock=5)
        self.p_far = make_product(self.far, 'B', 20000, stock=5)
        self.customer = make_customer()

    def test_city_order_uses_the_city_fee(self):
        o = place_order(self.customer, {self.p_far.pk: 1}, '99887766', 'УБ', region='Улаанбаатар')
        self.assertEqual((o.region, o.zone), ('Улаанбаатар', 'city'))
        self.assertEqual(o.total_amount, 20000 + 6000)

    def test_aimag_order_uses_the_countryside_fee(self):
        o = place_order(self.customer, {self.p_far.pk: 2}, '99887766', 'Дархан-Уул, Дархан', region='Дархан-Уул')
        self.assertEqual((o.region, o.zone), ('Дархан-Уул', 'countryside'))
        self.assertEqual(o.total_amount, 40000 + 12000)
        self.assertEqual(o.sub_orders.get().delivery_fee, 12000)

    def test_a_shop_that_does_not_deliver_there_blocks_the_whole_order(self):
        with self.assertRaises(ServiceError) as ctx:
            place_order(self.customer, {self.p_near.pk: 1, self.p_far.pk: 1}, '99887766', 'Ховд, Жаргалант', region='Ховд')
        self.assertIn('CityOnly', str(ctx.exception))
        self.assertEqual(Order.objects.count(), 0)
        self.p_far.refresh_from_db()
        self.assertEqual(self.p_far.stock, 5)          # nothing was taken from the shop that could deliver

    def test_unknown_region_is_rejected(self):
        with self.assertRaises(ServiceError):
            place_order(self.customer, {self.p_far.pk: 1}, '99887766', 'Нью-Йорк', region='Нью-Йорк')

    def test_zone_summary_lists_the_shops_that_cannot_deliver(self):
        from django.contrib.sessions.backends.db import SessionStore

        class Req:   # a tiny stand-in request: a guest cart lives in the session
            session = SessionStore()
            user = type('U', (), {'is_authenticated': False})()
        cart = CartService(Req())
        cart.add(self.p_near.pk, 1)
        cart.add(self.p_far.pk, 1)
        groups = cart.groups()
        city = zone_summary(groups, 'city')
        far = zone_summary(groups, 'countryside')
        self.assertEqual(city['blocked'], [])
        self.assertEqual(city['delivery'], 5000 + 6000)
        self.assertEqual(far['blocked'], ['CityOnly'])
        self.assertEqual(far['delivery'], 0 + 12000)     # the shop that does not deliver adds no fee; the order is blocked anyway


class CheckoutAddressTests(TestCase):
    def setUp(self):
        self.far = make_store('99110001', 'Everywhere', fee=6000)
        self.far.delivers_countryside, self.far.countryside_fee = True, 12000
        self.far.save()
        self.near = make_store('99110002', 'CityOnly', fee=5000)
        self.p = make_product(self.far, 'B', 20000, stock=5)
        self.q = make_product(self.near, 'A', 10000, stock=5)
        self.customer = make_customer('99887766')
        self.client.login(username='99887766', password=PASSWORD)

    def _post(self, **extra):
        return self.client.post(reverse('market:checkout'), {**ADDRESS, 'phone': '99887766', 'note': '', 'payment_method': 'qpay', **extra})

    def test_page_offers_the_regions_and_district_suggestions(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        r = self.client.get(reverse('market:checkout'))
        self.assertContains(r, 'Дархан-Уул')
        self.assertContains(r, 'Баянзүрх')                 # a district suggestion
        self.assertContains(r, 'Хотын дотор')

    def test_aimag_order_and_address_is_remembered(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        r = self._post(region='Төв', district='Зуунмод', khoroo='2-р баг', details='Төв цэнгэлдэхийн ард')
        order = Order.objects.get()
        self.assertEqual(order.zone, 'countryside')
        self.assertEqual(order.total_amount, 20000 + 12000)
        self.assertEqual(order.address, 'Төв, Зуунмод, 2-р баг, Төв цэнгэлдэхийн ард')
        self.customer.refresh_from_db()
        self.assertEqual((self.customer.city, self.customer.district), ('Төв', 'Зуунмод'))
        self.assertRedirects(r, reverse('market:pay', args=[order.order_number]))

    def test_blocked_shop_stops_the_order_with_a_message(self):
        self.client.post(reverse('market:cart_add', args=[self.q.pk]), {'quantity': 1})
        r = self._post(region='Ховд', district='Жаргалант', khoroo='', details='1-р баг')
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(r, 'хүргэдэггүй')

    def test_invalid_region_is_rejected_by_the_form(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self._post(region='Нью-Йорк')
        self.assertEqual(Order.objects.count(), 0)

    def test_details_are_required(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self._post(details='')
        self.assertEqual(Order.objects.count(), 0)

    def test_seller_settings_expose_countryside_delivery(self):
        self.client.logout()
        self.client.login(username='99110001', password=PASSWORD)
        r = self.client.post(reverse('market:seller_shop'), {
            'name': 'Everywhere', 'description': '', 'phone': '99110001', 'delivery_fee': 6000, 'free_delivery_over': 0,
            'delivers_countryside': 'on', 'countryside_fee': 9000, 'accepts_cod': 'on',
        })
        self.assertEqual(r.status_code, 302)
        self.far.refresh_from_db()
        self.assertEqual((self.far.delivers_countryside, self.far.countryside_fee), (True, 9000))
