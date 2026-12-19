"""Business rules of the marketplace, kept out of the views so they can be tested on their own.

Everything that touches money or stock runs inside a transaction with the product rows locked, so two
customers can never buy the last item at the same time and a half-finished order is never left behind.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.db.models import Avg, Count, F, Q, Sum
from django.utils import timezone

from .locations import CAPITAL, ZONE_CITY, ZONE_COUNTRY, ZONE_LABELS, is_region, zone_of
from .models import (
    LIVE_STATUSES, NEXT_STATUS, Cart, CartItem, Category, Customer, Delivery, Expense, Income, LoginAttempt, Order,
    OrderItem, OrderSource, Payment, PaymentMethod, PaymentStatus, PlatformSettings, Payout, Product, ProductStatus,
    Report, Review, Seller, Settlement, StockReceipt, Store, StoreStatus, SubOrder, SubStatus, latin_slug,
)

User = get_user_model()


class ServiceError(Exception):
    """A rule was broken; the message is safe to show to the user."""


# ---------------------------------------------------------------- phone & accounts


def normalize_phone(raw: str) -> str:
    digits = ''.join(c for c in (raw or '') if c.isdigit())
    return digits[3:] if len(digits) == 11 and digits.startswith('976') else digits


def is_valid_phone(raw: str) -> bool:
    p = normalize_phone(raw)
    return len(p) == 8 and p.isdigit()


def format_phone(raw: str) -> str:
    p = normalize_phone(raw)
    return f'{p[:4]} {p[4:]}' if len(p) == 8 else raw


LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60


def check_login_rate_limit(key: str) -> None:
    """Raises if `key` (a phone number or admin username) has just failed to log in too many times."""
    if cache.get(f'login-fail:{key}', 0) >= LOGIN_MAX_ATTEMPTS:
        raise ServiceError('Нэвтрэх оролдлого хэт олон удаа амжилтгүй боллоо. 15 минутын дараа дахин оролдоно уу.')


def record_login_failure(key: str) -> None:
    try:
        cache.incr(f'login-fail:{key}')
    except ValueError:
        cache.set(f'login-fail:{key}', 1, LOGIN_LOCKOUT_SECONDS)
    LoginAttempt.objects.create(identifier=key, success=False)


def record_login_success(key: str) -> None:
    cache.delete(f'login-fail:{key}')
    LoginAttempt.objects.create(identifier=key, success=True)


def recent_login_attempts(key: str, limit: int = 5) -> list[LoginAttempt]:
    """A customer's own last sign-in tries, newest first, for the profile page's history table (Lab 10)."""
    return list(LoginAttempt.objects.filter(identifier=key)[:limit])


@transaction.atomic
def register_customer(phone: str, full_name: str, password: str) -> Customer:
    phone = normalize_phone(phone)
    if not is_valid_phone(phone):
        raise ServiceError('8 оронтой утасны дугаар оруулна уу')
    if User.objects.filter(username=phone).exists():
        raise ServiceError('Энэ дугаараар бүртгэл үүссэн байна. Нэвтэрнэ үү.')
    user = User.objects.create_user(username=phone, password=password, first_name=full_name.strip()[:150])
    return Customer.objects.create(user=user, phone=phone, full_name=full_name.strip())


@transaction.atomic
def register_seller(phone: str, full_name: str, password: str, store_name: str) -> Seller:
    """A seller account starts with its shop; the shop stays hidden until the admin approves it."""
    phone = normalize_phone(phone)
    if not is_valid_phone(phone):
        raise ServiceError('8 оронтой утасны дугаар оруулна уу')
    if User.objects.filter(username=phone).exists():
        raise ServiceError('Энэ дугаараар бүртгэл үүссэн байна. Нэвтэрч байгаад дэлгүүрээ нээнэ үү.')
    user = User.objects.create_user(username=phone, password=password, first_name=full_name.strip()[:150])
    seller = Seller.objects.create(user=user, phone=phone, full_name=full_name.strip())
    Store.objects.create(seller=seller, name=store_name.strip(), phone=phone)
    return seller


@transaction.atomic
def open_store_for(user, store_name: str) -> Seller:
    """A signed-in customer opens a shop with the same login."""
    if hasattr(user, 'seller'):
        raise ServiceError('Таны дэлгүүр аль хэдийн нээгдсэн байна.')
    phone = normalize_phone(user.username)
    seller = Seller.objects.create(user=user, phone=phone, full_name=user.first_name or phone)
    Store.objects.create(seller=seller, name=store_name.strip(), phone=phone)
    return seller


# ---------------------------------------------------------------- catalogue


SORTS = {
    'popular': ('-sold', 'Эрэлттэй'),
    'new': ('-created_at', 'Шинэ'),
    'price_asc': ('price', 'Хямд нь эхэндээ'),
    'price_desc': ('-price', 'Үнэтэй нь эхэндээ'),
    'rating': (F('avg_rating').desc(nulls_last=True), 'Үнэлгээ өндөр'),
}


def market_products():
    """Goods that are on the market: listed by the seller, in stock or not, from an active shop."""
    return (
        Product.objects.filter(status=ProductStatus.ACTIVE, store__status=StoreStatus.ACTIVE)
        .select_related('store', 'category', 'category__parent')
        .annotate(avg_rating=Avg('reviews__rating'), n_reviews=Count('reviews'))
    )


def _int(value) -> int | None:
    try:
        n = int(str(value).replace(',', '').strip())
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def filter_products(qs, params) -> 'tuple[object, dict]':
    """Search, category, shop and price filters from a query string; returns the queryset and what was applied."""
    q = (params.get('q') or '').strip()
    applied = {'q': q, 'category': '', 'store': '', 'min': '', 'max': '', 'sort': 'popular', 'in_stock': False, 'free': False}
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(store__name__icontains=q) | Q(category__name__icontains=q))
    cat = (params.get('category') or '').strip()
    if cat:
        node = Category.objects.filter(slug=cat).first()
        if node:
            ids = [node.pk, *node.children.values_list('pk', flat=True)]
            qs = qs.filter(category_id__in=ids)
            applied['category'] = cat
    store = (params.get('store') or '').strip()
    if store:
        qs = qs.filter(store__slug=store)
        applied['store'] = store
    lo, hi = _int(params.get('min')), _int(params.get('max'))
    if lo is not None:
        qs = qs.filter(price__gte=lo)
        applied['min'] = lo
    if hi is not None:
        qs = qs.filter(price__lte=hi)
        applied['max'] = hi
    if params.get('in_stock') in ('1', 'on', 'true'):
        qs = qs.filter(stock__gt=0)
        applied['in_stock'] = True
    if params.get('free') in ('1', 'on', 'true'):
        qs = qs.filter(store__free_delivery_over__gt=0)
        applied['free'] = True
    sort = params.get('sort') if params.get('sort') in SORTS else 'popular'
    applied['sort'] = sort
    return qs.order_by(SORTS[sort][0], '-id'), applied


def suggestions(text: str, limit: int = 6) -> list[dict]:
    text = (text or '').strip()
    if not text:
        return []
    out: list[dict] = []
    for s in Store.objects.filter(status=StoreStatus.ACTIVE, name__icontains=text)[:3]:
        out.append({'kind': 'store', 'label': s.name, 'url': s.get_absolute_url()})
    # the shops (at most 3) and the goods (at most `limit`) are shown as two groups, so neither crowds the other out
    for p in market_products().filter(name__icontains=text).order_by('-sold')[:limit]:
        out.append({'kind': 'product', 'label': p.name, 'url': p.get_absolute_url()})
    return out


def picks_for(seed_products, count: int = 10):
    """"Picked for you": popular goods of the categories the customer saved, then other popular goods."""
    seed_ids = [p.pk for p in seed_products]
    cats = {p.category_id for p in seed_products}
    base = market_products().filter(stock__gt=0).exclude(pk__in=seed_ids)
    near = list(base.filter(category_id__in=cats).order_by('-sold')[:count]) if cats else []
    if len(near) < count:
        more = base.exclude(pk__in=[p.pk for p in near]).order_by('-sold')[: count - len(near)]
        near.extend(more)
    return near


def recommendations(product: Product, count: int = 4):
    """Popular goods of the same category first, then other popular goods."""
    base = market_products().filter(stock__gt=0).exclude(pk=product.pk)
    near = list(base.filter(category=product.category).order_by('-sold')[:count])
    if len(near) < count:
        more = base.exclude(pk__in=[p.pk for p in near]).order_by('-sold')[: count - len(near)]
        near.extend(more)
    return near


# ---------------------------------------------------------------- cart


@dataclass
class Line:
    product: Product
    quantity: int

    @property
    def total(self) -> int:
        return self.product.price * self.quantity


@dataclass
class ShopGroup:
    store: Store
    lines: list[Line] = field(default_factory=list)

    @property
    def goods(self) -> int:
        return sum(line.total for line in self.lines)

    @property
    def delivery(self) -> int:
        return delivery_for(self.store, self.goods)

    @property
    def to_free(self) -> int:
        return to_free_delivery(self.store, self.goods)

    @property
    def total(self) -> int:
        return self.goods + self.delivery

    def delivery_in(self, zone: str) -> int:
        return delivery_for(self.store, self.goods, zone)


def zone_summary(groups: 'list[ShopGroup]', zone: str) -> dict:
    """Totals of a cart for one delivery zone, and the shops that do not deliver there."""
    # the diagram's mode: every shop delivers everywhere at its one price (zones and thresholds are extras)
    blocked = [g.store.name for g in groups if zone == ZONE_COUNTRY and not g.store.delivers_countryside] if _extras() else []
    goods = sum(g.goods for g in groups)
    delivery = sum(g.delivery_in(zone) for g in groups)
    return {'zone': zone, 'label': ZONE_LABELS[zone], 'goods': goods, 'delivery': delivery, 'total': goods + delivery, 'blocked': blocked}


def delivery_for(store: Store, goods: int, zone: str = ZONE_CITY) -> int:
    """What one shop charges to deliver `goods` to a zone.

    Inside the city it is free once the shop's threshold is reached (0 means never free). Sending to an aimag costs the
    shop a bus or cargo fee, so the free-delivery threshold does not apply there.
    """
    if not _extras():
        return store.delivery_fee   # the diagram's mode: one delivery price per shop
    if zone == ZONE_COUNTRY:
        return store.countryside_fee
    over = store.free_delivery_over
    return 0 if over > 0 and goods >= over else store.delivery_fee


def to_free_delivery(store: Store, goods: int) -> int:
    if not _extras():
        return 0
    over = store.free_delivery_over
    return over - goods if over > 0 and goods < over else 0


def commission_of(amount: int, percent) -> int:
    """Platform share, whole tugrik, percent clamped to 0..100."""
    p = min(Decimal(100), max(Decimal(0), Decimal(str(percent))))
    return int((Decimal(amount) * p / Decimal(100)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


class CartService:
    """One cart API for guests (session) and signed-in customers (database)."""

    SESSION_KEY = 'focus_cart'

    def __init__(self, request):
        self.request = request
        self.customer = getattr(request.user, 'customer', None) if request.user.is_authenticated else None

    # -- raw storage
    def _raw(self) -> dict[int, int]:
        if self.customer:
            cart = Cart.objects.filter(customer=self.customer).first()
            if not cart:
                return {}
            return {i.product_id: i.quantity for i in cart.items.all()}
        data = self.request.session.get(self.SESSION_KEY, {})
        return {int(k): int(v) for k, v in data.items()}

    def _save(self, data: dict[int, int]) -> None:
        data = {k: v for k, v in data.items() if v > 0}
        if self.customer:
            cart, _ = Cart.objects.get_or_create(customer=self.customer)
            cart.items.exclude(product_id__in=data.keys()).delete()
            for pid, qty in data.items():
                CartItem.objects.update_or_create(cart=cart, product_id=pid, defaults={'quantity': qty})
            cart.save()
        else:
            self.request.session[self.SESSION_KEY] = {str(k): v for k, v in data.items()}
            self.request.session.modified = True

    # -- operations
    def add(self, product_id: int, qty: int = 1) -> None:
        product = market_products().filter(pk=product_id).first()
        if not product:
            raise ServiceError('Энэ бараа одоогоор худалдаанд байхгүй байна.')
        if product.stock <= 0:
            raise ServiceError('Үлдэгдэл дууссан байна.')
        data = self._raw()
        data[product.pk] = min(product.stock, data.get(product.pk, 0) + max(1, qty))
        self._save(data)

    def set_quantity(self, product_id: int, qty: int) -> None:
        data = self._raw()
        if product_id not in data:
            return
        product = Product.objects.filter(pk=product_id).first()
        cap = product.stock if product else 0
        data[product_id] = max(0, min(qty, cap))
        self._save(data)

    def remove(self, product_id: int) -> None:
        data = self._raw()
        data.pop(product_id, None)
        self._save(data)

    def clear(self) -> None:
        self._save({})

    def merge_session_into_db(self) -> None:
        """Called right after sign-in: guest items join the customer's saved cart."""
        if not self.customer:
            return
        guest = {int(k): int(v) for k, v in self.request.session.pop(self.SESSION_KEY, {}).items()}
        if not guest:
            return
        data = self._raw()
        for pid, qty in guest.items():
            data[pid] = data.get(pid, 0) + qty
        self._save(data)

    # -- read
    def lines(self) -> list[Line]:
        """Only what can really be bought: product on sale, shop active, quantity clamped to stock."""
        raw = self._raw()
        if not raw:
            return []
        products = {p.pk: p for p in market_products().filter(pk__in=raw.keys())}
        out = []
        for pid, want in raw.items():
            p = products.get(pid)
            if not p or p.stock <= 0:
                continue
            qty = min(want, p.stock)
            if qty > 0:
                out.append(Line(p, qty))
        return out

    def groups(self) -> list[ShopGroup]:
        by_store: dict[int, ShopGroup] = {}
        for line in self.lines():
            g = by_store.setdefault(line.product.store_id, ShopGroup(line.product.store))
            g.lines.append(line)
        return sorted(by_store.values(), key=lambda g: g.store.name)

    def count(self) -> int:
        return sum(line.quantity for line in self.lines())

    def totals(self) -> dict:
        groups = self.groups()
        goods = sum(g.goods for g in groups)
        delivery = sum(g.delivery for g in groups)
        return {'goods': goods, 'delivery': delivery, 'total': goods + delivery, 'shops': len(groups)}


