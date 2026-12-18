"""Two small, explainable "intelligence" features that need no external service.

* `trust_of(store)`: a 0-100 trust score of a shop, computed only from what the platform itself observes
  (how fast parcels are shipped, how many paid orders are left waiting, what buyers rate). Every part of the
  number can be explained to the seller, which is why it is a weighted formula and not a black box.
* `stock_forecast(store)`: from the last 30 days of sales, how many days the current stock will last.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import timedelta

from django.db.models import Avg, Count, Sum
from django.utils import timezone

from .models import (
    LIVE_STATUSES, OrderItem, OrderSource, PaymentMethod, Product, ProductStatus, Review, Store, StoreStatus, SubOrder, SubStatus,
)

# A paid order that is still not shipped after this long counts as "left waiting".
LATE_AFTER = timedelta(hours=72)
MIN_ORDERS = 3                 # fewer live orders than this: too little data to judge a shop
FAST_HOURS, SLOW_HOURS = 24, 120   # shipped within a day = full marks, after five days = none
WEIGHTS = {'speed': 40, 'ontime': 30, 'rating': 30}

LEVELS = {
    'new': ('Шинэ дэлгүүр', 'slate'),
    'great': ('Найдвартай', 'emerald'),
    'good': ('Сайн', 'mk'),
    'watch': ('Анхаарах', 'amber'),
}


@dataclass
class Trust:
    score: int | None
    level: str
    orders: int = 0
    late: int = 0
    ship_hours: float | None = None
    rating: float = 0.0
    rating_count: int = 0
    parts: dict = field(default_factory=dict)
    reasons: list = field(default_factory=list)

    @property
    def label(self) -> str:
        return LEVELS[self.level][0]

    @property
    def tone(self) -> str:
        return LEVELS[self.level][1]

    @property
    def is_new(self) -> bool:
        return self.score is None


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def trust_of(store: Store) -> Trust:
    """Trust score of one shop.

    Orders the shop entered itself from a chat and that are paid in cash are left out: a seller could create
    those for themselves to polish their own numbers, while every other order needs a real buyer or a real transfer.
    """
    now = timezone.now()
    subs = (
        SubOrder.objects.filter(store=store, order__payment_status__in=LIVE_STATUSES)
        .exclude(order__source=OrderSource.CHAT, order__payment_method=PaymentMethod.COD)
        .values('status', 'order__created_at', 'delivery__shipped_at')
    )
    live = list(subs)
    n = len(live)
    late = sum(
        1 for s in live
        if s['status'] in (SubStatus.PENDING, SubStatus.PACKED) and now - s['order__created_at'] > LATE_AFTER
    )
    hours = [
        (s['delivery__shipped_at'] - s['order__created_at']).total_seconds() / 3600
        for s in live if s['delivery__shipped_at']
    ]
    ship_hours = round(sum(hours) / len(hours), 1) if hours else None
    agg = Review.objects.filter(product__store=store).aggregate(avg=Avg('rating'), c=Count('id'))
    rating, rating_count = round(agg['avg'] or 0, 1), agg['c']

    parts: dict[str, float] = {}
    if ship_hours is not None:
        parts['speed'] = _clamp((SLOW_HOURS - ship_hours) / (SLOW_HOURS - FAST_HOURS)) * 100
    if n:
        parts['ontime'] = (1 - late / n) * 100
    if rating_count:
        parts['rating'] = _clamp((rating - 1) / 4) * 100

    reasons = []
    if late:
        reasons.append(f'{late} төлөгдсөн захиалга {int(LATE_AFTER.total_seconds() // 3600)}+ цаг баглаж илгээгээгүй')
    if ship_hours is not None and ship_hours > 72:
        reasons.append(f'Илгээх дундаж хугацаа {ship_hours:g} цаг')
    if rating_count and rating < 3.5:
        reasons.append(f'Үнэлгээ бага ({rating:g}/5, {rating_count} сэтгэгдэл)')

    t = Trust(None, 'new', orders=n, late=late, ship_hours=ship_hours, rating=rating, rating_count=rating_count, parts=parts, reasons=reasons)
    if n < MIN_ORDERS or not parts:
        return t
    weight = sum(WEIGHTS[k] for k in parts)
    t.score = round(sum(WEIGHTS[k] * v for k, v in parts.items()) / weight)
    t.level = 'great' if t.score >= 80 else 'good' if t.score >= 60 else 'watch'
    return t


def trust_map(stores) -> dict[int, Trust]:
    return {s.pk: trust_of(s) for s in stores}


def watchlist() -> list[dict]:
    """Admin: active shops that need a look, worst first."""
    rows = []
    for store in Store.objects.filter(status=StoreStatus.ACTIVE):
        t = trust_of(store)
        if t.late >= 2 or t.level == 'watch' or (t.rating_count >= 3 and t.rating < 3.5):
            rows.append({'store': store, 'trust': t})
    rows.sort(key=lambda r: (r['trust'].score if r['trust'].score is not None else 100, -r['trust'].late))
    return rows


# ---------------------------------------------------------------- stock forecast

WINDOW_DAYS = 30
MIN_WINDOW = 7          # a product younger than this still gets a week of history, so one sale doesn't look like a trend
WARN_DAYS = 14


@dataclass
class Forecast:
    per_day: float
    days_left: int | None   # None: no sales to base a forecast on

    @property
    def warn(self) -> bool:
        return self.days_left is not None and self.days_left <= WARN_DAYS

    @property
    def text(self) -> str:
        if self.days_left is None:
            return ''
        return 'өнөөдөр дуусна' if self.days_left <= 0 else f'~{self.days_left} хоногт дуусна'


def stock_forecast(store: Store, products=None) -> dict[int, Forecast]:
    """product id -> forecast, only for products that have stock and were sold in the last 30 days."""
    now = timezone.now()
    since = now - timedelta(days=WINDOW_DAYS)
    sold = {
        r['product']: r['qty']
        for r in OrderItem.objects.filter(
            sub_order__store=store, sub_order__order__payment_status__in=LIVE_STATUSES, sub_order__order__created_at__gte=since,
        ).exclude(sub_order__status=SubStatus.CANCELLED).exclude(product=None).values('product').annotate(qty=Sum('quantity'))
    }
    if products is None:
        products = store.products.filter(status=ProductStatus.ACTIVE, stock__gt=0)
    out: dict[int, Forecast] = {}
    for p in products:
        qty = sold.get(p.pk)
        if not qty or p.stock <= 0:
            continue
        age_days = max(MIN_WINDOW, min(WINDOW_DAYS, (now - p.created_at).days))
        per_day = qty / age_days
        out[p.pk] = Forecast(per_day=round(per_day, 2), days_left=math.ceil(p.stock / per_day))
    return out
