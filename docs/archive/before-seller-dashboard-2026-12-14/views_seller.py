import re
from datetime import date

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import seller_required, extras_only
from .forms import ChatOrderForm, ExpenseForm, IncomeForm, ProductForm, SellerProfileForm, StoreSettingsForm
from .locations import UB_DISTRICTS, compose_address
from .models import (
    LIVE_STATUSES, Expense, ExpenseCategory, Income, Order, OrderSource, Payout, PaymentMethod, PaymentStatus, Product, ProductStatus,
    Report, StockReceipt, StoreStatus, SubOrder, SubStatus,
)
from . import planner
from .trust import stock_forecast, trust_of
from .charts import area_chart, bar_series, pct_change
from .services import (
    ServiceError, advance_sub_order, cancel_unpaid, csv_response_rows, held_for, finance_summary, format_phone, month_bounds,
    place_chat_order, receipt_of, receive_stock, save_report, set_price, shop_stats,
)

LOW_STOCK = 5


def _store(request):
    return request.user.seller.store


NAV = [
    ('seller', 'layout-dashboard', 'Самбар', 'Үндсэн', lambda n: n == 'seller'),
    ('seller_products', 'package', 'Бараа', 'Үндсэн', lambda n: n.startswith('seller_product') or n == 'seller_stock'),
    ('seller_orders', 'truck', 'Захиалга', 'Үндсэн', lambda n: n.startswith('seller_order') or n == 'seller_sheet'),
    ('seller_chat', 'message-circle', 'Чат захиалга', 'Үндсэн', lambda n: n.startswith('seller_chat')),
    ('seller_finance', 'wallet', 'Санхүү', 'Үндсэн', lambda n: n.startswith('seller_finance') or n.startswith('seller_report') or n.startswith('seller_budget')),
    ('seller_settlements', 'banknote', 'Тооцоо', 'Үндсэн', lambda n: n == 'seller_settlements'),
    ('seller_plan', 'calendar-check', 'Төлөвлөгөө', 'Үйл ажиллагаа', lambda n: n.startswith('seller_plan') or n.startswith('seller_task') or n.startswith('seller_habit')),
    ('seller_archive', 'archive', 'Архив', 'Үйл ажиллагаа', lambda n: n.startswith('seller_archive')),
    ('seller_shop', 'store', 'Дэлгүүрийн тохиргоо', 'Тохиргоо', lambda n: n == 'seller_shop'),
    ('seller_profile', 'user', 'Профайл', 'Тохиргоо', lambda n: n == 'seller_profile'),
    ('help', 'circle-help', 'Тусламж', 'Тохиргоо', lambda n: n == 'help'),
]


# menu entries of the optional features (see settings.FOCUS_EXTRAS)
EXTRA_NAV = {'seller_chat', 'seller_finance', 'seller_settlements', 'seller_plan', 'seller_archive', 'seller_profile', 'help'}


def _render(request, template, ctx):
    """Every seller page gets the same top navigation, the way the seller center of the Next.js shop has it."""
    name = request.resolver_match.url_name if request.resolver_match else ''
    nav, last_group = [], None
    for k, ic, label, group, match in NAV:
        if k in EXTRA_NAV and not settings.FOCUS_EXTRAS:
            continue
        href = reverse(f'market:{k}') + ('?from=seller' if k == 'help' else '')
        nav.append({'href': href, 'label': label, 'short': 'Тохиргоо' if k == 'seller_shop' else label, 'icon': ic, 'active': match(name), 'group': group if group != last_group else ''})
        last_group = group
    ctx = {**ctx, 'nav': nav}
    return render(request, template, ctx)


def _back(request, default: str) -> str:
    """Where to return after a small action: the page it was done from (same host only), otherwise the default."""
    target = request.POST.get('next') or ''
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return target
    return default


def _period(request) -> str:
    raw = request.GET.get('period') or request.POST.get('period') or ''
    if re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', raw):
        return raw
    return timezone.localdate().strftime('%Y-%m')


