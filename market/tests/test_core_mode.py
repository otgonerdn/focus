"""With FOCUS_EXTRAS off (the default) the site shows exactly the use cases of the diagram; the extras are hidden, not deleted."""
import io
import json
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from market.models import Category, PlatformSettings, Product, Store

from .factories import PASSWORD, make_customer, make_product, make_store
from .test_diagram import AdminCases, CustomerCases, GuestCases, SellerCases, SellerSeesOrders, TransferIsChecked

HIDDEN_SELLER_PAGES = ['market:seller_chat', 'market:seller_finance', 'market:seller_settlements', 'market:seller_plan', 'market:seller_archive']


@override_settings(FOCUS_EXTRAS=False)
class CoreGuest(GuestCases):
    pass


@override_settings(FOCUS_EXTRAS=False)
class CoreCustomer(CustomerCases):
    pass


@override_settings(FOCUS_EXTRAS=False)
class CoreSeller(SellerCases):
    pass


@override_settings(FOCUS_EXTRAS=False)
class CoreAdmin(AdminCases):
    pass


@override_settings(FOCUS_EXTRAS=False)
class CoreSellerSeesOrders(SellerSeesOrders):
    pass


@override_settings(FOCUS_EXTRAS=False)
class CoreTransferIsChecked(TransferIsChecked):
    pass