# ---------------------------------------------------------------- checkout & payment
#
# Low-cost payment model for Mongolian social sellers (no payment-gateway contract needed):
#   * transfer: the buyer sends one bank transfer to the platform account with the order number as the note;
#               the admin confirms it. The platform holds the money (escrow-lite) and pays the shop after the
#               buyer confirmed receipt (see Payout / Settlement).
#   * cod:      cash on delivery. The shop keeps the cash and owes the platform its commission.
#   * qpay:     demo gateway, only while DEMO_PAYMENTS is on; a real gateway would call mark_paid() the same way.

DEMO_PAYMENTS = getattr(settings, 'DEMO_PAYMENTS', True)
COD_MAX_AMOUNT = getattr(settings, 'COD_MAX_AMOUNT', 500_000)
TRANSFER_HOLD_HOURS = getattr(settings, 'TRANSFER_HOLD_HOURS', 24)


def _extras() -> bool:
    return getattr(settings, 'FOCUS_EXTRAS', False)


def demo_gateway_on() -> bool:
    """The QPay demo is an optional feature: it is off in the core site, which pays by transfer or cash."""
    return DEMO_PAYMENTS and getattr(settings, 'FOCUS_EXTRAS', False)


def payment_options(groups: list[ShopGroup]) -> list[dict]:
    """The ways this cart can be paid for, each with whether it is available and, if not, why."""
    total = sum(g.total for g in groups)
    platform = PlatformSettings.load()
    options = [{
        'value': PaymentMethod.TRANSFER, 'label': 'Дансаар шилжүүлэх',
        'hint': ('Платформын дансанд нэг удаа шилжүүлнэ. Бараагаа хүлээн авсны дараа л борлуулагчид мөнгө очно.' if getattr(settings, 'FOCUS_EXTRAS', False)
                 else 'Платформын дансанд нэг удаа шилжүүлнэ.'),
        'enabled': platform.accepts_transfer, 'reason': '' if platform.accepts_transfer else 'Платформын данс тохируулагдаагүй байна.',
    }]
    # the use case diagram only says "Төлбөр сонгох": the cash limit and the shops' own cash setting are extras
    refusing = [g.store.name for g in groups if not g.store.accepts_cod] if _extras() else []
    cod_reason = ''
    if refusing:
        cod_reason = f'Бэлнээр төлөхийг зөвшөөрдөггүй дэлгүүр: {", ".join(refusing)}'
    elif _extras() and total > COD_MAX_AMOUNT:
        cod_reason = f'Бэлнээр төлөх дээд дүн {COD_MAX_AMOUNT:,} ₮.'
    options.append({
        'value': PaymentMethod.COD, 'label': 'Хүргэлтээр бэлнээр', 'hint': 'Бараагаа хүлээн авахдаа хүргэгчид бэлнээр төлнө.',
        'enabled': not cod_reason, 'reason': cod_reason,
    })
    if demo_gateway_on():
        options.append({'value': PaymentMethod.QPAY, 'label': 'QPay (демо)', 'hint': 'Туршилтын горим: бодит мөнгө шилжихгүй.', 'enabled': True, 'reason': ''})
    return options


