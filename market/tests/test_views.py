from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from market.models import Cart, Income, Order, PaymentStatus, Product, ProductStatus, StoreStatus, SubOrder, SubStatus
from market.services import advance_sub_order, mark_paid, place_order

from .factories import PASSWORD, make_customer, make_product, make_store

ADDRESS = {'region': 'Улаанбаатар', 'district': 'Сүхбаатар', 'khoroo': '1-р хороо', 'details': 'Peace Tower 12 тоот'}


class ErrorPageTests(TestCase):
    def test_server_error_page_is_in_mongolian_and_hides_the_traceback(self):
        from django.contrib.auth.models import AnonymousUser
        from django.test import RequestFactory

        from market.views_shop import server_error
        request = RequestFactory().get('/')
        request.user = AnonymousUser()
        r = server_error(request)
        self.assertEqual(r.status_code, 500)
        self.assertContains(r, 'Дотоод алдаа', status_code=500)
        self.assertNotContains(r, 'Traceback', status_code=500)


class PublicPagesTests(TestCase):
    def setUp(self):
        self.store = make_store(name='Mobi')
        self.p = make_product(self.store, 'Phone Case', 15000, stock=4)

    def test_home_lists_goods(self):
        r = self.client.get(reverse('market:home'))
        self.assertContains(r, 'Phone Case')
        self.assertContains(r, 'Mobi')

    def test_search_no_result_message(self):
        r = self.client.get(reverse('market:catalog'), {'q': 'zzzzzz'})
        self.assertContains(r, 'олдсонгүй')

    def test_old_home_search_links_go_to_catalog(self):
        r = self.client.get(reverse('market:home'), {'q': 'Phone'})
        self.assertRedirects(r, f"{reverse('market:catalog')}?q=Phone")

    def test_catalog_lists_goods_with_paging(self):
        r = self.client.get(reverse('market:catalog'))
        self.assertContains(r, 'Phone Case')
        self.assertContains(r, 'Бүх бараа')

    def test_best_sellers_page_ranks_sold_goods(self):
        self.p.sold = 5
        self.p.save()
        make_product(self.store, 'Never Sold', 1000)
        r = self.client.get(reverse('market:best'))
        self.assertContains(r, 'Phone Case')
        self.assertNotContains(r, 'Never Sold')

    def test_stores_page_lists_only_active_shops(self):
        hidden = make_store('99110099', 'Hidden', status=StoreStatus.PENDING)
        make_product(hidden, 'Ghost', 1000)
        r = self.client.get(reverse('market:stores'))
        self.assertContains(r, 'Mobi')
        self.assertNotContains(r, 'Hidden')

    def test_categories_page_links_into_catalog(self):
        r = self.client.get(reverse('market:categories'))
        self.assertContains(r, f"{reverse('market:catalog')}?category={self.p.category.parent.slug if self.p.category.parent_id else self.p.category.slug}")

    def test_product_page_and_unknown_product(self):
        self.assertContains(self.client.get(self.p.get_absolute_url()), '15,000 ₮')
        self.assertEqual(self.client.get(reverse('market:product', args=[99999])).status_code, 404)

    def test_pending_store_goods_not_reachable(self):
        hidden = make_store('99110099', 'Hidden', status=StoreStatus.PENDING)
        item = make_product(hidden, 'Ghost', 1000)
        self.assertEqual(self.client.get(item.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(reverse('market:store', args=[hidden.slug])).status_code, 404)

    def test_suggest_returns_json(self):
        r = self.client.get(reverse('market:suggest'), {'q': 'Phone'})
        self.assertEqual(r.json()['items'][0]['label'], 'Phone Case')


class CartTests(TestCase):
    """The cart belongs to a signed-in customer, as in the use case diagram."""

    def setUp(self):
        self.store = make_store(name='Mobi', fee=5000)
        self.p = make_product(self.store, 'Case', 10000, stock=3)
        make_customer('99887766')
        self.client.login(username='99887766', password=PASSWORD)

    def test_cart_is_clamped_to_stock(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 10})
        r = self.client.get(reverse('market:cart'))
        self.assertContains(r, 'Case')
        self.assertContains(r, '30,000 ₮')   # 3 in stock, not 10

    def test_remove(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.client.post(reverse('market:cart_update', args=[self.p.pk]), {'action': 'remove'})
        self.assertContains(self.client.get(reverse('market:cart')), 'хоосон')

    def test_cannot_add_hidden_product(self):
        self.p.status = ProductStatus.HIDDEN
        self.p.save()
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.assertContains(self.client.get(reverse('market:cart')), 'хоосон')

    def test_cart_is_kept_between_visits(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2})
        self.client.logout()
        self.client.login(username='99887766', password=PASSWORD)
        self.assertContains(self.client.get(reverse('market:cart')), '20,000 ₮')


