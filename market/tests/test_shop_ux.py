from pathlib import Path
"""Shopping conveniences taken from good online shops: applied filters you can remove, a rating sort and breakdown, a way to the cart."""
from django.test import TestCase
from django.urls import reverse

from market.models import Review
from market.services import place_order

from .factories import PASSWORD, make_customer, make_product, make_store


class ListingUx(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mobi')
        self.cheap = make_product(self.store, 'Case', 5000, stock=5)
        self.pricey = make_product(self.store, 'Phone', 900000, stock=5)

    def test_applied_filters_are_listed_and_removable(self):
        page = self.client.get(reverse('market:catalog'), {'q': 'Phone', 'min': '1000', 'in_stock': '1', 'sort': 'new'})
        chips = dict((label, url) for label, url in page.context['chips'])
        self.assertIn('Хайлт: «Phone»', chips)
        self.assertIn('Зөвхөн нөөцтэй', chips)
        price = next(url for label, url in chips.items() if label.startswith('Үнэ'))
        self.assertNotIn('min=', price)  # removing the price leaves the other filters in place
        self.assertIn('q=Phone', price)
        self.assertNotIn('sort=', price)
        self.assertContains(page, 'Цэвэрлэх')

    def test_sort_orders_are_one_click_links_that_keep_the_filters(self):
        links = self.client.get(reverse('market:catalog'), {'q': 'Phone', 'page': '2', 'sort': 'new'}).context['sort_links']
        self.assertEqual([x['key'] for x in links], ['popular', 'new', 'price_asc', 'price_desc', 'rating'])
        self.assertEqual([x['key'] for x in links if x['on']], ['new'])
        for x in links:
            self.assertIn('q=Phone', x['url'])
            self.assertNotIn('page=', x['url'])

    def test_filter_keeps_the_category_and_clears_to_the_list(self):
        from .factories import category
        cat = category('phones', 'Утас')
        self.pricey.category = cat
        self.pricey.save()
        page = self.client.get(reverse('market:catalog'), {'category': 'phones', 'min': '1000'})
        html = page.content.decode()
        self.assertIn('name="category" value="phones"', html)  # choosing a shop or a price keeps the category
        self.assertIn(f'href="{reverse("market:catalog")}" class="text-xs font-semibold text-red-600', html)  # «Цэвэрлэх» goes back to the list
        self.assertNotIn(f'href="{reverse("market:home")}" class="press flex-1', html)

    def test_shops_of_the_filter_have_counts(self):
        other = make_store('99110002', 'Nova')
        make_product(other, 'Cap', 3000, stock=1)
        page = self.client.get(reverse('market:catalog'), {'q': 'Cap', 'page': '1'})
        shops = {s.name: s.count for s in page.context['store_options']}
        self.assertEqual(shops, {'Mobi': 0, 'Nova': 1})
        nova = next(s for s in page.context['store_options'] if s.name == 'Nova')
        self.assertEqual(nova.url, '?q=Cap&store=' + nova.slug)  # one click, the other filters kept, no page number
        self.assertEqual(page.context['in_stock_count'], 1)

    def test_clear_all_only_from_two_filters(self):
        one = self.client.get(reverse('market:catalog'), {'q': 'Phone'}).content.decode()
        two = self.client.get(reverse('market:catalog'), {'q': 'Phone', 'in_stock': '1'}).content.decode()
        marker = 'text-xs font-semibold text-red-600'
        self.assertNotIn(marker, one)  # the chip's own × does the same
        self.assertIn(marker, two)

    def test_choices_that_would_not_change_the_list_are_left_out(self):
        # one shop, everything in stock: neither the shop list nor "in stock only" would narrow anything
        page = self.client.get(reverse('market:catalog'))
        self.assertFalse(page.context['show_stores'])
        self.assertFalse(page.context['show_in_stock'])
        self.assertNotContains(page, 'Зөвхөн нөөцтэй')
        # a second shop and a sold-out item make both useful
        other = make_store('99110003', 'Nova')
        make_product(other, 'Cap', 3000, stock=0)
        page = self.client.get(reverse('market:catalog'))
        self.assertTrue(page.context['show_stores'])
        self.assertTrue(page.context['show_in_stock'])
        # a shop with nothing under the other filters is not offered
        page = self.client.get(reverse('market:catalog'), {'q': 'Case'})
        self.assertNotContains(page, '>Nova</span>')

    def test_one_result_needs_no_sort_or_price(self):
        page = self.client.get(reverse('market:catalog'), {'q': 'Case'})
        self.assertEqual(page.context['total'], 1)
        self.assertNotContains(page, 'aria-label="Эрэмбэ"')
        self.assertNotContains(page, 'Үнээр шүүх')
        page = self.client.get(reverse('market:catalog'))
        self.assertContains(page, 'aria-label="Эрэмбэ"')
        self.assertContains(page, 'Үнээр шүүх')

    def test_no_chips_without_filters(self):
        self.assertEqual(self.client.get(reverse('market:catalog')).context['chips'], [])

    def test_empty_result_offers_categories_and_a_way_back(self):
        page = self.client.get(reverse('market:catalog'), {'q': 'zzzzzz'})
        self.assertContains(page, 'Тохирох бараа олдсонгүй')
        self.assertContains(page, 'Шүүлтийг цэвэрлэх')

    def test_sort_by_rating_puts_rated_goods_first_and_unrated_last(self):
        customer = make_customer()
        order = place_order(customer, {self.pricey.pk: 1}, '99887766', 'Улаанбаатар, Сүхбаатар')
        Review.objects.create(product=self.pricey, customer=customer, order=order, rating=5)
        names = [p.name for p in self.client.get(reverse('market:catalog'), {'sort': 'rating'}).context['page']]
        self.assertEqual(names, ['Phone', 'Case'])


class ProductUx(TestCase):
    def setUp(self):
        self.store = make_store('99110000', 'Mobi')
        self.p = make_product(self.store, 'Phone', 900000, stock=5)
        self.customer = make_customer()

    def test_rating_breakdown(self):
        order = place_order(self.customer, {self.p.pk: 1}, '99887766', 'Улаанбаатар, Сүхбаатар')
        Review.objects.create(product=self.p, customer=self.customer, order=order, rating=4)
        page = self.client.get(reverse('market:product', args=[self.p.pk]))
        dist = {d['stars']: d for d in page.context['dist']}
        self.assertEqual([d['stars'] for d in page.context['dist']], [5, 4, 3, 2, 1])
        self.assertEqual((dist[4]['n'], dist[4]['pct'], dist[5]['n']), (1, 100, 0))
        self.assertContains(page, 'Үнэлгээний тархалт')

    def test_the_shop_card_shows_its_goods(self):
        page = self.client.get(reverse('market:product', args=[self.p.pk]))
        self.assertEqual(page.context['store_goods'], 1)
        self.assertContains(page, '1 бараа')

    def test_adding_to_the_cart_offers_the_cart(self):
        self.client.login(username='99887766', password=PASSWORD)
        r = self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1}, follow=True)
        self.assertContains(r, 'Сагс үзэх')