@seller_required
def dashboard(request):
    store = _store(request)
    if not settings.FOCUS_EXTRAS:
        # the diagram's seller: see what to deliver, set up the shop, manage goods, update prices, receive stock
        waiting = _store_orders(store).filter(status__in=OPEN_STATUSES).count()
        low = store.products.filter(status=ProductStatus.ACTIVE, stock__lte=LOW_STOCK).order_by('stock')
        product_count, low_count = store.products.count(), low.count()
        products = reverse('market:seller_products')
        actions = [   # (link, icon, the diagram's name, the one figure it carries, warn)
            (reverse('market:seller_orders'), 'truck', 'Захиалга харах',
             f'Хүргэх: {waiting} захиалга' if waiting else 'Хүргэх захиалга алга', bool(waiting)),
            (reverse('market:seller_shop'), 'store', 'Дэлгүүр нээж тохируулах', 'Нэр, тайлбар, хүргэлтийн үнэ', False),
            (products, 'package', 'Бараа нэмж, хасах, засах', f'Нийт {product_count} бараа', False),
            (products, 'pencil', 'Үнэ шинэчлэх', 'Үнэ дээр дарж солино', False),
            (products + ('?low=1' if low_count else ''), 'package-open', 'Бараа орлого авах',
             f'Үлдэгдэл бага: {low_count} бараа' if low_count else 'Орсон барааг бүртгэх', bool(low_count)),
        ]
        # a new shop: the first steps, each one a use case of the diagram, until the shop is approved and has goods
        setup = [
            ('Дэлгүүр нээх', 'Бүртгэл үүссэн.', True, None, ''),
            ('Дэлгүүрийн мэдээлэл бөглөх', 'Тайлбар, утас, хүргэлтийн үнэ.', bool(store.description and store.phone),
             reverse('market:seller_shop'), 'Тохируулах'),
            ('Эхний бараагаа нэмэх', 'Нэр, ангилал, үнэ, үлдэгдэл, зураг.', product_count > 0,
             reverse('market:seller_product_new'), 'Бараа нэмэх'),
            ('Админы баталгаа', 'Админ шалгаж баталгаажуулмагц бараа тань сайтад гарна.', store.status == StoreStatus.ACTIVE, None, ''),
        ]
        return _render(request, 'market/seller/home.html', {
            'setup': setup if not all(s[2] for s in setup) else None, 'setup_done': sum(1 for s in setup if s[2]),
            'store': store, 'product_count': product_count, 'actions': actions,
            'low_stock': list(low[:6]), 'low_count': low_count,
            'enough_count': store.products.filter(status=ProductStatus.ACTIVE, stock__gt=LOW_STOCK).count(),
        })
    mode = 'quarterly' if request.GET.get('mode') == 'quarterly' else 'monthly'
    range_key = request.GET.get('range') if request.GET.get('range') in ('30d', 'month', 'all') else '30d'
    query = (request.GET.get('q') or '').strip()[:60]
    stats = planner.dashboard_stats(store)
    overview = bar_series(planner.overview_rows(store, mode))
    low_stock = list(store.products.filter(status=ProductStatus.ACTIVE, stock__lte=LOW_STOCK).order_by('stock')[:8])
    running_out, trust = [], None
    if settings.FOCUS_EXTRAS:
        forecast = stock_forecast(store)
        running_out = sorted(
            ((p, forecast[p.pk]) for p in store.products.filter(pk__in=[k for k, f in forecast.items() if f.warn])),
            key=lambda row: row[1].days_left,
        )[:6]
        trust = trust_of(store)
    return _render(request, 'market/seller/dashboard.html', {
        'trust': trust, 'running_out': running_out,
        'store': store, 'stats': stats, 'overview': overview, 'mode': mode, 'range': range_key, 'q': query,
        'shop': shop_stats(store), 'low_stock': low_stock, 'product_count': store.products.count(),
        'sales_rows': planner.product_sales(store, range_key, query),
        'has_money': bool(stats['earning'] or stats['month_expense'] or stats['balance']),
        'margin_text': f"{stats['margin']}%" if stats['margin'] is not None else None,
    })


# ---------------------------------------------------------------- products