class GuestCartTests(TestCase):
    def setUp(self):
        self.store = make_store(name='Mobi', fee=5000)
        self.p = make_product(self.store, 'Case', 10000, stock=3)

    def test_guest_is_asked_to_sign_in_and_nothing_is_added(self):
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r['Location'])
        self.assertIn(reverse('market:product', args=[self.p.pk]), r['Location'])   # returns to the product after signing in
        self.assertEqual(Cart.objects.count(), 0)
        self.assertNotIn('cart', ''.join(self.client.session.keys()))

    def test_guest_cannot_change_a_cart(self):
        r = self.client.post(reverse('market:cart_update', args=[self.p.pk]), {'action': 'remove'})
        self.assertIn('/login/', r['Location'])

    def test_guest_sees_a_sign_in_prompt_on_the_cart_page(self):
        r = self.client.get(reverse('market:cart'))
        self.assertContains(r, 'Сагсаа ашиглахын тулд нэвтэрнэ үү')
        self.assertNotContains(r, 'Сагс хоосон')

    def test_open_redirect_is_refused(self):
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1, 'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', r['Location'])

    def test_a_seller_cannot_use_the_cart(self):
        self.client.login(username=self.store.seller.user.username, password=PASSWORD)
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Cart.objects.count(), 0)


class AccessTests(TestCase):
    def setUp(self):
        cache.clear()  # login rate-limit counters are per-process and outlive a single test otherwise

    def test_login_required_pages_redirect(self):
        for name in ('market:checkout', 'market:orders', 'market:profile', 'market:seller', 'market:manage'):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn('/login/', r['Location'])

    def test_customer_cannot_open_seller_center_or_admin(self):
        make_customer('99887766')
        self.client.login(username='99887766', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:seller')).status_code, 302)
        r = self.client.get(reverse('market:manage'))
        self.assertEqual(r.status_code, 302)

    def test_wrong_password(self):
        make_customer('99887766')
        r = self.client.post(reverse('market:login'), {'phone': '99887766', 'password': 'nope'})
        self.assertContains(r, 'буруу')

    def test_open_redirect_is_blocked(self):
        make_customer('99887766')
        r = self.client.post(reverse('market:login'), {'phone': '99887766', 'password': PASSWORD, 'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', r['Location'])

    def test_logout_requires_post(self):
        self.assertEqual(self.client.get(reverse('market:logout')).status_code, 405)

    def test_login_is_locked_out_after_too_many_wrong_passwords(self):
        make_customer('99887766')
        for _ in range(5):
            self.client.post(reverse('market:login'), {'phone': '99887766', 'password': 'nope'})
        r = self.client.post(reverse('market:login'), {'phone': '99887766', 'password': PASSWORD})
        self.assertContains(r, 'оролдлого хэт олон')
        self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_successful_login_clears_the_failure_count(self):
        make_customer('99887766')
        for _ in range(3):
            self.client.post(reverse('market:login'), {'phone': '99887766', 'password': 'nope'})
        self.client.post(reverse('market:login'), {'phone': '99887766', 'password': PASSWORD})
        self.client.logout()
        for _ in range(3):
            self.client.post(reverse('market:login'), {'phone': '99887766', 'password': 'nope'})
        r = self.client.post(reverse('market:login'), {'phone': '99887766', 'password': PASSWORD})
        self.assertTrue(r.wsgi_request.user.is_authenticated)


class CheckoutFlowTests(TestCase):
    def setUp(self):
        self.store = make_store(name='Mobi', fee=5000)
        self.p = make_product(self.store, 'Case', 10000, stock=5)
        self.customer = make_customer('99887766')
        self.client.login(username='99887766', password=PASSWORD)

    def test_full_purchase(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2})
        r = self.client.post(reverse('market:checkout'), {**ADDRESS, 'phone': '9988 7766', 'note': '', 'payment_method': 'qpay'})
        order = Order.objects.get()
        self.assertRedirects(r, reverse('market:pay', args=[order.order_number]))
        self.assertEqual(order.total_amount, 25000)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 3)
        self.assertContains(self.client.get(reverse('market:cart')), 'хоосон')

        self.client.post(reverse('market:pay_confirm', args=[order.order_number]), {'result': 'paid'})
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PAID)
        self.assertEqual(Income.objects.filter(store=self.store).count(), 1)

    def test_cancel_returns_stock(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2})
        self.client.post(reverse('market:checkout'), {**ADDRESS, 'phone': '99887766', 'note': '', 'payment_method': 'qpay'})
        order = Order.objects.get()
        self.client.post(reverse('market:pay_confirm', args=[order.order_number]), {'result': 'cancel'})
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 5)

    def test_invalid_phone_is_rejected(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        r = self.client.post(reverse('market:checkout'), {**ADDRESS, 'phone': '12', 'note': ''})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    def test_other_customer_cannot_see_my_order(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', 'Хаяг')
        make_customer('99000000', 'Бусад')
        self.client.logout()
        self.client.login(username='99000000', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:order_detail', args=[order.order_number])).status_code, 404)
        self.assertEqual(self.client.post(reverse('market:pay_confirm', args=[order.order_number]), {'result': 'paid'}).status_code, 404)

    def test_receive_then_review(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', 'Хаяг')
        mark_paid(order)
        sub = order.sub_orders.get()
        advance_sub_order(sub)
        advance_sub_order(sub)             # packed, shipped
        self.client.post(reverse('market:confirm_received', args=[order.order_number, sub.pk]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, SubStatus.COMPLETED)
        self.client.post(reverse('market:review_create', args=[order.order_number]), {'product_id': self.p.pk, 'rating': 5, 'comment': 'Гоё'})
        self.assertContains(self.client.get(self.p.get_absolute_url()), 'Гоё')


class SellerCenterTests(TestCase):
    def setUp(self):
        self.store = make_store('88001234', 'Nova')
        self.other = make_store('88009999', 'Other')
        self.mine = make_product(self.store, 'Mine', 5000)
        self.theirs = make_product(self.other, 'Theirs', 5000)
        self.client.login(username='88001234', password=PASSWORD)

    def test_dashboard_and_pages_open(self):
        for name in ('market:seller', 'market:seller_products', 'market:seller_orders', 'market:seller_finance', 'market:seller_shop', 'market:seller_product_new', 'market:seller_sheet'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_cannot_edit_or_delete_another_shops_product(self):
        self.assertEqual(self.client.get(reverse('market:seller_product_edit', args=[self.theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('market:seller_product_delete', args=[self.theirs.pk])).status_code, 404)
        self.assertTrue(Product.objects.filter(pk=self.theirs.pk).exists())

    def test_create_product(self):
        from market.models import Category
        cat = Category.objects.first()
        r = self.client.post(reverse('market:seller_product_new'), {
            'name': 'New', 'category': cat.pk, 'price': 9900, 'stock': 3, 'status': 'active', 'description': '', 'image_url': '',
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Product.objects.filter(store=self.store, name='New').exists())

    def test_price_must_be_positive(self):
        from market.models import Category
        cat = Category.objects.first()
        r = self.client.post(reverse('market:seller_product_new'), {'name': 'Bad', 'category': cat.pk, 'price': 0, 'stock': 1, 'status': 'active'})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Product.objects.filter(name='Bad').exists())

    def test_add_expense_and_see_net_profit(self):
        self.client.post(reverse('market:seller_finance'), {'kind': 'expense', 'e-date': '2026-10-01', 'e-category': 'ads', 'e-amount': '25000', 'e-note': 'FB'})
        r = self.client.get(reverse('market:seller_finance'), {'period': '2026-10'})
        self.assertContains(r, '25,000 ₮')

    def test_sale_income_cannot_be_deleted_by_hand(self):
        cust = make_customer('99887766')
        order = place_order(cust, {self.mine.pk: 1}, '99887766', 'Хаяг')
        mark_paid(order)
        inc = Income.objects.get(store=self.store)
        r = self.client.post(reverse('market:seller_finance_delete', args=['income', inc.pk]))
        self.assertEqual(r.status_code, 404)

    def test_seller_orders_only_show_paid_own_orders(self):
        cust = make_customer('99887766')
        paid = place_order(cust, {self.mine.pk: 1}, '99887766', 'Хаяг')
        mark_paid(paid)
        place_order(cust, {self.mine.pk: 1}, '99887766', 'Хаяг')     # left unpaid
        place_order(cust, {self.theirs.pk: 1}, '99887766', 'Хаяг')
        r = self.client.get(reverse('market:seller_orders'))
        self.assertContains(r, paid.order_number)
        self.assertEqual(len(r.context['rows']), 1)

    def test_seller_can_pack_but_not_complete(self):
        cust = make_customer('99887766')
        order = place_order(cust, {self.mine.pk: 1}, '99887766', 'Хаяг')
        mark_paid(order)
        sub = SubOrder.objects.get(order=order)
        self.client.post(reverse('market:seller_order_advance', args=[sub.pk]))
        self.client.post(reverse('market:seller_order_advance', args=[sub.pk]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, SubStatus.SHIPPED)
        self.client.post(reverse('market:seller_order_advance', args=[sub.pk]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, SubStatus.SHIPPED)       # only the buyer confirms receipt

    def test_csv_exports(self):
        r = self.client.get(reverse('market:seller_orders_csv'))
        self.assertEqual(r.status_code, 200)
        self.assertIn('text/csv', r['Content-Type'])
        self.assertEqual(self.client.get(reverse('market:seller_finance_csv')).status_code, 200)


class AdminPanelTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        cache.clear()
        get_user_model().objects.create_user('admin', password=PASSWORD, is_staff=True)
        self.store = make_store('88001234', 'Nova', status=StoreStatus.PENDING)

    def test_admin_login_is_locked_out_after_too_many_wrong_passwords(self):
        for _ in range(5):
            self.client.post(reverse('market:manage_login'), {'username': 'admin', 'password': 'nope'})
        r = self.client.post(reverse('market:manage_login'), {'username': 'admin', 'password': PASSWORD})
        self.assertContains(r, 'оролдлого хэт олон')
        self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_staff_approves_store_and_it_goes_live(self):
        self.client.login(username='admin', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:manage')).status_code, 200)
        self.client.post(reverse('market:manage_store_status', args=[self.store.pk]), {'status': 'active'})
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, StoreStatus.ACTIVE)

    def test_commission_setting_validated(self):
        self.client.login(username='admin', password=PASSWORD)
        self.client.post(reverse('market:manage_commission'), {'rate': '150'})
        from market.models import PlatformSettings
        self.assertEqual(float(PlatformSettings.load().commission_rate), 2.5)
        self.client.post(reverse('market:manage_commission'), {'rate': '4'})
        self.assertEqual(float(PlatformSettings.load().commission_rate), 4.0)

    def test_seller_cannot_approve_own_store(self):
        self.client.login(username='88001234', password=PASSWORD)
        r = self.client.post(reverse('market:manage_store_status', args=[self.store.pk]), {'status': 'active'})
        self.assertEqual(r.status_code, 302)
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, StoreStatus.PENDING)

    def test_admin_can_cancel_order_with_reason(self):
        store = make_store(name='Mobi', fee=0)
        p = make_product(store, 'Case', 10000, stock=5)
        customer = make_customer('99887766')
        order = place_order(customer, {p.pk: 1}, '99887766', 'Хаяг')
        self.client.login(username='admin', password=PASSWORD)
        self.client.post(reverse('market:manage_cancel_order', args=[order.pk]), {'reason': 'Барааны нөөц дууссан'})
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.FAILED)
        self.assertEqual(order.cancel_reason, 'Барааны нөөц дууссан')


class FavouriteTests(TestCase):
    def setUp(self):
        self.store = make_store(name='Mobi')
        self.p = make_product(self.store, 'Case', 10000, stock=5)
        make_customer('99887766')

    def test_guest_is_sent_to_login(self):
        r = self.client.post(reverse('market:fav_toggle', args=[self.p.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r['Location'])

    def test_toggle_and_filter(self):
        from market.models import Favourite
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:fav_toggle', args=[self.p.pk]), {'next': '/'})
        self.assertEqual(Favourite.objects.count(), 1)
        r = self.client.get(reverse('market:catalog'), {'fav': '1'})
        self.assertContains(r, 'Case')
        self.client.post(reverse('market:fav_toggle', args=[self.p.pk]), {'next': '/'})
        self.assertEqual(Favourite.objects.count(), 0)

    def test_open_redirect_is_blocked(self):
        self.client.login(username='99887766', password=PASSWORD)
        r = self.client.post(reverse('market:fav_toggle', args=[self.p.pk]), {'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', r['Location'])

    def test_store_link_filters_the_home_listing(self):
        other = make_store('99110099', 'Other')
        make_product(other, 'Elsewhere', 5000)
        r = self.client.get(reverse('market:store', args=[self.store.slug]), follow=True)
        self.assertContains(r, 'Case')
        self.assertNotContains(r, 'Elsewhere')
