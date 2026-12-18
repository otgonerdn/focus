"""Puts the goods listed in market/demo_data/real_shops.json into the demo shops.

    python manage.py load_shop_catalogue

Demo data only: prices and picture links were taken from the shops' public sites (NewTech: stock photos); names and descriptions
are our own wording and the pictures stay where they are.
A good that is already there is updated in place (orders and reviews stay); the shop's other goods are hidden, not deleted.
Demo history follows the goods: an old order moves to the shop that sells the good now, at today's name and price.
"""
import json
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from market.models import (Category, Delivery, Income, Order, OrderItem, Payment, Payout, Product, ProductStatus, Review, StockReceipt,
                           Store, StoreStatus, SubOrder)
from market.services import commission_of, delivery_for, receive_stock, register_seller

DATA = Path(__file__).resolve().parents[2] / 'demo_data' / 'real_shops.json'
COMMENTS = ('Хурдан хүргэсэн.', 'Чанар сайтай байна.', 'Зурагтайгаа адилхан ирсэн.', 'Баглаа боодол сайн байсан.')
STOCK = (12, 8, 20, 15, 6, 25, 10, 14)
ARRIVALS = ((8, 5, 'Нийлүүлэгчээс'), (6, 29, 'Шинэ цуваа'), (4, 53, 'Нөөц нөхөв'))   # pieces, hours ago, note


class Command(BaseCommand):
    help = 'Demo goods of the named shops'

    @transaction.atomic
    def handle(self, *args, **opts):
        for shop in json.loads(DATA.read_text(encoding='utf-8')):
            store = Store.objects.filter(slug=shop['slug']).first() or self.open_shop(shop)
            if store is None:
                continue
            goods = shop['products']
            old = list(store.products.order_by('-sold', 'pk'))
            # the same good keeps its row: known by its picture first, then by its name; the rest take the places that are left
            same = {}
            for key, column in (('image_url', 3), ('name', 0)):
                for i, row in enumerate(goods):
                    hit = i not in same and next((p for p in old if getattr(p, key) == row[column] and p not in same.values()), None)
                    if hit:
                        same[i] = hit
            free = [p for p in old if p not in same.values()]
            for i, (name, price, cat, picture, text) in enumerate(goods):
                p = same.get(i) or (free.pop(0) if free else Product(store=store, stock=STOCK[i % len(STOCK)], sold=(len(goods) - i) * 9))
                renamed = bool(p.pk) and p.name != name
                p.name, p.price, p.category, p.image, p.image_url = name, price, Category.objects.get(slug=cat), '', picture
                p.description, p.status = text, ProductStatus.ACTIVE
                p.save()
                if renamed:   # demo history only: the old orders and reviews follow what the row now is
                    OrderItem.objects.filter(product=p).update(name=name)
                    for review in Review.objects.filter(product=p).exclude(comment=''):
                        Review.objects.filter(pk=review.pk).update(comment=COMMENTS[review.pk % len(COMMENTS)])
            Product.objects.filter(pk__in=[p.pk for p in free]).update(status=ProductStatus.HIDDEN)
            self.stdout.write(f'{store.name}: {len(goods)} goods')
        self.align_history()
        self.demo_arrivals()

    def demo_arrivals(self):
        """A few goods arrivals per shop. The stock stays as it is: the arrived pieces are part of it."""
        slugs = [shop['slug'] for shop in json.loads(DATA.read_text(encoding='utf-8'))]
        for store in Store.objects.filter(slug__in=slugs):
            if StockReceipt.objects.filter(store=store).exists():
                continue
            goods = store.products.filter(status=ProductStatus.ACTIVE, stock__gte=8).order_by('-sold', 'pk')[:3]
            for good, (qty, hours, note) in zip(goods, ARRIVALS):
                Product.objects.filter(pk=good.pk).update(stock=F('stock') - qty)
                receipt = receive_stock(good, qty, note)
                StockReceipt.objects.filter(pk=receipt.pk).update(created_at=timezone.now() - timedelta(hours=hours))

    def align_history(self):
        """Goods move between demo shops and get new prices after their orders were made: make the orders agree again."""
        changed = set()
        for item in OrderItem.objects.exclude(product=None).select_related('product').order_by('pk'):
            good, sub = item.product, SubOrder.objects.get(pk=item.sub_order_id)
            if sub.store_id == good.store_id and item.unit_price == good.price and item.name == good.name:
                continue
            changed.add(sub.order_id)
            item.name, item.unit_price = good.name, good.price
            if sub.store_id != good.store_id:
                target = SubOrder.objects.filter(order_id=sub.order_id, store_id=good.store_id).first()
                if target is None and not sub.items.exclude(product__store_id=good.store_id).exists():
                    sub.store_id = good.store_id   # everything in it went to the same shop
                    sub.save(update_fields=['store'])
                    target = sub
                elif target is None:
                    target = SubOrder.objects.create(order_id=sub.order_id, store_id=good.store_id, sub_total=0, status=sub.status)
                    parcel = Delivery.objects.filter(sub_order=sub).first()
                    if parcel:
                        parcel.pk, parcel.sub_order = None, target
                        parcel.save()
                item.sub_order = target
            item.save(update_fields=['name', 'unit_price', 'sub_order'])
        for order in Order.objects.filter(pk__in=changed):
            self.recount(order)
        if changed:
            self.stdout.write(f'Demo history: {len(changed)} orders brought up to date')

    def recount(self, order):
        """The sums of an order whose lines changed, and the money rows written from them."""
        total = 0
        for sub in order.sub_orders.select_related('store'):
            goods = sum(i.line_total for i in sub.items.all())
            if not goods:   # its lines moved to another shop's parcel
                Income.objects.filter(sub_order=sub).delete()
                sub.delete()
                continue
            sub.sub_total, sub.delivery_fee = goods, delivery_for(sub.store, goods, order.zone)
            sub.commission = commission_of(goods, sub.store.rate)
            sub.payout = goods - sub.commission + sub.delivery_fee
            sub.save(update_fields=['sub_total', 'delivery_fee', 'commission', 'payout'])
            Delivery.objects.filter(sub_order=sub).update(fee=sub.delivery_fee)
            Income.objects.filter(sub_order=sub).update(store=sub.store, amount=sub.amount_due, commission=sub.commission)
            for row in Payout.objects.filter(sub_order=sub):
                row.store, row.amount = sub.store, sub.payout if row.kind == Payout.SALE else -sub.commission
                row.save(update_fields=['store', 'amount'])
            total += sub.amount_due
        order.total_amount = total
        order.save(update_fields=['total_amount'])
        Payment.objects.filter(order=order).update(amount=total)

    def open_shop(self, shop):
        """A shop of the list that the demo does not have yet, with the same demo password as the other sellers."""
        new, neighbour = shop.get('new'), Store.objects.select_related('seller__user').first()
        if not new or not neighbour:
            return None
        seller = register_seller(new['phone'], new['owner'], 'x-temporary-1A', new['name'])
        seller.user.password = neighbour.seller.user.password
        seller.user.save(update_fields=['password'])
        store = seller.store
        store.status, store.slug, store.description = StoreStatus.ACTIVE, shop['slug'], new['description']
        store.delivery_fee, store.delivery_time = new['fee'], 2
        if (settings.MEDIA_ROOT / 'stores' / f"{shop['slug']}.png").exists():
            store.logo = f"stores/{shop['slug']}.png"
        store.save()
        return store