@transaction.atomic
def place_order(customer: Customer | None, groups_by_product: dict[int, int], phone: str, address: str, note: str = '',
                payment_method: str = PaymentMethod.TRANSFER, region: str = CAPITAL,
                source: str = OrderSource.WEB, buyer_name: str = '') -> Order:
    """Turns the wanted quantities into an order: stock is reserved, the order is split per shop.

    `groups_by_product` maps product id to quantity. Rows are locked so the stock check and the decrement
    cannot interleave with another buyer. A chat order has no account behind it (`customer` is None), the
    buyer is only known by name and phone and reaches the order through its private link.
    """
    phone = normalize_phone(phone)
    if not is_valid_phone(phone):
        raise ServiceError('Утасны дугаар 8 оронтой байх ёстой.')
    if not address.strip():
        raise ServiceError('Хүргэлтийн хаягаа оруулна уу.')
    if not groups_by_product:
        raise ServiceError('Сагс хоосон байна.')
    if payment_method not in PaymentMethod.values:
        raise ServiceError('Төлбөрийн хэлбэрээ зөв сонгоно уу.')
    region = (region or CAPITAL).strip()
    if not is_region(region):
        raise ServiceError('Аймаг, хотоо жагсаалтаас сонгоно уу.')
    zone = zone_of(region)
    if payment_method == PaymentMethod.QPAY and not demo_gateway_on():
        raise ServiceError('QPay одоогоор холбогдоогүй байна.')

    products = {
        p.pk: p
        for p in Product.objects.select_for_update().select_related('store').filter(pk__in=groups_by_product.keys())
    }
    per_store: dict[int, list[tuple[Product, int]]] = {}
    for pid, qty in groups_by_product.items():
        p = products.get(pid)
        if not p or p.status != ProductStatus.ACTIVE or p.store.status != StoreStatus.ACTIVE:
            raise ServiceError('Сагсан дахь зарим бараа худалдаанаас хасагдсан байна.')
        if qty < 1 or qty > p.stock:
            raise ServiceError(f'«{p.name}» барааны үлдэгдэл хүрэлцэхгүй байна (үлдсэн: {p.stock}).')
        per_store.setdefault(p.store_id, []).append((p, qty))
    if zone == ZONE_COUNTRY and _extras():
        far = [rows[0][0].store.name for rows in per_store.values() if not rows[0][0].store.delivers_countryside]
        if far:
            raise ServiceError(f'Орон нутаг руу хүргэдэггүй дэлгүүр байна: {", ".join(far)}')
    if payment_method == PaymentMethod.COD:
        refusing = [rows[0][0].store.name for rows in per_store.values() if not rows[0][0].store.accepts_cod] if _extras() else []
        if refusing:
            raise ServiceError(f'Бэлнээр төлөхийг зөвшөөрдөггүй дэлгүүр байна: {", ".join(refusing)}')

    order = Order.objects.create(
        customer=customer, phone=phone, address=address.strip()[:300], note=note.strip()[:240], payment_method=payment_method,
        region=region, zone=zone, source=source, buyer_name=(buyer_name or '').strip()[:120],
    )
    total = 0
    for store_id, rows in per_store.items():
        store = rows[0][0].store
        goods = sum(p.price * q for p, q in rows)
        fee = delivery_for(store, goods, zone)
        commission = commission_of(goods, store.rate)
        sub = SubOrder.objects.create(
            order=order, store=store, sub_total=goods, delivery_fee=fee, commission=commission,
            payout=goods - commission + fee,
        )
        Delivery.objects.create(sub_order=sub, phone=phone, address=order.address, note=order.note, fee=fee)
        for p, q in rows:
            OrderItem.objects.create(sub_order=sub, product=p, name=p.name, quantity=q, unit_price=p.price)
            p.stock -= q
            p.save(update_fields=['stock', 'updated_at'])
        total += goods + fee
    if payment_method == PaymentMethod.COD and _extras() and total > COD_MAX_AMOUNT:
        raise ServiceError(f'Бэлнээр төлөх дээд дүн {COD_MAX_AMOUNT:,} ₮. Дансаар шилжүүлнэ үү.')  # rolls the whole order back
    order.total_amount = total
    if payment_method == PaymentMethod.COD:
        order.payment_status = PaymentStatus.COD
    order.save(update_fields=['total_amount', 'payment_status'])
    Payment.objects.create(order=order, amount=total, method=payment_method)
    return order