@override_settings(FOCUS_EXTRAS=False)
class CoreModeHidesExtras(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)

    def test_seller_menu_has_only_the_diagram_pages(self):
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_products'))
        self.assertEqual([i['label'] for i in page.context['nav']], ['Самбар', 'Бараа', 'Захиалга', 'Дэлгүүрийн тохиргоо'])
        self.assertContains(page, '>Тохиргоо</a>')   # the phone's bottom menu says it in one word
        for hidden in ('Чат захиалга', 'Санхүү', 'Тооцоо', 'Төлөвлөгөө', 'Архив'):
            self.assertNotContains(page, f'>{hidden}<')

    def test_hidden_seller_pages_are_not_found(self):
        self.client.login(username='99110000', password=PASSWORD)
        for name in HIDDEN_SELLER_PAGES:
            self.assertEqual(self.client.get(reverse(name)).status_code, 404, name)

    def test_seller_dashboard_has_no_trust_or_forecast_cards(self):
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller'))
        self.assertNotContains(page, 'Итгэлцлийн оноо')
        self.assertNotContains(page, 'Нөөц дуусах таамаг')

    def test_seller_dashboard_shows_the_work_that_waits(self):
        from market.services import place_order
        place_order(make_customer(name='Сараа'), {self.p.pk: 1}, '99887766', 'Сүхбаатар 1', payment_method='cod')
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller'))
        # to deliver (UC14) and running out (UC10) with what to do about it; the other pages are one click away in the menu
        for text in ('Хүргэх захиалга', 'Сараа', 'Сүхбаатар 1', 'Үлдэгдэл бага бараа', 'Бараа орлого авах: Hoodie'):
            self.assertContains(page, text)
        self.assertEqual((page.context['queue_count'], page.context['low_count'], page.context['product_count']), (1, 1, 1))
        self.assertEqual(page.content.decode().count(f'href="{reverse("market:seller_product_new")}"'), 1)   # not doubled
        products = self.client.get(reverse('market:seller_products'))
        self.assertNotContains(products, 'Зарагдсан')               # sales figures are not a seller use case
        self.assertContains(products, '>Засах</a>', html=False)       # one labelled menu: Засах · Нуух · Устгах
        self.assertNotContains(products, 'bg-sky-100')
        self.assertContains(self.client.get(reverse('market:seller_product_new')), 'data-validate')
        for extra in ('Орлого (энэ сар)', 'Бэлэн үлдэгдэл', 'Профайл', 'Сарын харьцаа'):
            self.assertNotContains(page, extra)

    def test_shop_shows_no_favourites_trust_or_receipts(self):
        customer = make_customer()
        self.client.login(username='99887766', password=PASSWORD)
        self.assertNotContains(self.client.get(reverse('market:catalog')), 'fav=1')
        self.assertNotContains(self.client.get(reverse('market:product', args=[self.p.pk])), 'Шинэ дэлгүүр')
        self.assertNotContains(self.client.get(reverse('market:profile')), 'fav=1')
        self.assertEqual(self.client.post(reverse('market:fav_toggle', args=[self.p.pk])).status_code, 404)

    def test_profile_does_not_edit_name_or_address(self):
        customer = make_customer(name='Болд')
        self.client.login(username='99887766', password=PASSWORD)
        page = self.client.get(reverse('market:profile'))
        for text in ('Болд', '99887766', 'Гарах', 'Миний захиалга'):
            self.assertContains(page, text)
        for text in ('name="full_name"', 'Хүргэлтийн хаяг'):
            self.assertNotContains(page, text)
        before = (customer.full_name, customer.city, customer.district)
        self.client.post(reverse('market:profile'), {'full_name': 'Өөр нэр', 'city': 'Дархан-Уул', 'district': 'Дархан'})
        customer.refresh_from_db()
        self.assertEqual((customer.full_name, customer.city, customer.district), before)
        with override_settings(FOCUS_EXTRAS=True):                      # the optional mode keeps the form
            self.assertContains(self.client.get(reverse('market:profile')), 'name="full_name"')

    def test_pages_and_menus_beyond_the_diagram_are_hidden(self):
        for name in ('market:best', 'market:stores', 'market:help'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 404, name)
        for url in (reverse('market:home'), reverse('market:catalog')):
            page = self.client.get(url)
            for extra in (reverse('market:best'), reverse('market:stores'), reverse('market:help'), 'Хүргэлт үнэгүй', 'хүн авсан', 'theme-toggle', 'Итгэлцлийн оноо'):
                self.assertNotContains(page, extra, msg_prefix=f'{url} shows "{extra}"')

    def test_home_has_search_categories_and_new_goods_only(self):
        page = self.client.get(reverse('market:home'))
        self.assertContains(page, 'Бараа эсвэл дэлгүүр хайх')
        self.assertContains(page, 'Шинэ бараа')
        self.assertContains(page, self.p.name)
        self.assertContains(page, reverse('market:register'))

    def test_receipts_are_hidden(self):
        from market.services import place_order
        customer = make_customer()
        order = place_order(customer, {self.p.pk: 1}, '99887766', 'Улаанбаатар, Сүхбаатар', payment_method='cod')
        self.client.login(username='99887766', password=PASSWORD)
        self.assertNotContains(self.client.get(reverse('market:order_detail', args=[order.order_number])), 'Баримт харах')
        self.assertEqual(self.client.get(reverse('market:receipt', args=[order.order_number])).status_code, 404)

    def test_admin_has_only_the_diagram_pages(self):
        get_user_model().objects.create_user('boss', password=PASSWORD, is_staff=True)
        self.client.login(username='boss', password=PASSWORD)
        page = self.client.get(reverse('market:manage'))
        self.assertContains(page, 'Нийт борлуулалт')
        self.assertContains(page, 'Дэлгүүрүүд')
        self.assertContains(page, 'Хаах')
        for extra in ('Шилжүүлэг баталгаажуулах', 'Платформын данс', 'Борлуулагчтай тооцоо', 'Платформын шимтгэл', 'Шимтгэлийн орлого',
                      'Борлуулагчдад олгох', 'Анхаарах дэлгүүр'):
            self.assertNotContains(page, extra)
        self.assertContains(self.client.get(reverse('market:manage_categories')), 'Ангилал')

    def test_payment_choice_is_transfer_or_cash_and_the_transfer_waits_for_the_admin(self):
        from market.models import Order, PaymentMethod, PaymentStatus
        from market.services import place_order
        customer = make_customer()
        PlatformSettings.objects.update_or_create(pk=1, defaults={'bank_name': 'Khan', 'bank_account': '5000', 'bank_holder': 'F'})
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        page = self.client.get(reverse('market:checkout'))
        self.assertContains(page, 'Дансаар шилжүүлэх')
        self.assertContains(page, 'Хүргэлтээр бэлнээр')
        self.assertNotContains(page, 'QPay')
        order = place_order(customer, {self.p.pk: 1}, '99887766', 'Улаанбаатар, Сүхбаатар', payment_method=PaymentMethod.TRANSFER)
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        pay = self.client.get(reverse('market:pay', args=[order.order_number]))
        self.assertContains(pay, 'Би шилжүүлсэн')
        self.assertNotContains(pay, 'Админ шалгаж')
        self.client.post(reverse('market:pay_report', args=[order.order_number]), {'note': ''})
        self.assertEqual(Order.objects.get(pk=order.pk).payment_status, PaymentStatus.PENDING)

    def test_the_demo_gateway_is_refused(self):
        from market.models import PaymentMethod
        from market.services import ServiceError, place_order
        customer = make_customer()
        with self.assertRaises(ServiceError):
            place_order(customer, {self.p.pk: 1}, '99887766', 'Улаанбаатар, Сүхбаатар', payment_method=PaymentMethod.QPAY)

    def test_order_tabs_follow_the_diagram_and_the_seller_only_reads_orders(self):
        from market.models import PaymentMethod
        from market.services import place_order
        customer = make_customer()
        order = place_order(customer, {self.p.pk: 1}, '99887766', 'Улаанбаатар, Сүхбаатар', payment_method=PaymentMethod.COD)
        self.client.login(username='99887766', password=PASSWORD)
        page = self.client.get(reverse('market:orders'))
        self.assertEqual([k for k, _, _ in page.context['tabs']], ['all', 'pay', 'receive', 'review'])   # no «Хүргэгдэх»
        self.assertContains(page, order.order_number)
        self.client.logout()
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_orders'))
        self.assertContains(page, order.order_number)
        self.assertNotContains(page, 'Баглаж эхлэх')     # read only: no shipping steps for the seller
        for name in ('market:seller_sheet', 'market:seller_orders_csv'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 404)

    def test_products_have_tabs_with_counts_instead_of_a_status_column(self):
        from market.models import ProductStatus
        make_product(self.store, 'Cap', 9000, stock=50, status=ProductStatus.HIDDEN)
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_products'))
        self.assertEqual([(k, n) for k, _, n in page.context['tabs']], [('all', 2), ('active', 1), ('hidden', 1), ('low', 1)])
        hidden = self.client.get(reverse('market:seller_products'), {'show': 'hidden'})
        self.assertEqual([p.name for p in hidden.context['page']], ['Cap'])
        old_link = self.client.get(reverse('market:seller_products'), {'low': '1'})   # the home's «Бүгд ›» link
        self.assertEqual(old_link.context['show'], 'low')

    def test_goods_receipt_and_price_stay(self):
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_products'))
        self.assertContains(page, reverse('market:seller_product_price', args=[self.p.pk]))
        self.assertContains(page, reverse('market:seller_stock'))
        self.assertEqual(self.client.get(reverse('market:seller_stock')).status_code, 200)