@seller_required
def products(request):
    store = _store(request)
    base = store.products.select_related('category', 'category__parent')
    q = (request.GET.get('q') or '').strip()
    # tabs with counts instead of a «Төлөв» column: Бүгд · Зарагдаж байна · Нуусан · Үлдэгдэл бага (`low=1` still works)
    show = request.GET.get('show') or ('low' if request.GET.get('low') == '1' else 'all')
    if show not in ('all', 'active', 'hidden', 'low'):
        show = 'all'
    low = show == 'low'
    cat = (request.GET.get('cat') or '').strip()
    # how many goods sit under each top-level category of this shop (for the filter pills)
    counts: dict[str, dict] = {}
    for p in base:
        root = p.category.parent or p.category
        c = counts.setdefault(root.slug, {'slug': root.slug, 'name': root.name, 'count': 0})
        c['count'] += 1
    qs = base
    if q:
        qs = qs.filter(name__icontains=q)
    low_q = Q(status=ProductStatus.ACTIVE, stock__lte=LOW_STOCK)   # the same «low» as on the seller's home
    if show == 'active':
        qs = qs.filter(status=ProductStatus.ACTIVE)
    elif show == 'hidden':
        qs = qs.filter(status=ProductStatus.HIDDEN)
    elif low:
        qs = qs.filter(low_q)
    if cat in counts:
        qs = qs.filter(Q(category__slug=cat) | Q(category__parent__slug=cat))
    else:
        cat = ''
    page = Paginator(qs.order_by('-created_at'), 15).get_page(request.GET.get('page'))
    forecast = stock_forecast(store, page.object_list) if settings.FOCUS_EXTRAS else {}
    for p in page.object_list:
        p.forecast = forecast.get(p.pk)
    return _render(request, 'market/seller/products.html', {
        'store': store, 'page': page, 'q': q, 'low': low, 'low_level': LOW_STOCK, 'cat': cat, 'show': show,
        'categories': sorted(counts.values(), key=lambda c: c['name']), 'total': base.count(),
        'tabs': [('all', 'Бүгд', base.count()), ('active', 'Зарагдаж байна', base.filter(status=ProductStatus.ACTIVE).count()),
                 ('hidden', 'Нуусан', base.filter(status=ProductStatus.HIDDEN).count()), ('low', 'Үлдэгдэл бага', base.filter(low_q).count())],
    })


@seller_required
def product_create(request):
    store = _store(request)
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        product = form.save(commit=False)
        product.store = store
        product.save()
        messages.success(request, 'Бараа амжилттай нэмэгдлээ.')
        return redirect('market:seller_products')
    return _render(request, 'market/seller/product_form.html', {'form': form, 'store': store, 'editing': None})


@seller_required
@transaction.atomic   # the row is held from reading the stock to writing it
def product_edit(request, pk):
    store = _store(request)
    product = get_object_or_404(Product.objects.select_for_update(), pk=pk, store=store)  # a seller can only touch their own goods
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Өөрчлөлт хадгалагдлаа.')
        return redirect('market:seller_products')
    return _render(request, 'market/seller/product_form.html', {'form': form, 'store': store, 'editing': product})


@seller_required
@require_POST
def product_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk, store=_store(request))
    product.status = ProductStatus.HIDDEN if product.status == ProductStatus.ACTIVE else ProductStatus.ACTIVE
    product.save(update_fields=['status', 'updated_at'])
    return redirect('market:seller_products')


@seller_required
@require_POST
def product_restock(request, pk):
    """Goods arrived: add them to the stock and write the arrival down."""
    product = get_object_or_404(Product, pk=pk, store=_store(request))
    try:
        add = int(request.POST.get('add', 0))
        receipt = receive_stock(product, add, request.POST.get('note', ''))
        messages.success(request, f'«{product.name}»: +{add} орлого бүртгэгдлээ, үлдэгдэл {receipt.stock_after}.')
    except (ValueError, ServiceError) as e:
        messages.error(request, str(e) if isinstance(e, ServiceError) else 'Орлогын тоог оруулна уу.')
    return redirect(_back(request, 'market:seller_products'))