def place_chat_order(store: Store, lines: list[tuple[int, int]], buyer_name: str, phone: str, region: str, address: str,
                     note: str = '', payment_method: str = PaymentMethod.TRANSFER) -> Order:
    """A seller records an order that arrived in a chat (Facebook, Instagram, a call).

    Stock is reserved and the platform's escrow applies exactly as for a web order, so the buyer pays through
    the private link of the order and the shop is paid after the buyer confirms receipt.
    """
    if not (buyer_name or '').strip():
        raise ServiceError('Худалдан авагчийн нэрийг оруулна уу.')
    if payment_method == PaymentMethod.QPAY:
        raise ServiceError('Чатаар ирсэн захиалгыг дансаар шилжүүлэх эсвэл бэлнээр төлнө.')
    wanted: dict[int, int] = {}
    for pid, qty in lines:
        if qty:
            wanted[pid] = wanted.get(pid, 0) + qty
    if not wanted:
        raise ServiceError('Дор хаяж нэг бараа сонгоно уу.')
    own = set(Product.objects.filter(store=store, pk__in=wanted.keys()).values_list('pk', flat=True))
    if own != set(wanted):
        raise ServiceError('Зөвхөн өөрийн дэлгүүрийн барааг сонгоно.')
    return place_order(
        None, wanted, phone, address, note, payment_method=payment_method, region=region,
        source=OrderSource.CHAT, buyer_name=buyer_name,
    )