class PageLayouts(TestCase):
    """Home, categories and the two dashboards, laid out the way the big shops do it but only with the diagram's work."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from market.models import StoreStatus
        from .factories import category
        self.store = make_store('99110000', 'Mobi')
        self.cat = category('tops', 'Цамц')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=2)
        self.waiting = make_store('99110001', 'Шинэ дэлгүүр', status=StoreStatus.PENDING)
        get_user_model().objects.create_user('boss', password=PASSWORD, is_staff=True)

    def test_home_offers_a_guest_sign_up_and_a_customer_the_cart_and_orders(self):
        page = self.client.get(reverse('market:home'))
        self.assertContains(page, reverse('market:register'))
        self.assertContains(page, 'Бараа эсвэл дэлгүүр хайх')
        self.assertNotContains(page, 'Тавтай морил!')          # the old side panel repeated the header
        self.assertNotContains(page, 'бараа · олон дэлгүүр')   # no count that tells how small the market is
        make_customer()
        self.client.login(username='99887766', password=PASSWORD)
        page = self.client.get(reverse('market:home'))
        self.assertContains(page, 'data-menu')                 # the account menu of the header
        self.assertContains(page, 'Миний захиалга')
        self.assertContains(page, 'Гарах')
        self.assertNotContains(page, f'href="{reverse("market:register")}"')  # signed in: no "Бүртгүүлэх"
        for extra in ('?tab=', 'Өндөр үнэлгээтэй'):  # not in the use case diagram
            self.assertNotContains(page, extra)

    def test_home_lists_only_approved_shops_with_the_check(self):
        make_product(self.waiting, 'Хүлээгдэж буй', 1000)
        page = self.client.get(reverse('market:home'))
        self.assertContains(page, 'Онцлох дэлгүүрүүд')
        self.assertContains(page, 'Нэгдсэн захиалга')
        self.assertContains(page, 'Сагсанд нэмэх')
        self.assertContains(page, 'Дэлгүүрээр зочлох')
        self.assertContains(page, self.store.get_absolute_url())
        self.assertNotContains(page, 'Шинэ дэлгүүр')          # a pending shop is not shown
        html = page.content.decode()
        # the order of the page: categories, then the shops (all their cards), then the new goods
        self.assertLess(html.index('id="shops"'), html.rindex('Дэлгүүрээр зочлох'))
        self.assertLess(html.rindex('Дэлгүүрээр зочлох'), html.index('id="new"'))

    def test_new_goods_link_gets_its_own_heading(self):
        page = self.client.get(reverse('market:catalog'), {'sort': 'new'})
        self.assertContains(page, '<title>Шинэ бараа')
        self.assertContains(page, '>Шинэ бараа</h1>', html=False)
        self.assertContains(self.client.get(reverse('market:catalog')), '>Бүх бараа</h1>', html=False)

    def test_pager_shows_numbered_buttons_that_keep_the_filters(self):
        for i in range(45):                                     # 46 goods = 3 pages of 20
            make_product(self.store, f'Extra {i}', 1000 + i)
        page = self.client.get(reverse('market:catalog'), {'sort': 'new', 'page': 2})
        self.assertContains(page, 'aria-current="page">2</span>', html=False)
        self.assertContains(page, '?sort=new&amp;page=1')       # "Өмнөх" and "1" keep the sort
        self.assertContains(page, '?sort=new&amp;page=3')
        self.assertContains(page, 'Өмнөх')
        self.assertContains(page, 'Дараах')
        self.assertNotContains(page, '2 / 3')                   # the old plain "2 / 3" text is gone

    def test_cart_counter_appears_only_with_goods_in_the_cart(self):
        make_customer()
        self.client.login(username='99887766', password=PASSWORD)
        self.assertNotContains(self.client.get(reverse('market:home')), 'data-cart-count')
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2})
        self.assertContains(self.client.get(reverse('market:home')), 'data-cart-count')

    def test_shop_page_has_no_duplicate_shop_chip(self):
        page = self.client.get(reverse('market:catalog'), {'store': self.store.slug})
        self.assertEqual(page.context['chips'], [])
        self.assertContains(page, 'aria-label="Байршил"')               # the way back is the path above the header
        self.assertContains(page, 'Дэлгүүрийн бараа')                    # the name is not repeated as the list title
        self.assertNotContains(page, 'Дагах')                            # no follow / share: not in the diagram
        self.assertContains(page, 'Үнэлгээ алга')                        # stars come only from «Бараа үнэлэх»

    def test_suggestions_keep_shops_and_goods_apart(self):
        from market.services import suggestions
        for i in range(8):
            make_product(self.store, f'Mobi case {i}', 1000)
        kinds = [it['kind'] for it in suggestions('Mobi')]
        self.assertEqual(kinds[0], 'store')
        self.assertEqual(kinds.count('product'), 6)            # the shop does not push a good out

    def test_category_page_shows_one_category_at_a_time(self):
        from .factories import category
        parent = category('clothes', 'Хувцас')
        self.cat.parent = parent
        self.cat.save()
        category('hats', 'Малгай', parent=parent)
        page = self.client.get(reverse('market:categories'))
        self.assertEqual(page.context['chosen']['slug'], 'clothes')  # the first one by default
        subs = [(s['name'], s['count']) for s in page.context['subs']]
        self.assertEqual(subs, [('Цамц', 1)])  # an empty sub-category is left out: it would lead nowhere
        self.assertContains(page, '?c=clothes')
        self.assertNotContains(page, 'Hoodie')  # no product cards: few things on one screen
        unknown = self.client.get(reverse('market:categories'), {'c': 'nope'})
        self.assertEqual(unknown.context['chosen']['slug'], 'clothes')

    def test_admin_sees_waiting_shops_first_and_no_commission(self):
        from django.test import override_settings
        self.client.login(username='boss', password=PASSWORD)
        with override_settings(FOCUS_EXTRAS=False):
            page = self.client.get(reverse('market:manage'))
        names = [s.name for s in page.context['stores']]
        self.assertEqual(names[0], 'Шинэ дэлгүүр')
        self.assertContains(page, 'Баталгаажуулах дэлгүүр')

    def test_seller_dashboard_figures(self):
        from django.test import override_settings
        self.client.login(username='99110000', password=PASSWORD)
        with override_settings(FOCUS_EXTRAS=False):
            page = self.client.get(reverse('market:seller'))
        self.assertEqual((page.context['product_count'], page.context['low_count']), (1, 1))
        for text in ('Миний дэлгүүр', 'Үлдэгдэл бага', 'Бараа орлого авах'):
            self.assertContains(page, text)
        for extra in ('Дэлгүүрийн үнэлгээ', 'Сүүлийн захиалга'):  # not in the use case diagram
            self.assertNotContains(page, extra)

    def test_the_category_menu_leaves_out_empty_categories(self):
        from market.models import StoreStatus
        from .factories import category
        clothes = category('m-clothes', 'Хувцас')
        tops = category('m-tops', 'Цамц', parent=clothes)
        category('m-gloves', 'Бээлий', parent=clothes)                 # no goods
        category('m-food', 'Хүнс')                                     # no goods at all
        store = make_store('95551111', 'Menu shop', status=StoreStatus.ACTIVE)
        make_product(store, 'Hoodie', 20000, cat=tops)
        page = self.client.get(reverse('market:catalog'))
        menu = {c.name: [k.name for k in c.shown] for c in page.context['menu_categories']}
        self.assertEqual(menu.get('Хувцас'), ['Цамц'])
        self.assertNotIn('Хүнс', menu)

    def test_a_new_shop_sees_its_first_steps_not_an_empty_stock_list(self):
        from django.test import override_settings
        from market.models import Store, StoreStatus
        from market.services import register_seller
        register_seller('95550000', 'Шинэ', PASSWORD, 'Шинэ дэлгүүр')
        self.client.login(username='95550000', password=PASSWORD)
        with override_settings(FOCUS_EXTRAS=False):
            page = self.client.get(reverse('market:seller'))
        self.assertContains(page, 'Эхлэх алхмууд')
        self.assertEqual([s[2] for s in page.context['setup']], [True, False, False, False])
        self.assertNotContains(page, 'хангалттай үлдэгдэлтэй')                # there are no goods to speak of yet
        self.assertContains(page, 'Админ шалгаж баталгаажуулмагц')          # not public yet, and why
        Store.objects.filter(seller__user__username='95550000').update(status=StoreStatus.ACTIVE, description='x', phone='99112233')
        store = Store.objects.get(seller__user__username='95550000')
        make_product(store, 'Cap', 9000, stock=50)
        with override_settings(FOCUS_EXTRAS=False):
            page = self.client.get(reverse('market:seller'))
        self.assertIsNone(page.context['setup'])                                 # all done: the steps go away
        self.assertContains(page, 'Бүх 1 бараа хангалттай үлдэгдэлтэй.')

    def test_seller_dashboard_shows_each_figure_once_and_receives_in_one_click(self):
        from django.test import override_settings
        self.client.login(username='99110000', password=PASSWORD)
        with override_settings(FOCUS_EXTRAS=False):
            page = self.client.get(reverse('market:seller'))
            listing = self.client.get(reverse('market:seller_products'))
        html = page.content.decode()
        self.assertNotIn('aria-label="Борлуулагчийн үйлдэл"', html)   # no cards that only repeat the menu
        self.assertEqual(html.count('>Үлдэгдэл бага</span>'), 1)      # the figure is shown once
        low = page.context['low_stock'][0]
        self.assertIn(f'#restock-{low.pk}"', html)                  # «Орлого авах» lands on the open window
        self.assertContains(listing, f'data-open="restock-{low.pk}"')
        self.assertNotContains(listing, '>Төлөв</th>')              # the same «Зарагдаж байна» on every row said nothing


class AuthPages(TestCase):
    """Нэвтрэх, Бүртгүүлэх, Дэлгүүр нээх: one standard (examples, the eye button, red messages) and a clear next step."""

    def test_the_three_forms_share_examples_and_the_eye_button(self):
        for name, examples in (('login', ['9911 2233']), ('register', ['Болд', '9911 2233']),
                               ('seller_register', ['Болд', '9911 2233', 'Urban Style'])):
            page = self.client.get(reverse(f'market:{name}'))
            self.assertContains(page, 'data-pw-toggle')
            self.assertContains(page, 'data-validate')
            for ex in examples:
                self.assertContains(page, f'placeholder="{ex}"')

    def test_register_page_leads_a_seller_to_the_shop_form(self):
        page = self.client.get(reverse('market:register'))
        self.assertContains(page, 'Борлуулагч уу?')
        self.assertContains(page, f'href="{reverse("market:seller_register")}"')

    def test_wrong_phone_and_short_password_come_back_in_red(self):
        page = self.client.post(reverse('market:seller_register'),
                                {'full_name': 'Ану', 'phone': '9911', 'password': 'abc', 'store_name': 'Glow'})
        self.assertContains(page, '8 оронтой утасны дугаар оруулна уу.')
        self.assertContains(page, 'Нууц үг хамгийн багадаа 6 тэмдэгт байна.')

    def test_opening_a_shop_goes_to_the_seller_home_and_says_it_waits_for_the_admin(self):
        page = self.client.post(reverse('market:seller_register'),
                                {'full_name': 'Ану', 'phone': '99445566', 'password': PASSWORD, 'store_name': 'Glow'}, follow=True)
        self.assertRedirects(page, reverse('market:seller'))
        self.assertContains(page, 'Админ баталгаажуулсны дараа')
        self.assertContains(page, 'Дэлгүүр админы баталгаа хүлээж байна')


class ListingBudget(TestCase):
    """Бараа хайж үзэх: the first screen stays within its control budget (≤ 63)."""

    def setUp(self):
        self.store = make_store('99110000', 'Mobi')
        self.other = make_store('99110001', 'Nova')
        self.p = make_product(self.store, 'Hoodie', 20000)
        make_product(self.other, 'Cap', 9000)

    def test_a_card_links_to_its_good_once(self):
        page = self.client.get(reverse('market:catalog')).content.decode()
        self.assertEqual(page.count(f'href="{self.p.get_absolute_url()}"'), 1)

    def test_the_shops_fold_away_until_one_is_chosen(self):
        page = self.client.get(reverse('market:catalog')).content.decode()
        self.assertIn('<details  class="group/f py-4">', page)
        page = self.client.get(reverse('market:catalog'), {'store': self.store.slug}).content.decode()
        self.assertIn('<details open class="group/f py-4">', page)


class ProductPageRound(TestCase):
    """Барааны хуудас: the seller by the name, the stock by the quantity, the cart rule told to a guest."""

    def setUp(self):
        self.store = make_store('99110000', 'Mobi')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=2)

    def test_seller_and_stock_sit_where_they_are_used(self):
        page = self.client.get(reverse('market:product', args=[self.p.pk]))
        self.assertContains(page, f'href="{self.store.get_absolute_url()}"')
        self.assertContains(page, 'Үлдэгдэл: 2 ш · цөөхөн')
        self.assertContains(page, 'aria-label="Тоог нэмэх"')
        self.assertContains(page, 'Сагс бүртгэлтэй хэрэглэгчид ажиллана')

    def test_a_customer_is_not_told_to_sign_in(self):
        make_customer()
        self.client.login(username='99887766', password=PASSWORD)
        self.assertNotContains(self.client.get(reverse('market:product', args=[self.p.pk])), 'Сагс бүртгэлтэй хэрэглэгчид ажиллана')


class CartCheckoutRound(TestCase):
    """Сагс → Бараа захиалах: one link per line, no accidental removal, the line total, a reachable next step, checks before sending."""

    def setUp(self):
        self.store = make_store('99110000', 'Mobi')
        self.p = make_product(self.store, 'Earbuds', 189000, stock=5)
        make_customer()
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 2})

    def test_cart_lines(self):
        page = self.client.get(reverse('market:cart'))
        html = page.content.decode()
        self.assertEqual(html.count(f'href="{self.p.get_absolute_url()}"'), 1)
        self.assertContains(page, '378,000')                          # 2 × 189,000
        self.assertEqual(html.count('href="/checkout/"'), 2)           # the summary button and the phone bar
        self.client.post(reverse('market:cart_update', args=[self.p.pk]), {'quantity': 1})
        self.assertContains(self.client.get(reverse('market:cart')), 'disabled class="press rounded-lg p-1.5 disabled:opacity-40"')

    def test_checkout_is_checked_in_the_browser_first(self):
        page = self.client.get(reverse('market:checkout'))
        self.assertContains(page, 'data-validate')
        self.assertContains(page, 'data-radio-required="Төлбөрийн хэлбэрээ сонгоно уу."')
        self.assertContains(page, 'aria-label="Захиалгын алхам"')
        self.assertContains(page, 'grid-cols-[minmax(0,1fr)]')      # the column never grows past a phone screen


class ShopCards(TestCase):
    """Онцлох дэлгүүрүүд: compact cards, three photos and "+N", one link per card; the text never undoes .truncate."""

    def setUp(self):
        self.store = make_store('99110000', 'Mobi')
        for i in range(5):
            make_product(self.store, f'Phone {i}', 1000 + i, image_url=f'https://example.com/{i}.jpg', sold=10 - i)

    def test_three_photos_and_the_rest_as_a_number(self):
        page = self.client.get(reverse('market:home'))
        self.assertContains(page, '+2')                                   # 5 goods, 3 shown
        html = page.content.decode()
        shops = html[html.index('id="shops"'):html.index('id="new"')]
        self.assertEqual(shops.count(f'href="{self.store.get_absolute_url()}"'), 1)    # one link covers the card
        self.assertContains(page, 'Зочлох')

    def test_paragraph_wrapping_rule_is_the_longhand(self):
        from django.contrib.staticfiles import finders
        css = Path(finders.find('market/css/focus.css')).read_text()
        self.assertNotIn('text-wrap:pretty', css.replace(' ', ''))
        self.assertIn('text-wrap-style:pretty', css.replace(' ', ''))