@seller_required
@require_POST
def product_price(request, pk):
    """Quick price change from the product list; it applies to new orders only."""
    product = get_object_or_404(Product, pk=pk, store=_store(request))
    try:
        set_price(product, int(request.POST.get('price', 0)))
        messages.success(request, f'«{product.name}»: үнэ {product.price:,} ₮ болж шинэчлэгдлээ.')
    except (ValueError, ServiceError) as e:
        messages.error(request, str(e) if isinstance(e, ServiceError) else 'Үнийг тоогоор оруулна уу.')
    return redirect(_back(request, 'market:seller_products'))


@seller_required
def stock_history(request):
    """Every arrival of goods, newest first."""
    store = _store(request)
    receipts = StockReceipt.objects.filter(store=store).select_related('product')
    q = (request.GET.get('q') or '').strip()
    if q:
        receipts = receipts.filter(product__name__icontains=q)
    page = Paginator(receipts, 20).get_page(request.GET.get('page'))
    total = StockReceipt.objects.filter(store=store).aggregate(n=Count('id'), qty=Sum('quantity'))
    return _render(request, 'market/seller/stock.html', {'store': store, 'page': page, 'q': q, 'total': total})


@seller_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk, store=_store(request))
    if product.order_items.exists():
        product.status = ProductStatus.HIDDEN
        product.save(update_fields=['status', 'updated_at'])
        messages.info(request, 'Захиалгад орсон тул устгалгүй «Нуусан» төлөвт шилжүүллээ.')
    else:
        product.delete()
        messages.success(request, 'Бараа устгагдлаа.')
    return redirect('market:seller_products')


# ---------------------------------------------------------------- orders


ORDER_TABS = [('all', 'Бүгд'), (SubStatus.PENDING, 'Шинэ'), (SubStatus.PACKED, 'Баглаж байна'), (SubStatus.SHIPPED, 'Хүргэлтэнд гарсан'), (SubStatus.COMPLETED, 'Дууссан')]


def _store_orders(store, status='all', paid_only=True):
    qs = SubOrder.objects.filter(store=store).select_related('order', 'delivery').prefetch_related('items')
    if paid_only:
        qs = qs.filter(order__payment_status__in=LIVE_STATUSES)
    if status != 'all':
        qs = qs.filter(status=status)
    return qs.order_by('-order__created_at')


FLOW = [(SubStatus.PENDING, 'Шинэ'), (SubStatus.PACKED, 'Баглаж байна'), (SubStatus.SHIPPED, 'Хүргэлтэнд гарсан'), (SubStatus.COMPLETED, 'Хүлээн авсан')]
FLOW_INDEX = {key: i for i, (key, _) in enumerate(FLOW)}


OPEN_STATUSES = [SubStatus.PENDING, SubStatus.PACKED, SubStatus.SHIPPED]


def _orders_to_deliver(request):
    """«Захиалга харах»: what to deliver and to whom. Read only: the buyer closes the order by confirming receipt.
    Only paid and cash-on-delivery orders are here, so nothing is sent before the admin has seen the transfer."""
    store = _store(request)
    base = _store_orders(store).select_related('order__customer')
    sets = {'open': base.filter(status__in=OPEN_STATUSES).order_by('order__created_at', 'pk'),   # longest waiting first
            'done': base.filter(status=SubStatus.COMPLETED), 'all': base}
    status = request.GET.get('status')
    if status not in sets:
        status = 'open'
    rows, today = list(sets[status]), timezone.localdate()
    for s in rows:
        s.waited = (today - timezone.localtime(s.order.created_at).date()).days
    return _render(request, 'market/seller/orders_core.html', {
        'store': store, 'status': status, 'rows': rows,
        'tabs': [(k, label, sets[k].count()) for k, label in (('open', 'Хүргэх'), ('done', 'Хүлээн авсан'), ('all', 'Бүгд'))],
    })