class ExtrasCanBeSwitchedOn(TestCase):
    def test_default_test_run_has_them_on(self):
        store = make_store('99110000', 'Mine')
        self.client.login(username='99110000', password=PASSWORD)
        self.assertContains(self.client.get(reverse('market:seller_products')), '>Чат захиалга<')
        self.assertEqual(self.client.get(reverse('market:seller_chat')).status_code, 200)


@override_settings(FOCUS_EXTRAS=False)
class CoreCartAndOrder(TestCase):
    """Сагсанд бараа нэмж, хасах · Бараа захиалах («include» Хаяг оруулах, Төлбөр сонгох) · Захиалга цуцлах ·
    Хүлээн авсныг баталгаажуулах («include» Бараа үнэлэх): only these, nothing extra."""
    ADDRESS = {'phone': '99887766', 'region': 'Улаанбаатар', 'district': 'Сүхбаатар', 'khoroo': '1-р хороо', 'details': '12 тоот'}

    def setUp(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={'bank_name': 'Khan', 'bank_account': '5000', 'bank_holder': 'F'})
        self.store = make_store('99110000', 'Mine', free_over=100000)
        self.store.accepts_cod = False          # a shop setting of the extras: the core ignores it
        self.store.save()
        self.p = make_product(self.store, 'Phone', 900000, stock=5)
        make_customer()
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})

    def test_cart_has_no_free_delivery_chase(self):
        page = self.client.get(reverse('market:cart'))
        self.assertContains(page, 'Сагснаас хасах')
        self.assertNotContains(page, 'Хүргэлт үнэгүй болоход')
        self.assertNotContains(page, 'Хүргэлт үнэгүй болсон')

    def test_checkout_asks_the_address_and_a_payment_with_nothing_chosen_for_the_customer(self):
        page = self.client.get(reverse('market:checkout'))
        self.assertContains(page, 'Хаяг оруулах')
        self.assertContains(page, 'Төлбөр сонгох')
        self.assertNotContains(page, 'checked')
        self.assertNotContains(page, 'name="note"')
        self.assertNotContains(page, 'дээд дүн')               # no cash limit in the diagram
        page = self.client.post(reverse('market:checkout'), self.ADDRESS)
        self.assertContains(page, 'Төлбөрийн хэлбэрээ сонгоно уу.')

    def test_khoroo_is_required(self):
        page = self.client.post(reverse('market:checkout'), {**self.ADDRESS, 'khoroo': '', 'payment_method': 'transfer'})
        self.assertEqual(page.status_code, 200)
        self.assertFalse(self.p.store.sub_orders.exists())

    def test_cash_on_delivery_has_no_limit_or_shop_rule(self):
        page = self.client.post(reverse('market:checkout'), {**self.ADDRESS, 'payment_method': 'cod'})
        self.assertEqual(page.status_code, 302)
        self.assertTrue(self.store.sub_orders.exists())

    def test_seller_settings_have_no_cash_switch(self):
        self.client.logout()
        self.client.login(username='99110000', password=PASSWORD)
        self.assertNotContains(self.client.get(reverse('market:seller_shop')), 'name="accepts_cod"')

    def test_confirming_receipt_goes_straight_to_the_rating(self):
        from market.models import SubStatus
        self.client.post(reverse('market:checkout'), {**self.ADDRESS, 'payment_method': 'cod'})
        sub = self.store.sub_orders.get()
        sub.status = SubStatus.SHIPPED
        sub.save()
        order = sub.order
        page = self.client.get(reverse('market:order_detail', args=[order.order_number]))
        self.assertContains(page, 'Хүлээн авснаа баталгаажуулах')
        r = self.client.post(reverse('market:confirm_received', args=[order.order_number, sub.pk]))
        self.assertTrue(r['Location'].endswith('#review'))
        page = self.client.get(r['Location'].split('#')[0])
        self.assertContains(page, 'id="review"')
        self.assertContains(page, 'Бараагаа үнэлэх')