@transaction.atomic
def report_transfer(order: Order, note: str = '') -> Payment:
    """The buyer says the transfer is made; the admin still has to see it in the bank statement."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_method != PaymentMethod.TRANSFER or order.payment_status != PaymentStatus.PENDING:
        raise ServiceError('Энэ захиалгад шилжүүлгийн мэдэгдэл өгөх боломжгүй.')
    payment = order.payment
    payment.reported_at = timezone.now()
    payment.payer_note = (note or '').strip()[:100]
    payment.save(update_fields=['reported_at', 'payer_note'])
    return payment


def confirm_transfer(order: Order) -> Order:
    """Admin: the money is on the platform account."""
    if order.payment_method != PaymentMethod.TRANSFER:
        raise ServiceError('Энэ захиалга дансаар шилжүүлэх хэлбэртэй биш байна.')
    return mark_paid(order, reference='TRANSFER')


@transaction.atomic
def mark_paid(order: Order, reference: str = '') -> Order:
    """Idempotent: a repeated payment callback changes nothing."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_status == PaymentStatus.PAID:
        return order
    if order.payment_status == PaymentStatus.FAILED:
        raise ServiceError('Энэ захиалга цуцлагдсан тул төлбөр хүлээн авах боломжгүй.')
    if order.payment_method == PaymentMethod.COD:
        raise ServiceError('Бэлэн мөнгөний захиалга хүргэлтээр төлөгдөнө, урьдчилж баталгаажуулахгүй.')
    now = timezone.now()
    order.payment_status = PaymentStatus.PAID
    order.save(update_fields=['payment_status'])
    Payment.objects.filter(order=order).update(status=PaymentStatus.PAID, paid_at=now, reference=reference[:60])
    for sub in order.sub_orders.select_related('store').prefetch_related('items'):
        _book_sale(order, sub)
    return order


def _book_sale(order: Order, sub: SubOrder) -> None:
    """Counts the goods as sold and writes the shop's income row (once per sub-order)."""
    for item in sub.items.all():
        if item.product_id:
            Product.objects.filter(pk=item.product_id).update(sold=F('sold') + item.quantity)
    Income.objects.update_or_create(
        sub_order=sub,
        defaults={
            'store': sub.store, 'source': Income.SALE, 'amount': sub.sub_total + sub.delivery_fee,
            'commission': sub.commission, 'date': timezone.localdate(), 'note': f'Захиалга {order.order_number}',
        },
    )


@transaction.atomic
def cancel_unpaid(order: Order, reason: str = '') -> Order:
    """Unpaid orders give their stock back; a paid order can not be cancelled this way.

    A cash-on-delivery order can be cancelled until the shop starts packing it.
    """
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_status == PaymentStatus.PAID:
        raise ServiceError('Төлөгдсөн захиалгыг цуцлах боломжгүй.')
    if order.payment_status == PaymentStatus.FAILED:
        return order
    if order.payment_status == PaymentStatus.COD and order.sub_orders.exclude(status=SubStatus.PENDING).exists():
        raise ServiceError('Баглаж эхэлсэн захиалгыг цуцлах боломжгүй.')
    for item in OrderItem.objects.filter(sub_order__order=order).exclude(product=None):
        Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)
    order.payment_status = PaymentStatus.FAILED
    order.cancel_reason = reason
    order.save(update_fields=['payment_status', 'cancel_reason'])
    Payment.objects.filter(order=order).update(status=PaymentStatus.FAILED)
    order.sub_orders.update(status=SubStatus.CANCELLED)
    return order


def expire_unpaid(minutes: int = 30, transfer_hours: int | None = None) -> int:
    """Releases the stock of orders nobody paid: `minutes` for a gateway, `transfer_hours` for a bank transfer.
    A transfer the buyer has reported waits for the admin and never expires on its own."""
    transfer_hours = TRANSFER_HOLD_HOURS if transfer_hours is None else transfer_hours
    now = timezone.now()
    n = 0
    for order in Order.objects.filter(payment_status=PaymentStatus.PENDING).exclude(payment__reported_at__isnull=False):
        hold = timedelta(hours=transfer_hours) if order.payment_method == PaymentMethod.TRANSFER else timedelta(minutes=minutes)
        if now - order.created_at > hold:
            cancel_unpaid(order)
            n += 1
    return n


# ---------------------------------------------------------------- fulfilment


@transaction.atomic
def advance_sub_order(sub: SubOrder, to: str | None = None) -> SubOrder:
    sub = SubOrder.objects.select_for_update().select_related('order').get(pk=sub.pk)
    if sub.order.payment_status not in LIVE_STATUSES:
        raise ServiceError('Төлбөр төлөгдөөгүй захиалгыг боловсруулах боломжгүй.')
    nxt = NEXT_STATUS.get(sub.status)
    if nxt is None:
        raise ServiceError('Энэ захиалгын төлөв цаашид өөрчлөгдөхгүй.')
    if to and to != nxt:
        raise ServiceError('Төлөвийг дарааллын дагуу өөрчилнө үү.')
    sub.status = nxt
    sub.save(update_fields=['status'])
    now = timezone.now()
    if nxt == SubStatus.SHIPPED:
        Delivery.objects.filter(sub_order=sub).update(shipped_at=now)
    elif nxt == SubStatus.COMPLETED:
        Delivery.objects.filter(sub_order=sub).update(delivered_at=now)
        _release(sub)
    return sub


def receivable(sub: SubOrder) -> bool:
    """May the customer confirm this parcel as received?

    With the extras the shop ships it first. In the diagram's mode there is no seller step between ordering and
    «Хүлээн авсныг баталгаажуулах»: once the order is paid (or is cash on delivery) the customer confirms it.
    """
    if sub.order.payment_status not in LIVE_STATUSES:
        return False
    if _extras():
        return sub.status == SubStatus.SHIPPED
    return sub.status in (SubStatus.PENDING, SubStatus.PACKED, SubStatus.SHIPPED)