@seller_required
def orders(request):
    if not settings.FOCUS_EXTRAS:
        return _orders_to_deliver(request)
    store = _store(request)
    status = request.GET.get('status', 'all')
    if status not in {k for k, _ in ORDER_TABS}:
        status = 'all'
    base = _store_orders(store)
    counts = {k: (base.count() if k == 'all' else base.filter(status=k).count()) for k, _ in ORDER_TABS}
    rows = list(_store_orders(store, status))
    for r in rows:
        r.stage_index = FLOW_INDEX.get(r.status, 0)
    return _render(request, 'market/seller/orders.html', {
        'store': store, 'rows': rows, 'status': status, 'flow': FLOW,
        'tabs': [(k, v, counts[k]) for k, v in ORDER_TABS], 'waiting': counts[SubStatus.PENDING] + counts[SubStatus.PACKED],
    })


@extras_only
@seller_required
@require_POST
def order_advance(request, pk):
    sub = get_object_or_404(SubOrder, pk=pk, store=_store(request))
    cash = sub.order.payment_method == PaymentMethod.COD
    if sub.status == SubStatus.SHIPPED and not cash:
        messages.error(request, 'Хүргэлтэнд гарсан захиалгыг худалдан авагч хүлээн авсанаар дуусгана (мөнгө тэр үед танд чөлөөлөгдөнө).')
    else:
        try:
            advance_sub_order(sub)
        except ServiceError as e:
            messages.error(request, str(e))
    return redirect(request.POST.get('next') or 'market:seller_orders')


@extras_only
@seller_required
def orders_sheet(request):
    """Printable delivery sheet for the courier: open (not yet delivered) paid orders."""
    store = _store(request)
    rows = _store_orders(store).exclude(status__in=[SubStatus.COMPLETED, SubStatus.CANCELLED]).order_by('order__created_at')
    return _render(request, 'market/seller/sheet.html', {'store': store, 'rows': rows, 'today': timezone.localdate()})