@override_settings(FOCUS_EXTRAS=False)
class CoreMyOrders(TestCase):
    """Миний захиалга: each order says what waits on it and offers that one step; the rating is the customer's own."""
    ADDRESS = CoreCartAndOrder.ADDRESS

    def setUp(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={'bank_name': 'Khan', 'bank_account': '5000', 'bank_holder': 'F'})
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=50)
        make_customer()
        self.client.login(username='99887766', password=PASSWORD)

    def order(self, method='cod'):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.client.post(reverse('market:checkout'), {**self.ADDRESS, 'payment_method': method})
        return self.store.sub_orders.order_by('-pk').first()

    def test_each_order_offers_its_one_step(self):
        from market.models import SubStatus
        self.order('transfer')                                   # waits for the payment
        shipped = self.order()
        shipped.status = SubStatus.SHIPPED
        shipped.save()
        page = self.client.get(reverse('market:orders'))
        self.assertContains(page, 'Төлбөр хүлээгдэж байна')
        self.assertContains(page, 'Хүлээн авахыг хүлээж байна')
        self.assertContains(page, 'Хүлээн авснаа баталгаажуулах')
        self.client.post(reverse('market:confirm_received', args=[shipped.order.order_number, shipped.pk]))
        page = self.client.get(reverse('market:orders'))
        self.assertContains(page, f'{shipped.order.order_number}/#review')
        self.assertContains(page, 'Бараа үнэлэх')

    def test_the_customer_confirms_receipt_with_no_seller_step(self):
        from market.models import SubStatus
        unpaid = self.order('transfer')
        page = self.client.get(reverse('market:order_detail', args=[unpaid.order.order_number]))
        self.assertNotContains(page, 'Хүлээн авснаа баталгаажуулах')        # pay first
        self.client.post(reverse('market:confirm_received', args=[unpaid.order.order_number, unpaid.pk]))
        unpaid.refresh_from_db()
        self.assertEqual(unpaid.status, SubStatus.PENDING)
        cod = self.order()                                                     # cash on delivery: straight to «received»
        page = self.client.get(reverse('market:order_detail', args=[cod.order.order_number]))
        self.assertContains(page, 'Хүлээн авахыг хүлээж байна')
        self.assertEqual([s[0] for s in page.context['steps']], ['Захиалсан', 'Хүлээн авсан'])
        r = self.client.post(reverse('market:confirm_received', args=[cod.order.order_number, cod.pk]))
        cod.refresh_from_db()
        self.assertEqual(cod.status, SubStatus.COMPLETED)
        self.assertTrue(r['Location'].endswith('#review'))
        self.assertIsNotNone(cod.delivery.delivered_at)
        page = self.client.get(reverse('market:order_detail', args=[cod.order.order_number]))
        self.assertContains(page, 'Үнэлгээ илгээх')
        self.assertContains(page, 'data-counter')

    def test_orders_come_ten_to_a_page(self):
        for _ in range(11):
            self.order()
        page = self.client.get(reverse('market:orders'))
        self.assertEqual(len(page.context['orders']), 10)
        self.assertContains(page, '?page=2')

    def test_no_star_is_chosen_for_the_customer(self):
        from market.models import SubStatus
        sub = self.order()
        sub.status = SubStatus.SHIPPED
        sub.save()
        self.client.post(reverse('market:confirm_received', args=[sub.order.order_number, sub.pk]))
        page = self.client.get(reverse('market:order_detail', args=[sub.order.order_number]))
        self.assertContains(page, '<input type="hidden" name="rating" value="">', html=False)
        self.assertContains(page, 'Эхлээд од сонгоно уу')
        r = self.client.post(reverse('market:review_create', args=[sub.order.order_number]), {'product_id': self.p.pk, 'rating': ''}, follow=True)
        self.assertContains(r, 'Үнэлгээ 1–5 хооронд байх ёстой.')


@override_settings(FOCUS_EXTRAS=False)
class CoreProductForm(TestCase):
    def setUp(self):
        from .factories import category
        self.store = make_store('99110000', 'Mine')
        self.cat = category('tops', 'Цамц')
        self.client.login(username='99110000', password=PASSWORD)

    def test_price_starts_at_one(self):
        page = self.client.get(reverse('market:seller_product_new'))
        self.assertContains(page, 'name="price" class="fld" min="1"')
        r = self.client.post(reverse('market:seller_product_new'), {'name': 'Cap', 'category': self.cat.pk, 'price': 0, 'stock': 3, 'status': 'active'})
        self.assertContains(r, 'Үнэ 1 ₮-өөс их байна.')
        self.assertFalse(self.store.products.exists())