@transaction.atomic
def receive_sub_order(sub: SubOrder) -> SubOrder:
    """«Хүлээн авсныг баталгаажуулах»: the parcel becomes «Хүлээн авсан» and its goods can be rated."""
    sub = SubOrder.objects.select_for_update().select_related('order').get(pk=sub.pk)
    if not receivable(sub):
        raise ServiceError('Энэ захиалгыг одоо хүлээн авсан гэж тэмдэглэх боломжгүй.')
    if _extras():
        return advance_sub_order(sub)
    now = timezone.now()
    sub.status = SubStatus.COMPLETED
    sub.save(update_fields=['status'])
    Delivery.objects.filter(sub_order=sub, shipped_at__isnull=True).update(shipped_at=now)
    Delivery.objects.filter(sub_order=sub).update(delivered_at=now)
    _release(sub)
    return sub


def _release(sub: SubOrder) -> None:
    """The parcel arrived: money moves from "held" to "owed".

    Transfer / gateway orders: the platform holds the money, so the shop is now owed its payout.
    Cash on delivery: the shop already has the cash, so it owes the commission and the sale is booked now.
    """
    order = Order.objects.select_for_update().get(pk=sub.order_id)
    if order.payment_method == PaymentMethod.COD:
        sub = SubOrder.objects.select_related('store').prefetch_related('items').get(pk=sub.pk)
        _book_sale(order, sub)
        Payout.objects.get_or_create(sub_order=sub, defaults={'store': sub.store, 'kind': Payout.COD, 'amount': -sub.commission})
        if not order.sub_orders.exclude(status__in=[SubStatus.COMPLETED, SubStatus.CANCELLED]).exists():
            order.payment_status = PaymentStatus.PAID
            order.save(update_fields=['payment_status'])
            Payment.objects.filter(order=order).update(status=PaymentStatus.PAID, paid_at=timezone.now(), reference='COD')
    else:
        Payout.objects.get_or_create(sub_order=sub, defaults={'store': sub.store, 'kind': Payout.SALE, 'amount': sub.payout})


# ---------------------------------------------------------------- settlements (platform <-> shop)


def unsettled(store: Store | None = None):
    qs = Payout.objects.filter(settlement__isnull=True)
    return qs.filter(store=store) if store else qs


def held_for(store: Store) -> int:
    """Payouts of paid orders that have not been delivered yet: the platform holds it until the buyer confirms."""
    agg = SubOrder.objects.filter(
        store=store, order__payment_status=PaymentStatus.PAID, order__payment_method__in=[PaymentMethod.TRANSFER, PaymentMethod.QPAY],
    ).exclude(status__in=[SubStatus.COMPLETED, SubStatus.CANCELLED]).aggregate(t=Sum('payout'))
    return agg['t'] or 0


def store_balances() -> list[dict]:
    """Every shop with something unsettled: balance > 0 the platform owes it, < 0 the shop owes the platform."""
    rows = []
    for r in unsettled().values('store', 'store__name').annotate(balance=Sum('amount'), n=Count('id')).order_by('store__name'):
        rows.append({'store_id': r['store'], 'name': r['store__name'], 'balance': r['balance'], 'count': r['n']})
    return rows


@transaction.atomic
def settle_store(store: Store, reference: str = '', note: str = '') -> Settlement:
    """Admin: everything released so far is paid out (or netted) in one go."""
    entries = list(Payout.objects.select_for_update().filter(store=store, settlement__isnull=True))
    if not entries:
        raise ServiceError('Тооцоо хийх дүн алга.')
    settlement = Settlement.objects.create(store=store, amount=sum(e.amount for e in entries), reference=reference.strip()[:80], note=note.strip()[:200])
    Payout.objects.filter(pk__in=[e.pk for e in entries]).update(settlement=settlement)
    return settlement


# ---------------------------------------------------------------- reviews


def reviewable_items(order: Order, customer: Customer) -> list[OrderItem]:
    """Goods of a paid order that arrived and that this customer has not rated yet."""
    if order.customer_id != customer.pk:
        return []
    # Ask the database, not the (possibly stale) object in memory, whether the order is paid.
    if not Order.objects.filter(pk=order.pk, payment_status__in=LIVE_STATUSES).exists():
        return []
    done = set(Review.objects.filter(order=order, customer=customer).values_list('product_id', flat=True))
    return [
        i for sub in order.sub_orders.filter(status=SubStatus.COMPLETED).prefetch_related('items')
        for i in sub.items.all() if i.product_id and i.product_id not in done
    ]


@transaction.atomic
def submit_review(customer: Customer, order: Order, product_id: int, rating: int, comment: str) -> Review:
    if not 1 <= rating <= 5:
        raise ServiceError('Үнэлгээ 1–5 хооронд байх ёстой.')
    comment = (comment or '').strip()
    if len(comment) > 500:
        raise ServiceError('Сэтгэгдэл 500 тэмдэгтээс хэтрэхгүй байх ёстой.')
    allowed = {i.product_id for i in reviewable_items(order, customer)}
    if product_id not in allowed:
        raise ServiceError('Зөвхөн хүлээн авсан, төлсөн барааг нэг удаа үнэлэх боломжтой.')
    return Review.objects.create(product_id=product_id, customer=customer, order=order, rating=rating, comment=comment)


# ---------------------------------------------------------------- stock and price of a shop

MAX_RECEIPT = 100_000
MAX_PRICE = 1_000_000_000


@transaction.atomic
def receive_stock(product: Product, quantity: int, note: str = '') -> StockReceipt:
    """Goods arrived: the stock grows and the arrival is written down."""
    if not isinstance(quantity, int) or quantity < 1:
        raise ServiceError('Орлогын тоо хамгийн багадаа 1 байна.')
    if quantity > MAX_RECEIPT:
        raise ServiceError(f'Нэг орлогод {MAX_RECEIPT:,} ширхэг хүртэл бүртгэнэ.')
    product = Product.objects.select_for_update().get(pk=product.pk)
    product.stock += quantity
    product.save(update_fields=['stock', 'updated_at'])
    return StockReceipt.objects.create(
        product=product, store=product.store, quantity=quantity, note=(note or '').strip()[:120], stock_after=product.stock,
    )