@extras_only
@seller_required
def orders_csv(request):
    store = _store(request)
    rows = []
    for i, s in enumerate(_store_orders(store).order_by('order__created_at'), 1):
        d = s.delivery
        rows.append([
            i, timezone.localtime(s.order.created_at).strftime('%Y-%m-%d'), s.order.order_number,
            format_phone(d.phone), d.address, d.note,
            '; '.join(f'{it.name} × {it.quantity}' for it in s.items.all()), s.sub_total, s.delivery_fee,
            s.get_status_display(),
        ])
    body = csv_response_rows(['№', 'Огноо', 'Захиалга', 'Утас', 'Хаяг', 'Тайлбар', 'Бараа', 'Барааны дүн', 'Хүргэлт', 'Төлөв'], rows)
    resp = HttpResponse(body, content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="orders-{store.slug}.csv"'
    return resp


# ---------------------------------------------------------------- chat orders


def _chat_lines(post) -> list[tuple[int, int]]:
    lines = []
    for pid, qty in zip(post.getlist('product'), post.getlist('qty')):
        try:
            pid, qty = int(pid), int(qty)
        except (TypeError, ValueError):
            continue
        if pid and qty > 0:
            lines.append((pid, qty))
    return lines


@extras_only
@seller_required
def chat_orders(request):
    """Orders that arrive in Facebook / Instagram / a phone call: the seller records them here and sends the buyer a link."""
    store = _store(request)
    products = list(store.products.filter(status=ProductStatus.ACTIVE, stock__gt=0).order_by('name'))
    form = ChatOrderForm(request.POST or None, initial={'region': 'Улаанбаатар', 'payment_method': PaymentMethod.TRANSFER})
    lines = [(0, 1)]
    if request.method == 'POST':
        lines = _chat_lines(request.POST) or [(0, 1)]
        if form.is_valid():
            d = form.cleaned_data
            try:
                order = place_chat_order(
                    store, _chat_lines(request.POST), d['buyer_name'], d['phone'], d['region'],
                    compose_address(d['region'], d['district'], d['khoroo'], d['details']), d['note'], d['payment_method'],
                )
            except ServiceError as e:
                messages.error(request, str(e))
            else:
                messages.success(request, 'Захиалга бүртгэгдлээ. Доорх холбоосыг худалдан авагчид илгээнэ үү.')
                return redirect(f"{reverse('market:seller_chat')}?new={order.pk}")
    recent = list(
        Order.objects.filter(source=OrderSource.CHAT, sub_orders__store=store).distinct()
        .prefetch_related('sub_orders__items').order_by('-created_at')[:15]
    )
    new_id = request.GET.get('new')
    fresh = next((o for o in recent if str(o.pk) == new_id), None)
    for o in recent:
        o.link = request.build_absolute_uri(o.get_pay_link())
        o.share_text = (
            f'{store.name}: захиалга {o.order_number}, нийт {o.total_amount:,} ₮. '
            + ('Төлбөр төлөх, захиалгаа хянах холбоос: ' if o.payment_method == PaymentMethod.TRANSFER else 'Захиалгаа хянах холбоос: ')
            + o.link
        )
    return _render(request, 'market/seller/chat_orders.html', {
        'store': store, 'form': form, 'products': products, 'lines': lines, 'recent': recent, 'fresh': fresh, 'districts': UB_DISTRICTS,
    })


@extras_only
@seller_required
@require_POST
def chat_cancel(request, pk):
    store = _store(request)
    order = get_object_or_404(Order, pk=pk, source=OrderSource.CHAT, sub_orders__store=store)
    try:
        cancel_unpaid(order)
        messages.info(request, 'Захиалга цуцлагдлаа, бараа нөөцөд буцлаа.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:seller_chat')


@extras_only
@seller_required
def order_receipt(request, pk):
    """Printable receipt of one order, only the part that belongs to this shop."""
    store = _store(request)
    order = get_object_or_404(Order, pk=pk, sub_orders__store=store, payment_status__in=LIVE_STATUSES)
    blocks = [b for b in receipt_of(order) if b['store'].pk == store.pk]
    return render(request, 'market/shop/receipt.html', {
        'order': order, 'blocks': blocks, 'back': reverse('market:seller_orders'),
    })


# ---------------------------------------------------------------- shop settings


@seller_required
def shop_settings(request):
    store = _store(request)
    form = StoreSettingsForm(request.POST or None, request.FILES or None, instance=store)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Дэлгүүрийн мэдээлэл хадгалагдлаа.')
        return redirect('market:seller_shop')
    return _render(request, 'market/seller/shop.html', {'store': store, 'form': form})


# ---------------------------------------------------------------- finance


@extras_only
@seller_required
def finance(request):
    store = _store(request)
    period = _period(request)
    start, end = month_bounds(period)
    expense_form = ExpenseForm(prefix='e', initial={'date': timezone.localdate()})
    income_form = IncomeForm(prefix='i', initial={'date': timezone.localdate()})
    if request.method == 'POST':
        kind = request.POST.get('kind')
        if kind == 'expense':
            expense_form = ExpenseForm(request.POST, prefix='e')
            if expense_form.is_valid():
                obj = expense_form.save(commit=False)
                obj.store = store
                obj.save()
                messages.success(request, 'Зарлага бүртгэгдлээ.')
                return redirect(f"{request.path}?period={obj.date:%Y-%m}")
        elif kind == 'income':
            income_form = IncomeForm(request.POST, prefix='i')
            if income_form.is_valid():
                obj = income_form.save(commit=False)
                obj.store = store
                obj.source = Income.MANUAL
                obj.save()
                messages.success(request, 'Орлого бүртгэгдлээ.')
                return redirect(f"{request.path}?period={obj.date:%Y-%m}")
    incomes = Income.objects.filter(store=store, date__gte=start, date__lt=end).select_related('sub_order__order')
    expenses = Expense.objects.filter(store=store, date__gte=start, date__lt=end)
    cat_names = dict(ExpenseCategory.choices)
    summary = finance_summary(store, period)
    summary['by_category'] = [{'name': cat_names.get(c['category'], c['category']), 'total': c['total']} for c in summary['by_category']]
    tab = request.GET.get('tab') if request.GET.get('tab') in ('overview', 'costs', 'annual') else 'overview'
    this_year = timezone.localdate().year
    try:
        year = int(request.GET.get('year', this_year))
    except ValueError:
        year = this_year
    year = min(max(year, 2000), this_year + 1)
    ctx = {
        'store': store, 'period': period, 'summary': summary, 'incomes': incomes, 'expenses': expenses,
        'expense_form': expense_form, 'income_form': income_form, 'tab': tab, 'year': year,
        'saved': Report.objects.filter(store=store, period=period).first(),
        'history': Report.objects.filter(store=store)[:12],
    }
    if tab == 'overview':
        series = planner.cashflow_series(store, period, 6)
        ctx['chart'] = area_chart([{'label': r['label'], 'income': r['income'], 'expense': r['expense'] + r['commission']} for r in series])
        prev = finance_summary(store, planner.previous_period(period))
        ctx['trends'] = {
            'income': pct_change(summary['income'], prev['income']), 'expense': pct_change(summary['expense'], prev['expense']),
            'net': pct_change(summary['net_profit'], prev['net_profit']),
            'margin': pct_change(summary['net_profit'] / summary['income'] * 100 if summary['income'] else 0,
                                 prev['net_profit'] / prev['income'] * 100 if prev['income'] else 0),
        }
        ctx['margin_text'] = f"{round(summary['net_profit'] / summary['income'] * 100)}%" if summary['income'] else '0%'
        budgets = {b['category']: b for b in planner.budget_status(store, period)}
        top_expense = [
            {'label': budgets[c['category']]['label'] if c['category'] in budgets else c['category'], 'amount': c['total'],
             'limit': budgets.get(c['category'], {}).get('limit'), 'over': budgets.get(c['category'], {}).get('over', False)}
            for c in finance_summary(store, period)['by_category']
        ]
        peak = max([r['amount'] for r in top_expense] + [1])
        for r in top_expense:
            r['bar'] = min(100, round(r['amount'] / r['limit'] * 100)) if r['limit'] else round(r['amount'] / peak * 100)
        sales = [{'label': 'Борлуулалт', 'amount': summary['income'] - sum(i.amount for i in incomes if i.source == Income.MANUAL)},
                 {'label': 'Бусад орлого', 'amount': sum(i.amount for i in incomes if i.source == Income.MANUAL)}]
        top_income = [r for r in sales if r['amount'] > 0]
        top = max([r['amount'] for r in top_income] + [1])
        for r in top_income:
            r['bar'] = round(r['amount'] / top * 100)
        ctx['top_expense'], ctx['top_income'] = top_expense, top_income
    elif tab == 'costs':
        ctx['budgets'] = planner.budget_status(store, period)
        ctx['over_budget'] = [b for b in ctx['budgets'] if b['over']]
        income = summary['income']
        ctx['margin'] = round(summary['net_profit'] / income * 100) if income else 0
        ctx['expense_ratio'] = round(summary['expense'] / income * 100) if income else 0
        ctx['cost_total'] = summary['commission'] + summary['expense']
        ctx['margin'] = f"{ctx['margin']}%" if income else '—'
        ctx['margin_label'] = ctx['margin']
        ctx['expense_text'] = f"{ctx['expense_ratio']}%" if income else '—'
        total_spent = sum(b['spent'] for b in ctx['budgets']) or 1
        for b in ctx['budgets']:
            b['share'] = round(b['spent'] / total_spent * 100)
    else:
        annual = planner.annual_report(store, year)
        ctx['annual'] = annual
        ctx['annual_margin_text'] = f"{annual['margin']}%" if annual['income'] else '—'
        ctx['current_period'] = timezone.localdate().strftime('%Y-%m')
        active = [r for r in annual['rows'] if r['income'] or r['expense']][-6:]
        peak = max([r['income'] for r in active] + [1])
        ctx['last6'] = [{**r, 'h': max(4, round(r['income'] / peak * 100)) if r['income'] else 2, 'short': r['label'].replace('-р сар', '')} for r in active]
        ctx['growth'] = pct_change(active[-1]['income'], active[0]['income']) if len(active) > 1 and active[-1]['income'] else None
    return _render(request, 'market/seller/finance.html', ctx)


@extras_only
@seller_required
@require_POST
def budget_set(request):
    """A monthly limit for one expense category; 0 removes it."""
    period = _period(request)
    try:
        limit = int(request.POST.get('limit', '0') or 0)
        planner.set_budget(_store(request), request.POST.get('category', ''), limit)
        messages.success(request, 'Төсөв хадгалагдлаа.')
    except (ValueError, ServiceError) as e:
        messages.error(request, str(e) if isinstance(e, ServiceError) else 'Төсвийн дүн буруу байна.')
    return redirect(f"{reverse('market:seller_finance')}?tab=costs&period={period}")


@extras_only
@seller_required
@require_POST
def finance_delete(request, kind, pk):
    store = _store(request)
    if kind == 'expense':
        get_object_or_404(Expense, pk=pk, store=store).delete()
    elif kind == 'income':
        obj = get_object_or_404(Income, pk=pk, store=store, source=Income.MANUAL)  # sales can not be deleted by hand
        obj.delete()
    target = request.POST.get('next') or ''
    if not target or not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = reverse('market:seller_finance')
    return redirect(target)


@extras_only
@seller_required
@require_POST
def report_save(request):
    period = _period(request)
    save_report(_store(request), period)
    messages.success(request, f'{period} сарын тайлан хадгалагдлаа.')
    return redirect(f"/seller/finance/?period={period}")


@extras_only
@seller_required
def finance_csv(request):
    store = _store(request)
    period = _period(request)
    start, end = month_bounds(period)
    rows = [[d.date, 'Орлого', d.get_source_display(), d.amount, d.commission, d.note] for d in Income.objects.filter(store=store, date__gte=start, date__lt=end).order_by('date')]
    rows += [[e.date, 'Зарлага', e.get_category_display(), e.amount, 0, e.note] for e in Expense.objects.filter(store=store, date__gte=start, date__lt=end).order_by('date')]
    rows.sort(key=lambda r: r[0])
    s = finance_summary(store, period)
    rows += [[], ['', 'Нийт орлого', '', s['income']], ['', 'Нийт шимтгэл', '', s['commission']], ['', 'Нийт зарлага', '', s['expense']], ['', 'Цэвэр ашиг', '', s['net_profit']]]
    body = csv_response_rows(['Огноо', 'Төрөл', 'Ангилал', 'Дүн', 'Шимтгэл', 'Тайлбар'], rows)
    resp = HttpResponse(body, content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="finance-{store.slug}-{period}.csv"'
    return resp


@seller_required
def profile(request):
    """The person behind the shop: their name and password (the shop itself is under "Дэлгүүр")."""
    seller = request.user.seller
    kind = request.POST.get('kind')
    info = SellerProfileForm(request.POST if kind == 'info' else None, instance=seller)
    password = PasswordChangeForm(request.user, request.POST if kind == 'password' else None)
    for f in password.fields.values():
        f.widget.attrs['class'] = 'fld'
    password.fields['new_password1'].help_text = 'Хамгийн багадаа 6 тэмдэгт, зөвхөн тооноос бүрдэхгүй байх.'
    if request.method == 'POST':
        if kind == 'info' and info.is_valid():
            info.save()
            request.user.first_name = info.cleaned_data['full_name'][:150]
            request.user.save(update_fields=['first_name'])
            messages.success(request, 'Өөрчлөлт хадгалагдлаа.')
            return redirect('market:seller_profile')
        if kind == 'password' and password.is_valid():
            user = password.save()
            update_session_auth_hash(request, user)  # stay signed in after the change
            messages.success(request, 'Нууц үг солигдлоо.')
            return redirect('market:seller_profile')
    return _render(request, 'market/seller/profile.html', {'store': seller.store, 'seller': seller, 'info': info, 'password': password})


@extras_only
@seller_required
def settlements(request):
    """What the platform holds for the shop, what is ready to be paid out, and what was already transferred."""
    store = _store(request)
    entries = Payout.objects.filter(store=store, settlement__isnull=True).select_related('sub_order__order').order_by('-created_at')
    balance = sum(e.amount for e in entries)
    return _render(request, 'market/seller/settlements.html', {
        'store': store, 'held': held_for(store), 'balance': balance, 'entries': entries,
        'history': store.settlements.all()[:20], 'transferred': sum(x.amount for x in store.settlements.all()),
    })