@override_settings(FOCUS_EXTRAS=False)
class CoreAdminRound(TestCase):
    """Админ: one control per category row, the bin only where removing is allowed; a shop is closed only after a question."""

    def setUp(self):
        from .factories import category
        self.store = make_store('99110000', 'Mine')
        self.parent = category('clothes', 'Хувцас')
        self.full = category('tops', 'Цамц', parent=self.parent)
        self.empty = category('hats', 'Малгай', parent=self.parent)
        make_product(self.store, 'Hoodie', 20000, cat=self.full)
        get_user_model().objects.create_user('boss', password=PASSWORD, is_staff=True)
        self.client.login(username='boss', password=PASSWORD)

    def test_category_delete_and_reopen_are_extras(self):
        from market.models import Category, StoreStatus
        self.assertEqual(self.client.post(reverse('market:manage_category_delete', args=[self.empty.pk])).status_code, 404)
        self.assertTrue(Category.objects.filter(pk=self.empty.pk).exists())
        self.store.status = StoreStatus.BLOCKED
        self.store.save()
        home = self.client.get(reverse('market:manage'))
        self.assertNotContains(home, 'Дахин нээх')
        self.assertEqual(self.client.post(reverse('market:manage_store_status', args=[self.store.pk]), {'status': 'active'}).status_code, 404)
        self.store.refresh_from_db()
        self.assertEqual(self.store.status, StoreStatus.BLOCKED)

    def test_category_rows(self):
        page = self.client.get(reverse('market:manage_categories'))
        html = page.content.decode()
        self.assertNotIn('/delete/', html)                                         # the diagram says «нэмж, засах»: no delete button
        self.assertNotIn('name="emoji" maxlength', html)                          # no emoji box
        self.assertNotIn('/clothes ·', html)                                       # no slug noise
        self.assertIn('2 дэд ангилал · 1 бараа', html)
        self.assertIn(f'href="?edit={self.full.pk}"', html)

    def test_the_admin_signs_in_on_the_shops_own_page(self):
        self.client.logout()
        r = self.client.get(reverse('market:manage'))
        self.assertTrue(r['Location'].startswith(reverse('market:manage_login')))
        page = self.client.get(reverse('market:manage_login'))
        self.assertContains(page, 'Админ')
        self.assertContains(page, 'name="username"')
        bad = self.client.post(reverse('market:manage_login'), {'username': 'boss', 'password': 'nope'})
        self.assertContains(bad, 'Нэвтрэх нэр эсвэл нууц үг буруу байна.')
        ok = self.client.post(reverse('market:manage_login'), {'username': 'boss', 'password': PASSWORD})
        self.assertRedirects(ok, reverse('market:manage'))
        self.client.logout()
        make_customer()
        shopper = self.client.post(reverse('market:manage_login'), {'username': '99887766', 'password': PASSWORD})
        self.assertContains(shopper, 'Нэвтрэх нэр эсвэл нууц үг буруу байна.')   # not staff: no way in

    def test_closing_a_shop_asks_first(self):
        page = self.client.get(reverse('market:manage'))
        self.assertContains(page, '«Mine» дэлгүүрийг хаах уу?')
        self.assertEqual(page.context['shop_rows'][0]['store'].goods, 1)   # one shops table: goods, sales, state
        self.assertNotContains(page, 'Django admin')


@override_settings(FOCUS_EXTRAS=False)
class CoreShopStars(TestCase):
    """A shop's stars are the average of «Бараа үнэлэх» on its goods: shown on the shop page and the home shop card."""

    def test_shop_stars_come_from_the_goods_reviews(self):
        from market.models import Order, Review
        store = make_store('99110000', 'Mine')
        p = make_product(store, 'Hoodie', 20000, image_url='https://example.com/a.jpg')
        customer = make_customer()
        order = Order.objects.create(customer=customer, phone='99887766', address='x', total_amount=20000)
        Review.objects.create(product=p, customer=customer, order=order, rating=4, comment='')
        shop_page = self.client.get(reverse('market:catalog'), {'store': store.slug})
        self.assertContains(shop_page, '<b class="font-semibold">4.0</b>', html=False)
        self.assertContains(shop_page, '(1 үнэлгээ)')
        self.assertContains(self.client.get(reverse('market:home')), '>4.0</b> ·', html=False)