def set_price(product: Product, price: int) -> Product:
    """New price for new orders only: orders already placed keep the price they were made with."""
    if not isinstance(price, int) or price < 1:
        raise ServiceError('Үнэ 1 ₮-өөс багагүй байх ёстой.')
    if price > MAX_PRICE:
        raise ServiceError('Үнэ хэт өндөр байна. Дахин шалгана уу.')
    product.price = price
    product.save(update_fields=['price', 'updated_at'])
    return product


# ---------------------------------------------------------------- categories (platform admin)


def _unique_category_slug(name: str, exclude_pk=None) -> str:
    base = latin_slug(name)
    slug, n = base, 2
    while Category.objects.filter(slug=slug).exclude(pk=exclude_pk).exists():
        slug, n = f'{base}-{n}', n + 1
    return slug


def save_category(name: str, emoji: str = '', parent_id=None, sort: int = 0, category: Category | None = None) -> Category:
    """Create or edit a category. Goods live in leaf categories, so a category that already holds goods can not get children."""
    name = (name or '').strip()
    if not name:
        raise ServiceError('Ангиллын нэрийг оруулна уу.')
    if len(name) > 80:
        raise ServiceError('Нэр 80 тэмдэгтээс хэтрэхгүй байх ёстой.')
    parent = None
    if parent_id:
        parent = Category.objects.filter(pk=parent_id).first()
        if parent is None:
            raise ServiceError('Эцэг ангилал олдсонгүй.')
        if parent.parent_id:
            raise ServiceError('Ангилал хоёр түвшинтэй: дэд ангилал дотор дахин ангилал үүсгэхгүй.')
        if category is not None and category.pk == parent.pk:
            raise ServiceError('Ангилал өөрийнхөө дотор байж болохгүй.')
        if parent.products.exists() and (category is None or category.parent_id != parent.pk):
            raise ServiceError('Энэ ангилалд бараа орсон тул дэд ангилал нэмэх боломжгүй. Эхлээд барааг өөр ангилалд шилжүүлнэ үү.')
    if category is not None and parent is not None and category.children.exists():
        raise ServiceError('Дэд ангилалтай ангиллыг өөр ангилалд оруулах боломжгүй.')
    emoji = (emoji or '').strip()[:4] or '📦'
    sort = max(0, min(int(sort or 0), 9999))
    if category is None:
        return Category.objects.create(name=name, slug=_unique_category_slug(name), emoji=emoji, parent=parent, sort=sort)
    category.name, category.emoji, category.parent, category.sort = name, emoji, parent, sort
    category.save()
    return category


def delete_category(category: Category) -> None:
    if category.products.exists() or Product.objects.filter(category__parent=category).exists():
        raise ServiceError('Энэ ангилалд бараа орсон тул устгах боломжгүй.')
    if category.children.exists():
        raise ServiceError('Дэд ангилалтай ангиллыг устгах боломжгүй. Эхлээд дэд ангиллуудыг устгана уу.')
    category.delete()


# ---------------------------------------------------------------- receipt

VAT_PERCENT = 10


