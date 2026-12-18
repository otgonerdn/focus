from django.conf import settings
from django.contrib import messages
from django.http import Http404
from django.db.models import Count, Case, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from django.contrib.auth import login

from .decorators import extras_only, staff_required
from .forms import AdminLoginForm
from .models import Category, Order, PaymentMethod, PaymentStatus, PlatformSettings, ProductStatus, Settlement, Store, StoreStatus
from .services import (
    ServiceError, cancel_unpaid, check_login_rate_limit, commission_of, confirm_transfer, delete_category, money_axis,
    platform_stats, record_login_failure, record_login_success, sales_by_category, sales_by_day, save_category,
    settle_store, store_balances,
)
from .trust import watchlist
from .templatetags.market_extras import money as money_text


def login_view(request):
    """The admin's own sign-in, in the shop's look; afterwards straight to the platform home."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('market:manage')
    form = AdminLoginForm(request.POST or None)
    if request.method == 'POST':
        key = (request.POST.get('username') or 'admin').strip().lower()
        try:
            check_login_rate_limit(key)
        except ServiceError as e:
            form.add_error(None, str(e))
        else:
            if form.is_valid():
                record_login_success(key)
                login(request, form.cleaned_data['user'])
                nxt = request.POST.get('next') or ''
                return redirect(nxt if nxt.startswith('/manage/') else 'market:manage')
            record_login_failure(key)
    return render(request, 'market/manage/login.html', {'form': form, 'next': request.GET.get('next', '')})


@staff_required
def dashboard(request):
    settings_obj = PlatformSettings.load()
    # shops waiting for approval first: that is the admin's first job (use case "approve or close a shop")
    order = Case(When(status=StoreStatus.PENDING, then=Value(0)), When(status=StoreStatus.ACTIVE, then=Value(1)), default=Value(2), output_field=IntegerField())
    stores = Store.objects.select_related('seller').annotate(goods=Count('products', filter=Q(products__status=ProductStatus.ACTIVE), distinct=True)).order_by(order, 'name')
    stats = platform_stats()
    top = max((r['gmv'] or 0 for r in stats['by_store']), default=0) or 1
    for r in stats['by_store']:
        r['pct'] = round((r['gmv'] or 0) * 100 / top)
    if not settings.FOCUS_EXTRAS:
        # the diagram's admin: figures, the waiting shops, one shops table that carries the sales, the latest orders
        sales = {r['store__id']: r['gmv'] or 0 for r in stats['by_store']}
        all_rows = sorted(
            ({'store': s, 'gmv': sales.get(s.pk, 0), 'pct': round(sales.get(s.pk, 0) * 100 / top)} for s in stores),
            key=lambda r: (-r['gmv'], r['store'].name),
        )
        # the shops table has tabs: all / active / waiting / closed, each with its count
        tabs = [('all', 'Бүгд', len(all_rows)),
                (StoreStatus.ACTIVE, 'Идэвхтэй', sum(1 for r in all_rows if r['store'].status == StoreStatus.ACTIVE)),
                (StoreStatus.PENDING, 'Хүлээгдэж буй', sum(1 for r in all_rows if r['store'].status == StoreStatus.PENDING)),
                (StoreStatus.BLOCKED, 'Хаагдсан', sum(1 for r in all_rows if r['store'].status == StoreStatus.BLOCKED))]
        show = request.GET.get('show', 'all')
        if show not in {t[0] for t in tabs}:
            show = 'all'
        shop_rows = all_rows if show == 'all' else [r for r in all_rows if r['store'].status == show]
        total_stores = len(stores)
        kpis = [
            ('Нийт борлуулалт', money_text(stats['gmv']), 'төлөгдсөн захиалгаар', False, 'wallet', 'bg-mk-soft text-mk'),
            ('Төлөгдсөн захиалга', stats['paid_orders'], f"нийт {stats['orders']} захиалгаас", False, 'circle-check', 'bg-emerald-50 text-emerald-600'),
            ('Идэвхтэй дэлгүүр', stats['stores_active'], f'нийт {total_stores} дэлгүүрээс', False, 'store', 'bg-sky-50 text-sky-600'),
            ('Баталгаажуулах дэлгүүр', stats['stores_pending'], 'дэлгүүр хүлээгдэж байна' if stats['stores_pending'] else 'хүсэлт алга', bool(stats['stores_pending']), 'shield-check', 'bg-indigo-50 text-indigo-600'),
        ]
        week = sales_by_day(7)
        axis = money_axis(max(d['gmv'] for d in week))
        for d in week:  # bar heights against the round top gridline, not against the best day
            d['h'] = f"{d['gmv'] * 100 / axis[-1]['value']:.2f}" if axis else '0'
        return render(request, 'market/manage/home.html', {
            'stats': stats, 'stores': stores, 'kpis': kpis, 'shop_rows': shop_rows, 'tabs': tabs, 'show': show,
            'axis': [{'value': t['value'], 'pct': f"{t['pct']:.2f}"} for t in axis], 'week_total': sum(d['gmv'] for d in week),
            'pending': [s for s in stores if s.status == StoreStatus.PENDING],
            'week': week, 'categories': sales_by_category(),
            # «Төлбөр баталгаажуулах»: transfers not yet seen in the bank statement, the reported ones first
            'transfers': Order.objects.filter(payment_method=PaymentMethod.TRANSFER, payment_status=PaymentStatus.PENDING)
                              .select_related('customer', 'payment').order_by('-payment__reported_at', 'created_at'),
        })
    return render(request, 'market/manage/dashboard.html', {
        'stats': stats, 'settings_obj': settings_obj, 'stores': stores,
        'example_fee': commission_of(100000, settings_obj.commission_rate),
        'recent': Order.objects.select_related('customer').order_by('-created_at')[:8],
        'transfers': Order.objects.filter(payment_method=PaymentMethod.TRANSFER, payment_status=PaymentStatus.PENDING)
                          .select_related('customer', 'payment').order_by('-payment__reported_at', 'created_at'),
        'balances': store_balances(), 'watchlist': watchlist() if settings.FOCUS_EXTRAS else [],
        'settlements': Settlement.objects.select_related('store')[:8],
    })


@staff_required
@require_POST
def store_status(request, pk):
    store = get_object_or_404(Store, pk=pk)
    new = request.POST.get('status')
    if not settings.FOCUS_EXTRAS and store.status == StoreStatus.BLOCKED and new == StoreStatus.ACTIVE:
        raise Http404   # the diagram's admin only closes a shop; opening a closed one again is an optional feature
    if new in StoreStatus.values:
        store.status = new
        store.save(update_fields=['status'])
        messages.success(request, f'«{store.name}» дэлгүүрийн төлөв: {store.get_status_display()}')
    return redirect('market:manage')


@staff_required
@require_POST
def commission(request):
    try:
        rate = float(request.POST.get('rate', ''))
        if not 0 <= rate <= 100:
            raise ValueError
    except ValueError:
        messages.error(request, 'Шимтгэл 0-100 хооронд байна.')
        return redirect('market:manage')
    s = PlatformSettings.load()
    s.commission_rate = rate
    s.save()
    messages.success(request, f'Платформын шимтгэл {rate}% боллоо. Шинэ захиалгад хамаарна.')
    return redirect('market:manage')


@staff_required
@require_POST
def bank_settings(request):
    """The platform account buyers transfer to; without it the bank-transfer option is not offered."""
    s = PlatformSettings.load()
    s.bank_name = request.POST.get('bank_name', '').strip()[:60]
    s.bank_account = request.POST.get('bank_account', '').strip()[:40]
    s.bank_holder = request.POST.get('bank_holder', '').strip()[:120]
    s.save()
    messages.success(request, 'Дансны мэдээлэл хадгалагдлаа.')
    return redirect('market:manage')


@staff_required
@require_POST
def confirm_transfer_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        confirm_transfer(order)
        messages.success(request, f'{order.order_number}: шилжүүлэг баталгаажлаа.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:manage')


@staff_required
@require_POST
def cancel_order_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        cancel_unpaid(order, reason=request.POST.get('reason', '').strip())
        messages.info(request, f'{order.order_number}: захиалга цуцлагдлаа, бараа нөөцөд буцлаа.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:manage')


@staff_required
@require_POST
def settle(request, pk):
    store = get_object_or_404(Store, pk=pk)
    try:
        s = settle_store(store, request.POST.get('reference', ''), request.POST.get('note', ''))
        messages.success(request, f'«{store.name}»: тооцоо хийгдлээ ({s.amount:,} ₮).')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:manage')


# ---------------------------------------------------------------- categories


@staff_required
def categories(request):
    """The shared category tree of the whole market: add, rename, reorder, remove."""
    on_sale = {'status': ProductStatus.ACTIVE, 'store__status': StoreStatus.ACTIVE}   # what the site shows
    roots = list(Category.objects.filter(parent=None).prefetch_related('children', 'products').order_by('sort', 'name'))
    for r in roots:
        r.direct_goods = r.products.count()   # every good, hidden ones too: decides whether it may be removed
        r.kids = list(r.children.all())
        for k in r.kids:
            k.goods = k.products.filter(**on_sale).count()
            k.removable = not k.products.exists()
        r.goods = r.products.filter(**on_sale).count() + sum(k.goods for k in r.kids)
        r.removable = not r.kids and r.direct_goods == 0   # the same rule as delete_category: no goods, no children
    edit = None
    if request.GET.get('edit'):
        edit = Category.objects.filter(pk=request.GET['edit']).select_related('parent').first()
    return render(request, 'market/manage/categories.html', {
        'roots': roots, 'edit': edit, 'total': Category.objects.count(),
    })


@staff_required
@require_POST
def category_save(request):
    pk = request.POST.get('pk')
    category = Category.objects.filter(pk=pk).first() if pk else None
    try:
        saved = save_category(
            request.POST.get('name', ''), request.POST.get('emoji', ''), request.POST.get('parent') or None,
            request.POST.get('sort') or 0, category=category,
        )
        messages.success(request, f'«{saved.name}» ангилал хадгалагдлаа.')
    except (ServiceError, ValueError) as e:
        messages.error(request, str(e) if isinstance(e, ServiceError) else 'Эрэмбийг тоогоор оруулна уу.')
        return redirect(f"{reverse('market:manage_categories')}{'?edit=' + pk if pk else ''}")
    return redirect('market:manage_categories')


@staff_required
@extras_only
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    try:
        delete_category(category)
        messages.success(request, f'«{category.name}» ангилал устгагдлаа.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:manage_categories')