@override_settings(FOCUS_EXTRAS=False)
class CoreShopSettings(TestCase):
    """Дэлгүүр нээж тохируулах: name, contact and delivery terms only; tax and commission belong to the extras."""

    def test_settings_have_no_tax_or_commission(self):
        make_store('99110000', 'Mine')
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_shop'))
        self.assertContains(page, 'name="delivery_fee"')
        for extra in ('name="tin"', 'name="vat_payer"', 'Платформын шимтгэл',            # one delivery price per shop:
                      'name="free_delivery_over"', 'name="delivers_countryside"', 'name="countryside_fee"'):   # no zones, no thresholds
            self.assertNotContains(page, extra)
        self.assertContains(page, 'Үндсэн мэдээлэл')
        self.assertContains(page, '>Хүргэлт</h2>', html=False)
        self.assertContains(page, 'Худалдан авагчид ингэж харагдана')       # the live preview card

    def test_saving_the_settings(self):
        store = make_store('99110000', 'Mine')
        self.client.login(username='99110000', password=PASSWORD)
        r = self.client.post(reverse('market:seller_shop'), {'name': 'Mine 2', 'description': 'Цамц', 'phone': '99110000', 'delivery_fee': 3000})
        self.assertEqual(r.status_code, 302)
        store.refresh_from_db()
        self.assertEqual((store.name, store.delivery_fee), ('Mine 2', 3000))

    def test_one_delivery_price_everywhere(self):
        """An aimag address, a big order: the shop's one delivery price, no threshold, nobody blocked."""
        store = make_store('99110000', 'Mine', fee=6000, free_over=10000)   # a threshold set earlier is ignored
        p = make_product(store, 'Coat', 300000, stock=5)
        make_customer()
        self.client.logout()
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:cart_add', args=[p.pk]), {'quantity': 1})
        page = self.client.post(reverse('market:checkout'), {'phone': '99887766', 'region': 'Архангай', 'district': 'Цэцэрлэг',
                                                             'khoroo': '1-р баг', 'details': '5 тоот', 'payment_method': 'cod'})
        self.assertEqual(page.status_code, 302)
        sub = store.sub_orders.get()
        self.assertEqual(sub.delivery_fee, 6000)
        self.assertNotContains(self.client.get(reverse('market:product', args=[p.pk])), 'Орон нутаг')


@override_settings(FOCUS_EXTRAS=False)
class CoreProductPage(TestCase):
    """«Шууд авах», the delivery time and similar goods."""

    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        make_customer()

    def test_buy_now_goes_straight_to_the_order(self):
        self.client.login(username='99887766', password=PASSWORD)
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2, 'buy_now': '1'})
        self.assertRedirects(r, reverse('market:checkout'))
        self.assertContains(self.client.get(reverse('market:cart')), 'Hoodie')

    def test_a_refused_buy_now_stays_and_says_why(self):
        self.client.login(username='99887766', password=PASSWORD)
        self.p.stock = 0   # sold out since the page was opened (a larger number than the stock is only trimmed)
        self.p.save(update_fields=['stock'])
        back = reverse('market:product', args=[self.p.pk])
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1, 'buy_now': '1', 'next': back}, follow=True)
        self.assertEqual(r.redirect_chain[-1][0], back)
        self.assertTrue(list(r.context['messages']))

    def test_delivery_time_shows_only_when_the_shop_chose_one(self):
        url = reverse('market:product', args=[self.p.pk])
        self.assertNotContains(self.client.get(url), '24–48 цагт')
        self.client.login(username='99110000', password=PASSWORD)
        self.client.post(reverse('market:seller_shop'), {'name': 'Mine', 'delivery_fee': 3000, 'delivery_time': '2'})
        self.store.refresh_from_db()
        self.assertEqual(self.store.delivery_time, 2)
        self.client.logout()
        self.assertContains(self.client.get(url), '24–48 цагт')

    def test_similar_goods_are_offered(self):
        make_product(self.store, 'Sweater', 30000, stock=3)
        page = self.client.get(reverse('market:product', args=[self.p.pk]))
        self.assertContains(page, 'Төстэй бараа')
        self.assertContains(page, 'Sweater')


