"""One test per use case of the use case diagram (docs/focus-usecase-diagram.png), so the code and the diagram can not drift apart."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from market.models import Category, Order, PaymentMethod, PaymentStatus, PlatformSettings, Product, StockReceipt, SubStatus
from market.services import (
    ServiceError, advance_sub_order, cancel_unpaid, confirm_transfer, delete_category, expire_unpaid, place_order, receive_stock,
    save_category, set_price, submit_review,
)

from .factories import PASSWORD, category, make_customer, make_product, make_store

ADDR = 'Улаанбаатар, Сүхбаатар, 1-р хороо, 12 тоот'


class GuestCases(TestCase):
    def setUp(self):
        self.store = make_store()
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)

    def test_search_and_browse(self):
        self.assertContains(self.client.get(reverse('market:catalog'), {'q': 'Hood'}), 'Hoodie')
        self.assertContains(self.client.get(reverse('market:product', args=[self.p.pk])), 'Hoodie')

    def test_guest_only_searches_and_registers(self):
        # the diagram gives a guest two things: search/browse and register; there is no guest order tracking
        home = self.client.get(reverse('market:home'))
        self.assertNotContains(home, 'Захиалга хянах')
        r = self.client.get('/track/')
        self.assertEqual(r.status_code, 302)
        self.assertNotIn('track', r['Location'])
        r2 = self.client.get('/track/', follow=True)
        self.assertIn('/login/', r2.redirect_chain[-1][0])

    def test_cart_needs_an_account(self):
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.assertIn('/login/', r['Location'])

    def test_register(self):
        r = self.client.post(reverse('market:register'), {'full_name': 'Болд', 'phone': '99112233', 'password': 'abcdef12'}, follow=True)
        self.assertTrue(r.context['user'].is_authenticated)


class CustomerCases(TestCase):
    def setUp(self):
        self.store = make_store(fee=5000)
        PlatformSettings.objects.update_or_create(pk=1, defaults={'bank_name': 'Khan', 'bank_account': '5000', 'bank_holder': 'F'})
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        self.customer = make_customer()
        self.client.login(username='99887766', password=PASSWORD)

    def test_cart_add_and_remove(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2})
        self.assertContains(self.client.get(reverse('market:cart')), 'Hoodie')
        self.client.post(reverse('market:cart_update', args=[self.p.pk]), {'quantity': 0})
        self.assertNotContains(self.client.get(reverse('market:cart')), 'Hoodie')

    def test_order_asks_for_address_and_payment(self):
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        page = self.client.get(reverse('market:checkout'))
        self.assertContains(page, 'Аймаг, хот')
        self.assertContains(page, 'Дансаар шилжүүлэх')
        r = self.client.post(reverse('market:checkout'), {
            'phone': '99887766', 'region': 'Улаанбаатар', 'district': 'Баянгол', 'khoroo': '3', 'details': '5 тоот', 'payment_method': 'transfer',
        })
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(r.status_code, 302)

    def test_cancel_an_order(self):
        o = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR)
        self.client.post(reverse('market:order_cancel', args=[o.order_number]))
        o.refresh_from_db()
        self.assertEqual(o.payment_status, PaymentStatus.FAILED)

    def test_confirm_receipt_then_rate(self):
        o = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR)
        confirm_transfer(o)
        sub = o.sub_orders.get()
        for _ in range(2):
            advance_sub_order(sub)
            sub.refresh_from_db()
        self.client.post(reverse('market:confirm_received', args=[o.order_number, sub.pk]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, SubStatus.COMPLETED)
        submit_review(self.customer, o, self.p.pk, 5, 'Сайн')
        self.assertEqual(self.p.reviews.count(), 1)

    def test_cannot_rate_before_receiving(self):
        o = place_order(self.customer, {self.p.pk: 1}, '99887766', ADDR)
        confirm_transfer(o)
        with self.assertRaises(ServiceError):
            submit_review(self.customer, o, self.p.pk, 5, '')


class SellerCases(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        self.client.login(username='99110000', password=PASSWORD)

    def test_open_and_configure_shop(self):
        base = {'name': 'Mine', 'description': '', 'phone': '', 'delivery_fee': 7000, 'free_delivery_over': 0, 'countryside_fee': 0}
        self.client.post(reverse('market:seller_shop'), base)
        self.store.refresh_from_db()
        self.assertEqual(self.store.delivery_fee, 7000)

    def test_add_edit_remove_goods(self):
        cat = category('tops', 'Цамц')
        r = self.client.post(reverse('market:seller_product_new'), {'name': 'Cap', 'category': cat.pk, 'price': 9000, 'stock': 3, 'status': 'active', 'description': ''})
        self.assertEqual(r.status_code, 302)
        cap = Product.objects.get(name='Cap')
        self.client.post(reverse('market:seller_product_edit', args=[cap.pk]), {'name': 'Cap 2', 'category': cat.pk, 'price': 9000, 'stock': 3, 'status': 'active', 'description': ''})
        cap.refresh_from_db()
        self.assertEqual(cap.name, 'Cap 2')
        self.client.post(reverse('market:seller_product_delete', args=[cap.pk]))
        self.assertFalse(Product.objects.filter(pk=cap.pk).exists())

    def test_update_price_from_the_list(self):
        self.client.post(reverse('market:seller_product_price', args=[self.p.pk]), {'price': '25000'})
        self.p.refresh_from_db()
        self.assertEqual(self.p.price, 25000)

    def test_price_change_does_not_touch_placed_orders(self):
        o = place_order(make_customer(), {self.p.pk: 1}, '99887766', ADDR)
        set_price(self.p, 99999)
        self.assertEqual(o.sub_orders.get().items.get().unit_price, 20000)

    def test_bad_prices_are_refused(self):
        for bad in ('0', '-5', 'abc', ''):
            self.client.post(reverse('market:seller_product_price', args=[self.p.pk]), {'price': bad})
        self.p.refresh_from_db()
        self.assertEqual(self.p.price, 20000)

    def test_receive_goods_adds_stock_and_writes_a_record(self):
        self.client.post(reverse('market:seller_product_restock', args=[self.p.pk]), {'add': '12', 'note': 'нийлүүлэгч А'})
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 17)
        r = StockReceipt.objects.get()
        self.assertEqual((r.quantity, r.stock_after, r.note), (12, 17, 'нийлүүлэгч А'))

    def test_receipt_history_page(self):
        receive_stock(self.p, 4, 'a')
        receive_stock(self.p, 6, 'b')
        page = self.client.get(reverse('market:seller_stock'))
        self.assertContains(page, '+4')
        self.assertContains(page, '+6')
        self.assertContains(page, 'нийт 2 удаа, 10 ш')

    def test_bad_receipt_amounts(self):
        for bad in (0, -3):
            with self.assertRaises(ServiceError):
                receive_stock(self.p, bad)
        with self.assertRaises(ServiceError):
            receive_stock(self.p, 10 ** 7)
        self.client.post(reverse('market:seller_product_restock', args=[self.p.pk]), {'add': 'x'})
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 5)
        self.assertFalse(StockReceipt.objects.exists())

    def test_cannot_touch_another_shops_goods(self):
        other = make_store('99110001', 'Other')
        q = make_product(other, 'Cap', 1000, stock=1)
        self.assertEqual(self.client.post(reverse('market:seller_product_price', args=[q.pk]), {'price': '5'}).status_code, 404)
        self.assertEqual(self.client.post(reverse('market:seller_product_restock', args=[q.pk]), {'add': '5'}).status_code, 404)

    def test_open_redirect_is_not_followed(self):
        r = self.client.post(reverse('market:seller_product_price', args=[self.p.pk]), {'price': '5000', 'next': 'https://evil.example/'})
        self.assertEqual(r['Location'], reverse('market:seller_products'))

    def test_products_page_has_the_forms(self):
        page = self.client.get(reverse('market:seller_products'))
        self.assertContains(page, reverse('market:seller_product_price', args=[self.p.pk]))
        self.assertContains(page, reverse('market:seller_product_restock', args=[self.p.pk]))


class AdminCases(TestCase):
    def setUp(self):
        get_user_model().objects.create_user('boss', password=PASSWORD, is_staff=True)
        self.client.login(username='boss', password=PASSWORD)

    def test_approve_and_close_a_shop(self):
        store = make_store(status='pending')
        self.client.post(reverse('market:manage_store_status', args=[store.pk]), {'status': 'active'})
        store.refresh_from_db()
        self.assertEqual(store.status, 'active')
        self.client.post(reverse('market:manage_store_status', args=[store.pk]), {'status': 'blocked'})
        store.refresh_from_db()
        self.assertEqual(store.status, 'blocked')

    def test_sales_statistics(self):
        self.assertContains(self.client.get(reverse('market:manage')), 'Нийт борлуулалт')

    def test_categories_page_and_link(self):
        category('tops', 'Цамц')
        self.assertContains(self.client.get(reverse('market:manage_categories')), 'Цамц')
        self.assertContains(self.client.get(reverse('market:manage')), reverse('market:manage_categories'))

    def test_add_edit_category(self):
        self.client.post(reverse('market:manage_category_save'), {'name': 'Гутал', 'emoji': '👟', 'sort': '3'})
        c = Category.objects.get(name='Гутал')
        self.assertEqual((c.emoji, c.sort, c.parent_id), ('👟', 3, None))
        self.client.post(reverse('market:manage_category_save'), {'pk': c.pk, 'name': 'Гутал, пүүз', 'emoji': '', 'sort': '1'})
        c.refresh_from_db()
        self.assertEqual((c.name, c.emoji), ('Гутал, пүүз', '📦'))

    def test_child_category_and_unique_slug(self):
        parent = save_category('Хувцас')
        a = save_category('Цамц', parent_id=parent.pk)
        b = save_category('Цамц', parent_id=parent.pk)
        self.assertEqual(a.parent, parent)
        self.assertNotEqual(a.slug, b.slug)

    def test_rules_of_the_tree(self):
        parent = save_category('Хувцас')
        child = save_category('Цамц', parent_id=parent.pk)
        with self.assertRaises(ServiceError):
            save_category('Дотор', parent_id=child.pk)               # only two levels
        with self.assertRaises(ServiceError):
            save_category('Хувцас', parent_id=parent.pk, category=parent)   # not inside itself
        with self.assertRaises(ServiceError):
            save_category('  ')
        make_product(make_store(), 'Hoodie', cat=parent)
        with self.assertRaises(ServiceError):
            save_category('Шинэ', parent_id=parent.pk)               # parent already holds goods

    def test_delete_rules(self):
        parent = save_category('Хувцас')
        child = save_category('Цамц', parent_id=parent.pk)
        with self.assertRaises(ServiceError):
            delete_category(parent)                                   # has a child
        make_product(make_store(), 'Hoodie', cat=child)
        with self.assertRaises(ServiceError):
            delete_category(child)                                    # has goods
        empty = save_category('Хоосон')
        r = self.client.post(reverse('market:manage_category_delete', args=[empty.pk]))
        if settings.FOCUS_EXTRAS:
            self.assertFalse(Category.objects.filter(pk=empty.pk).exists())
        else:                                                         # the diagram's admin only adds and edits categories
            self.assertEqual(r.status_code, 404)
            self.assertTrue(Category.objects.filter(pk=empty.pk).exists())

    def test_only_staff_may_edit_categories(self):
        self.client.logout()
        make_customer('99000003')
        self.client.login(username='99000003', password=PASSWORD)
        self.client.post(reverse('market:manage_category_save'), {'name': 'Хакер'})
        self.assertFalse(Category.objects.filter(name='Хакер').exists())
        self.assertNotEqual(self.client.get(reverse('market:manage_categories')).status_code, 200)


class SellerSeesOrders(TestCase):
    """14 · Захиалга харах (Борлуулагч): what to deliver and to whom, only for this shop and only once it is payable."""

    def setUp(self):
        self.mine, other = make_store('99110000', 'Mine'), make_store('99220000', 'Other')
        self.p = make_product(self.mine, 'Hoodie', 20000, stock=9)
        theirs = make_product(other, 'Cap', 9000, stock=9)
        buyer = make_customer()
        self.cash = place_order(buyer, {self.p.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.COD)
        self.unpaid = place_order(buyer, {self.p.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.TRANSFER)
        self.other = place_order(buyer, {theirs.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.COD)
        self.client.login(username='99110000', password=PASSWORD)

    def test_sees_the_address_and_goods_of_own_payable_orders(self):
        page = self.client.get(reverse('market:seller_orders'))
        self.assertContains(page, self.cash.order_number)
        self.assertContains(page, ADDR)
        self.assertContains(page, 'Hoodie')
        self.assertNotContains(page, self.unpaid.order_number)   # the money has not been seen yet
        self.assertNotContains(page, self.other.order_number)    # another shop's order


class TransferIsChecked(TestCase):
    """15 · Төлбөр баталгаажуулах (Admin): a transfer is paid only after the admin confirms it."""

    def setUp(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={'bank_name': 'Khan', 'bank_account': '5000', 'bank_holder': 'F'})
        self.p = make_product(make_store('99110000', 'Mine'), 'Hoodie', 20000, stock=5)
        self.order = place_order(make_customer(), {self.p.pk: 1}, '99887766', ADDR, payment_method=PaymentMethod.TRANSFER)
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:pay_report', args=[self.order.order_number]), {'note': 'Хаан 12:30'})
        get_user_model().objects.create_user('boss', password=PASSWORD, is_staff=True)

    def fresh(self):
        return Order.objects.get(pk=self.order.pk)

    def test_the_buyers_word_alone_does_not_pay(self):
        self.assertEqual(self.fresh().payment_status, PaymentStatus.PENDING)
        self.assertContains(self.client.get(reverse('market:orders')), 'Төлбөр шалгагдаж байна')
        detail = self.client.get(reverse('market:order_detail', args=[self.order.order_number]))
        self.assertNotContains(detail, f'href="{reverse("market:pay", args=[self.order.order_number])}"')

    def test_admin_sees_and_confirms_it(self):
        self.client.login(username='boss', password=PASSWORD)
        self.assertContains(self.client.get(reverse('market:manage')), self.order.order_number)
        self.client.post(reverse('market:manage_confirm_transfer', args=[self.order.pk]))
        self.assertEqual(self.fresh().payment_status, PaymentStatus.PAID)

    def test_only_staff_may_confirm(self):
        self.client.post(reverse('market:manage_confirm_transfer', args=[self.order.pk]))   # still the buyer
        self.assertEqual(self.fresh().payment_status, PaymentStatus.PENDING)

    def test_a_reported_transfer_does_not_expire(self):
        expire_unpaid(minutes=0, transfer_hours=0)
        self.assertEqual(self.fresh().payment_status, PaymentStatus.PENDING)
