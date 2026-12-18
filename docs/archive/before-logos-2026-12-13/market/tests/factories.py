from django.contrib.auth import get_user_model

from market.models import Category, Product, Store, StoreStatus
from market.services import register_customer, register_seller

User = get_user_model()
PASSWORD = 'test-pass-123'


def category(slug='tops', name='Цамц', parent=None):
    return Category.objects.get_or_create(slug=slug, defaults={'name': name, 'parent': parent})[0]


def make_store(phone='99110000', name='Shop', status=StoreStatus.ACTIVE, fee=5000, free_over=0, rate=None):
    seller = register_seller(phone, 'Эзэн', PASSWORD, name)
    store = seller.store
    store.status, store.delivery_fee, store.free_delivery_over, store.commission_rate = status, fee, free_over, rate
    store.save()
    return store


def make_product(store, name='Hoodie', price=10000, stock=10, cat=None, **kw):
    return Product.objects.create(store=store, category=cat or category(), name=name, price=price, stock=stock, **kw)


def make_customer(phone='99887766', name='Болд'):
    return register_customer(phone, name, PASSWORD)