@override_settings(FOCUS_EXTRAS=False)
class CoreShopLogo(TestCase):
    """«Дэлгүүр нээж тохируулах»: the seller can give the shop a logo; buyers see it in place of the initial."""

    def setUp(self):
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        override = self.settings(MEDIA_ROOT=media.name)
        override.enable()
        self.addCleanup(override.disable)
        self.store = make_store('99110000', 'Mine')
        make_product(self.store)
        self.client.force_login(self.store.seller.user)

    def post(self, logo):
        return self.client.post(reverse('market:seller_shop'), {'name': 'Mine', 'delivery_fee': 5000, 'logo': logo})

    def test_an_uploaded_logo_is_saved_and_shown(self):
        image = io.BytesIO()
        Image.new('RGB', (64, 64), 'red').save(image, 'PNG')
        self.assertEqual(self.post(SimpleUploadedFile('logo.png', image.getvalue(), 'image/png')).status_code, 302)
        self.store.refresh_from_db()
        self.assertTrue(self.store.logo.name.startswith('stores/logo'))
        self.client.logout()
        self.assertContains(self.client.get(reverse('market:home')), self.store.logo.url)
        self.assertContains(self.client.get(self.store.get_absolute_url(), follow=True), self.store.logo.url)

    def test_a_file_that_is_not_a_picture_is_refused(self):
        response = self.post(SimpleUploadedFile('logo.png', b'<svg onload=alert(1)>', 'image/png'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('logo', response.context['form'].errors)
        self.store.refresh_from_db()
        self.assertFalse(self.store.logo)


class CoreShopFilterCount(TestCase):
    """The shop filter counts goods, not their reviews: a good rated twice is still one good."""

    def test_reviews_do_not_inflate_the_count(self):
        from market.models import Order, Review
        store = make_store('99110000', 'Mine')
        p = make_product(store, 'Hoodie', 20000, image_url='https://example.com/a.jpg')
        customer = make_customer()
        for rating in (4, 5):
            order = Order.objects.create(customer=customer, phone='99887766', address='x', total_amount=20000)
            Review.objects.create(product=p, customer=customer, order=order, rating=rating)
        options = self.client.get(reverse('market:catalog')).context['store_options']
        self.assertEqual([s.count for s in options], [1])


class CoreShopCatalogue(TestCase):
    """The named demo shops' goods (market/demo_data/real_shops.json): full names and a description on each."""

    def rows(self):
        data = Path(__file__).resolve().parents[1] / 'demo_data' / 'real_shops.json'
        return json.loads(data.read_text(encoding='utf-8'))

    def test_every_good_has_its_own_name_and_description(self):
        for shop in self.rows():
            names = [row[0] for row in shop['products']]
            self.assertEqual(len(names), len(set(names)), shop['slug'])
            for name, price, category, picture, description in shop['products']:
                self.assertTrue(name and description and price > 0 and picture.startswith('https://'), name)

    def test_loading_updates_goods_in_place_and_hides_the_rest(self):
        shop = next(s for s in self.rows() if s['slug'] == 'baranda')
        for slug in {row[2] for s in self.rows() for row in s['products']}:   # the command loads every shop of the list
            Category.objects.get_or_create(slug=slug, defaults={'name': slug})
        store = make_store('99110000', 'Baranda')
        Store.objects.filter(pk=store.pk).update(slug='baranda')
        old = [make_product(store, f'Old {i}', 1000) for i in range(len(shop['products']) + 1)]
        call_command('load_shop_catalogue', stdout=io.StringIO())
        active = store.products.filter(status='active')
        self.assertEqual(sorted(active.values_list('name', flat=True)), sorted(row[0] for row in shop['products']))
        self.assertTrue(all(p.description and p.image_url for p in active))
        self.assertEqual(store.products.count(), len(old))   # nothing is deleted
        self.assertEqual(store.products.filter(status='hidden').count(), 1)

    def test_each_shop_gets_a_few_arrivals_once_and_keeps_its_stock(self):
        from market.models import StockReceipt
        for slug in {row[2] for s in self.rows() for row in s['products']}:
            Category.objects.get_or_create(slug=slug, defaults={'name': slug})
        Store.objects.filter(pk=make_store('99110000', 'Baranda').pk).update(slug='baranda')   # the others open beside it
        call_command('load_shop_catalogue', stdout=io.StringIO())
        stock = dict(Product.objects.values_list('pk', 'stock'))
        made = StockReceipt.objects.count()
        self.assertTrue(made)
        for r in StockReceipt.objects.select_related('product'):
            self.assertEqual(r.stock_after, r.product.stock)
        call_command('load_shop_catalogue', stdout=io.StringIO())
        self.assertEqual(StockReceipt.objects.count(), made)
        self.assertEqual(dict(Product.objects.values_list('pk', 'stock')), stock)

    def test_old_orders_follow_their_goods(self):
        from market.models import Order
        from market.services import place_order
        for slug in {row[2] for s in self.rows() for row in s['products']}:
            Category.objects.get_or_create(slug=slug, defaults={'name': slug})
        row = next(s for s in self.rows() if s['slug'] == 'baranda')['products'][0]
        before, after = make_store('99110000', 'Old shop'), make_store('88001234', 'Baranda')
        Store.objects.filter(pk=after.pk).update(slug='baranda', delivery_fee=7000)
        good = make_product(before, row[0], 1000, stock=5, image_url=row[3])
        order = place_order(make_customer(), {good.pk: 2}, '99887766', 'x')
        Product.objects.filter(pk=good.pk).update(store=after)   # as seed_demo does when it rearranges the shops
        call_command('load_shop_catalogue', stdout=io.StringIO())
        order = Order.objects.get(pk=order.pk)
        sub = order.sub_orders.get()
        item = sub.items.get()
        self.assertEqual((sub.store_id, item.unit_price, item.name), (after.pk, row[1], row[0]))
        self.assertEqual((sub.sub_total, sub.delivery_fee, sub.payout), (2 * row[1], 7000, 2 * row[1] - sub.commission + 7000))
        self.assertEqual((order.total_amount, order.payment.amount), (2 * row[1] + 7000,) * 2)


@override_settings(FOCUS_EXTRAS=False)
class CoreAdminPage(TestCase):
    """What the admin reads before pressing a button, and what the counts mean."""

    def setUp(self):
        get_user_model().objects.create_superuser('boss', password=PASSWORD)
        self.client.login(username='boss', password=PASSWORD)
        self.store = make_store('99110000', 'Mine')

    def test_counts_are_the_goods_on_sale(self):
        cat = Category.objects.create(slug='c', name='Цүнх')
        make_product(self.store, 'Shown', 1000, cat=cat)
        make_product(self.store, 'Hidden', 1000, cat=cat, status='hidden')
        home = self.client.get(reverse('market:manage'))
        self.assertEqual([s.goods for s in home.context['stores']], [1])
        roots = self.client.get(reverse('market:manage_categories')).context['roots']
        self.assertEqual([(r.goods, r.direct_goods, r.removable) for r in roots], [(1, 2, False)])

    def test_confirming_money_and_closing_a_shop_ask_first(self):
        from market.services import place_order
        p = make_product(self.store, 'Hoodie', 20000, stock=5)
        place_order(make_customer(), {p.pk: 1}, '99887766', 'x', payment_method='transfer')
        page = self.client.get(reverse('market:manage')).content.decode()
        form = page[page.index('/confirm/'):][:400]
        self.assertIn('data-confirm=', form)
        self.assertIn('Буцаах боломжгүй', form)
        self.assertIn('Дахин нээх боломжгүй', page)


@override_settings(FOCUS_EXTRAS=False)
class CoreSellerStockOnEdit(TestCase):
    """A sale may happen while the seller has a good's form open."""

    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.good = make_product(self.store, 'Cap', 9000, stock=8)
        self.client.login(username='99110000', password=PASSWORD)
        self.url = reverse('market:seller_product_edit', args=[self.good.pk])

    def save(self, stock, shown, **kw):
        data = {'name': 'Cap', 'category': self.good.category_id, 'price': 9000, 'stock': stock, 'stock_shown': shown,
                'status': 'active', 'description': 'шинэ үг', **kw}
        return self.client.post(self.url, data)

    def sold_two(self):
        Product.objects.filter(pk=self.good.pk).update(stock=6, sold=2)

    def state(self):
        self.good.refresh_from_db()
        return self.good.stock, self.good.description

    def test_an_untouched_number_does_not_bring_sold_goods_back(self):
        self.assertContains(self.client.get(self.url), 'name="stock_shown" value="8"')
        self.sold_two()
        self.assertEqual(self.save(8, 8).status_code, 302)
        self.assertEqual(self.state(), (6, 'шинэ үг'))

    def test_the_same_after_another_field_was_wrong(self):
        self.sold_two()
        page = self.save(8, 8, price=0)
        self.assertContains(page, 'name="stock_shown" value="8"')   # still pairs with the 8 in the box
        self.save(8, 8)
        self.assertEqual(self.state()[0], 6)

    def test_a_new_number_over_a_changed_stock_is_asked_again(self):
        self.sold_two()
        page = self.save(10, 8)
        self.assertContains(page, 'Энэ хооронд үлдэгдэл 6 болсон')
        self.assertContains(page, 'name="stock_shown" value="6"')
        self.assertEqual(self.state()[0], 6)
        self.assertEqual(self.save(10, 6).status_code, 302)
        self.assertEqual(self.state()[0], 10)

    def test_the_seller_can_still_correct_the_stock(self):
        self.save(3, 8)
        self.assertEqual(self.state()[0], 3)


@override_settings(FOCUS_EXTRAS=False)
class CoreSellerOrderQueue(TestCase):
    def test_longest_waiting_first_with_the_buyer_and_the_days(self):
        from datetime import timedelta
        from django.utils import timezone
        from market.models import Order
        from market.services import place_order
        store = make_store('99110000', 'Mine')
        good = make_product(store, 'Cap', 9000, stock=8)
        buyer = make_customer(name='Сараа')
        new, old = [place_order(buyer, {good.pk: 1}, '99887766', 'x', payment_method='cod') for _ in range(2)]
        Order.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=5))
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_orders'))
        self.assertEqual([s.order_id for s in page.context['rows']], [old.pk, new.pk])
        for text in ('Сараа', '5 хоног хүлээж байна', 'Өнөөдрийн захиалга'):
            self.assertContains(page, text)
        self.assertEqual([s.order_id for s in self.client.get(reverse('market:seller_orders') + '?status=all').context['rows']], [new.pk, old.pk])