def vat_included(total: int) -> int:
    """VAT contained in a gross price: total * 10 / 110, rounded to the nearest tugrik."""
    return int((Decimal(total) * VAT_PERCENT / (100 + VAT_PERCENT)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def receipt_of(order: Order) -> list[dict]:
    """One receipt block per shop. VAT is shown only for shops that are VAT payers (prices already include it)."""
    blocks = []
    for sub in order.sub_orders.select_related('store').prefetch_related('items').exclude(status=SubStatus.CANCELLED):
        store = sub.store
        total = sub.sub_total + sub.delivery_fee
        vat = vat_included(total) if store.vat_payer else 0
        blocks.append({
            'sub': sub, 'store': store, 'items': list(sub.items.all()), 'goods': sub.sub_total, 'delivery': sub.delivery_fee,
            'total': total, 'vat': vat, 'net': total - vat, 'vat_payer': store.vat_payer, 'tin': store.tin,
        })
    return blocks


# ---------------------------------------------------------------- order tabs for the customer


def order_tab(order: Order, customer: Customer) -> str | None:
    """pay / ship / receive / review, like the big shops; failed orders are listed under "all" only."""
    if order.payment_status == PaymentStatus.FAILED:
        return None
    if order.payment_status == PaymentStatus.PENDING:
        return 'pay'
    statuses = [s.status for s in order.sub_orders.all()]
    if not _extras():   # no seller step: an open parcel waits for the customer's «Хүлээн авсан»
        if any(s in (SubStatus.PENDING, SubStatus.PACKED, SubStatus.SHIPPED) for s in statuses):
            return 'receive'
        return 'review' if reviewable_items(order, customer) else None
    if any(s in (SubStatus.PENDING, SubStatus.PACKED) for s in statuses):
        return 'ship'
    if any(s == SubStatus.SHIPPED for s in statuses):
        return 'receive'
    return 'review' if reviewable_items(order, customer) else None


# ---------------------------------------------------------------- seller finance


def month_bounds(period: str) -> tuple[date, date]:
    """First day and first day of the next month for 'YYYY-MM'."""
    try:
        y, m = (int(x) for x in period.split('-'))
        start = date(y, m, 1)
    except (ValueError, TypeError):
        today = timezone.localdate()
        start = today.replace(day=1)
    end = date(start.year + (start.month == 12), (start.month % 12) + 1, 1)
    return start, end


def finance_summary(store: Store, period: str | None = None) -> dict:
    """income - platform commission - expense = net profit; `period` is 'YYYY-MM' or None for all time."""
    incomes = Income.objects.filter(store=store)
    expenses = Expense.objects.filter(store=store)
    if period:
        start, end = month_bounds(period)
        incomes = incomes.filter(date__gte=start, date__lt=end)
        expenses = expenses.filter(date__gte=start, date__lt=end)
    inc = incomes.aggregate(total=Sum('amount'), commission=Sum('commission'))
    total_income = inc['total'] or 0
    total_commission = inc['commission'] or 0
    total_expense = expenses.aggregate(t=Sum('amount'))['t'] or 0
    return {
        'income': total_income,
        'commission': total_commission,
        'expense': total_expense,
        'net_profit': total_income - total_commission - total_expense,
        'sales_count': incomes.filter(source=Income.SALE).count(),
        'by_category': list(expenses.values('category').annotate(total=Sum('amount')).order_by('-total')),
    }


def save_report(store: Store, period: str) -> Report:
    s = finance_summary(store, period)
    report, _ = Report.objects.update_or_create(
        store=store, period=period,
        defaults={
            'total_income': s['income'], 'total_commission': s['commission'],
            'total_expense': s['expense'], 'net_profit': s['net_profit'],
        },
    )
    return report


def shop_stats(store: Store) -> dict:
    subs = SubOrder.objects.filter(store=store)
    paid = subs.filter(order__payment_status__in=LIVE_STATUSES)
    agg = paid.aggregate(sales=Sum('sub_total'), commission=Sum('commission'), payout=Sum('payout'))
    return {
        'orders': subs.count(),
        'to_ship': paid.filter(status__in=[SubStatus.PENDING, SubStatus.PACKED]).count(),
        'paid_sales': agg['sales'] or 0,
        'commission': agg['commission'] or 0,
        'payout': agg['payout'] or 0,
    }


def platform_stats() -> dict:
    paid = SubOrder.objects.filter(order__payment_status=PaymentStatus.PAID)
    agg = paid.aggregate(gmv=Sum('sub_total'), commission=Sum('commission'), payout=Sum('payout'), n=Count('id'))
    by_store = list(
        paid.values('store__name', 'store__id').annotate(gmv=Sum('sub_total'), commission=Sum('commission'), orders=Count('id'))
        .order_by('-gmv')
    )
    return {
        'orders': Order.objects.count(),
        'paid_orders': Order.objects.filter(payment_status=PaymentStatus.PAID).count(),
        'gmv': agg['gmv'] or 0,
        'commission': agg['commission'] or 0,
        'payout': agg['payout'] or 0,
        'by_store': by_store,
        'stores_pending': Store.objects.filter(status=StoreStatus.PENDING).count(),
        'stores_active': Store.objects.filter(status=StoreStatus.ACTIVE).count(),
    }


WEEKDAYS = ('Да', 'Мя', 'Лх', 'Пү', 'Ба', 'Бя', 'Ня')
# cool hues in a fixed order (checked for colour blindness); the last one, grey, is «Бусад»
CATEGORY_COLORS = ('#2563eb', '#0891b2', '#7c3aed', '#0d9488', '#94a3b8')


def sales_by_day(days: int = 7) -> list[dict]:
    """Paid sales per day for the last `days` days (today last): the admin's «Борлуулалтын статистик» bar chart."""
    from django.db.models.functions import TruncDate

    today = timezone.localdate()
    first = today - timedelta(days=days - 1)
    rows = (SubOrder.objects.filter(order__payment_status=PaymentStatus.PAID, order__created_at__date__gte=first)
            .annotate(day=TruncDate('order__created_at')).values('day').annotate(gmv=Sum('sub_total')))
    by_day = {r['day']: r['gmv'] or 0 for r in rows}
    out = [{'day': first + timedelta(days=i), 'gmv': by_day.get(first + timedelta(days=i), 0)} for i in range(days)]
    top = max((d['gmv'] for d in out), default=0)
    for d in out:
        d['label'] = WEEKDAYS[d['day'].weekday()]
        d['pct'] = round(d['gmv'] * 100 / top) if top else 0
        d['top'] = bool(top) and d['gmv'] == top
    return out


def money_axis(top: int, steps: int = 4) -> list[dict]:
    """Round gridlines for a money chart: [{'value', 'pct'}] from 0 up to the first round number at or above `top`."""
    if top <= 0:
        return []
    raw = top / steps
    mag = 10 ** (len(str(int(raw))) - 1)
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    count = int(-(-top // step))
    return [{'value': int(step * i), 'pct': round(i * 100 / count, 2)} for i in range(count + 1)]


def sales_by_category(limit: int = 4) -> list[dict]:
    """Share of paid sales per top-level category (the biggest `limit`, the rest as «Бусад»); [] while nothing is sold."""
    rows = (OrderItem.objects.filter(sub_order__order__payment_status=PaymentStatus.PAID, product__isnull=False)
            .values('product__category__name', 'product__category__parent__name')
            .annotate(total=Sum(F('quantity') * F('unit_price'))))
    totals: dict[str, int] = {}
    for r in rows:
        name = r['product__category__parent__name'] or r['product__category__name']
        totals[name] = totals.get(name, 0) + (r['total'] or 0)
    grand = sum(totals.values())
    if not grand:
        return []
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    head, rest = ranked[:limit], sum(v for _, v in ranked[limit:])
    if rest:
        head.append(('Бусад', rest))
    shares, used = [], 0
    for i, (name, v) in enumerate(head):
        p = round(v * 100 / grand) if i < len(head) - 1 else max(100 - used, 0)
        shares.append({'name': name, 'pct': p, 'color': CATEGORY_COLORS[i % len(CATEGORY_COLORS)]})
        used += p
    stop, gap = 0, 0.8 if len(shares) > 1 else 0  # a thin white gap separates the slices of the ring
    for s, (_name, amount) in zip(shares, head):
        s['amount'] = amount
        s['from'], stop = stop, stop + s['pct']
        s['to'] = stop
        # SVG dash of a ring whose circumference is 100; text, so the locale never turns the point into a comma
        length = max(s['pct'] - gap, 0.4)
        s['dash'], s['rest'] = f'{length:.2f}', f'{100 - length:.2f}'
    return shares


# ---------------------------------------------------------------- exports


def csv_response_rows(headers: Iterable[str], rows: Iterable[Iterable]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(list(headers))
    for r in rows:
        w.writerow(list(r))
    return '﻿' + buf.getvalue()  # BOM so Excel reads Cyrillic correctly
