"""The wording of the site: every label a user reads is Mongolian and the diagram's own terms are used."""
import inspect
import re

from django.test import TestCase
from django.urls import reverse

from market import forms as market_forms
from market.models import PaymentMethod, PaymentStatus, StoreStatus, SubStatus

from .factories import PASSWORD, make_customer, make_product, make_store

CYRILLIC = re.compile('[А-Яа-яӨөҮү]')


class FormLabels(TestCase):
    def test_every_form_label_is_mongolian(self):
        for name, cls in inspect.getmembers(market_forms, inspect.isclass):
            if not issubclass(cls, market_forms.forms.BaseForm) or cls.__module__ != 'market.forms':
                continue
            for field_name, field in cls().fields.items():
                if field.label is None:
                    continue
                self.assertRegex(str(field.label), CYRILLIC, f'{name}.{field_name} has the label "{field.label}"')

    def test_status_names_are_mongolian(self):
        for choices in (StoreStatus, SubStatus, PaymentStatus, PaymentMethod):
            for value, label in choices.choices:
                self.assertRegex(str(label), CYRILLIC, f'{choices.__name__}.{value}')


class DiagramTerms(TestCase):
    """The pages carry the names of the use case diagram."""

    def setUp(self):
        self.store = make_store('99110000', 'Mine')
        self.p = make_product(self.store, 'Hoodie', 20000, stock=5)
        make_customer()

    def test_buyer_pages(self):
        self.client.login(username='99887766', password=PASSWORD)
        self.client.post(reverse('market:cart_add', args=[self.p.pk]), {'quantity': 1})
        self.assertContains(self.client.get(reverse('market:checkout')), 'Бараа захиалах')
        self.assertContains(self.client.get(reverse('market:product', args=[self.p.pk])), 'Үлдэгдэл')

    def test_seller_pages(self):
        self.client.login(username='99110000', password=PASSWORD)
        page = self.client.get(reverse('market:seller_products'))
        self.assertContains(page, 'Бараа орлого авах')
        self.assertContains(page, 'Үнэ шинэчлэх')
        self.assertContains(self.client.get(reverse('market:seller_product_new')), 'Төлөв')


class CategoryPages(TestCase):
    """Every category looks the same on the home page and the category page: an icon, the name, how many goods."""

    def setUp(self):
        from .factories import category
        self.store = make_store('99110000', 'Mine')
        self.cat = category('tops', 'Цамц')
        make_product(self.store, 'Hoodie', 20000, stock=5)

    def test_home_and_category_page_show_icon_name_and_count(self):
        for name in ('market:home', 'market:categories'):
            page = self.client.get(reverse(name))
            self.assertContains(page, 'cat-bubble')
            self.assertContains(page, 'бараа')

    def test_the_filter_lists_categories_with_their_icon(self):
        self.assertContains(self.client.get(reverse('market:catalog')), 'aria-hidden="true">')


class AssetVersions(TestCase):
    """Runs on an empty database on purpose: the home page must also work before any category exists."""

    def test_stylesheet_and_script_carry_a_version(self):
        page = self.client.get(reverse('market:home'))
        self.assertRegex(page.content.decode(), r'/static/market/css/focus\.css\?v=\d+')
        self.assertRegex(page.content.decode(), r'/static/market/js/focus\.js\?v=\d+')
