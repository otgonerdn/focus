from urllib.parse import quote, urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import customer_required, extras_only
from .forms import CheckoutForm, ReviewForm
from .locations import CAPITAL, UB_DISTRICTS, compose_address, is_region, zone_of
from .models import (
    LIVE_STATUSES, Category, Favourite, Order, OrderSource, PaymentMethod, PaymentStatus, PlatformSettings, Product, Store, StoreStatus,
    SubOrder, SubStatus,
)
from .trust import trust_of
from .services import (
    SORTS, CartService, ServiceError, advance_sub_order, cancel_unpaid, filter_products, mark_paid, market_products,
    order_tab, payment_options, place_order, receipt_of, report_transfer, reviewable_items,
    submit_review, suggestions, zone_summary, demo_gateway_on, TRANSFER_HOLD_HOURS, receivable,
    receive_sub_order,
)

PAGE_SIZE = 20
STEPS = [(1, 'Сагс'), (2, 'Хаяг, төлбөр'), (3, 'Баталгаажилт')]
BANKS = ['Khan', 'Golomt', 'TDB', 'SocialPay']
FLOW = [(SubStatus.PENDING, 'Шинэ'), (SubStatus.PACKED, 'Баглаж байна'), (SubStatus.SHIPPED, 'Хүргэлтэнд гарсан'), (SubStatus.COMPLETED, 'Хүлээн авсан')]
FLOW_INDEX = {key: i for i, (key, _) in enumerate(FLOW)}


def _with_stage(order):
    """Sub-orders of an order, each with `stage_index` for the timeline."""
    subs = list(order.sub_orders.all())
    for s in subs:
        s.stage_index = FLOW_INDEX.get(s.status, 0)
    return subs


HELP = [
    ('Худалдан авагчид', 'shopping-bag', [
        ('Хэрхэн захиалах вэ?', 'Бараагаа сагсанд хийж, «Захиалах» дарна. Нэвтэрч, хүргэлтийн хаягаа оруулаад дансаар шилжүүлнэ эсвэл хүргэлтээр бэлнээр төлнө. Олон дэлгүүрийн бараа авсан ч шилжүүлэг нэг удаа.'),
        ('Дэлгүүр бүр тусдаа хүргэдэг үү?', 'Тийм. Захиалга дэлгүүрээр хуваагдаж, дэлгүүр бүр өөрийн барааг тусад нь баглаж хүргэнэ. Хүргэлтийн үнэ дэлгүүр бүрт өөр байж болно, тодорхой дүнгээс дээш бол үнэгүй.'),
        ('Захиалгаа хэрхэн хянах вэ?', 'Нэвтэрч «Миний захиалга» хэсэгт захиалга бүрийн явц (шинэ, баглаж байна, хүргэлтэнд, хүлээн авсан) харагдана. Чатаар захиалсан бол борлуулагчийн илгээсэн холбоосыг нээнэ.'),
        ('Үнэлгээ хэзээ бичиж болох вэ?', 'Бараагаа хүлээн авсан гэж баталгаажуулсны дараа, төлсөн захиалга бүр дээр нэг удаа.'),
        ('Төлбөрөө хийгээгүй бол?', 'Дансаар шилжүүлэх захиалга 24 цагийн дотор төлөгдөөгүй бол цуцлагдаж бараа нөөцөд буцаж орно. Бэлнээр төлөх захиалга баглаж эхлэхээс өмнө цуцлагдана.'),
        ('Баримтаа хаанаас авах вэ?', 'Төлөгдсөн (эсвэл бэлнээр төлөх) захиалгын хуудас дээрх «Баримт харах» товчоор. Дэлгүүр НӨАТ төлөгч бол үнэд орсон НӨАТ тусад нь харагдана.'),
    ]),
    ('Борлуулагчид', 'store', [
        ('Дэлгүүрээ хэрхэн нээх вэ?', '«Дэлгүүр нээх» хэсгээс бүртгүүлж дэлгүүрээ үүсгэнэ. Админ баталгаажуулсны дараа бараа зах дээр харагдана. Баталгаажтал бараагаа бэлдэж болно.'),
        ('Платформын шимтгэл хэд вэ?', 'Барааны дүнгээс шимтгэл суутгана (нийтлэг 2.5%). Хүргэлтийн төлбөр бүхлээрээ танд очно. Захиалга бүр дээр «танд ирэх дүн» харагдана.'),
        ('Цэвэр ашиг хэрхэн бодогдох вэ?', 'Цэвэр ашиг = нийт орлого − платформын шимтгэл − нийт зарлага. Орлого төлбөр төлөгдмөгц автоматаар бүртгэгдэнэ, зарлагаа «Санхүү» хэсэгт өөрөө нэмнэ.'),
        ('Захиалгыг хэрхэн боловсруулах вэ?', '«Захиалга» хэсэгт төлөгдсөн захиалгыг «Баглаж эхлэх», дараа нь «Хүргэлтэнд гаргах» гэж шилжүүлнэ. Худалдан авагч хүлээн авсан гэж баталгаажуулснаар дуусна. Хүргэлтийн хуудсыг хэвлэж болно.'),
        ('Чатаар ирсэн захиалгыг яах вэ?', '«Чат захиалга» хэсэгт бараа, худалдан авагчийн мэдээллээ оруулбал төлбөрийн холбоос үүснэ. Холбоосыг чатаар илгээхэд худалдан авагч дансаар шилжүүлж, хүлээн авсан гэж баталгаажуулна. Бүртгэл шаардахгүй.'),
        ('Итгэлцлийн оноо юунаас хамаарах вэ?', 'Илгээлтийн хурд (40%), хоцруулаагүй байх (30%), үнэлгээ (30%). 3-аас дээш төлөгдсөн захиалгатай дэлгүүрт оноо гарна. Төлөгдсөн захиалгаа 72 цагаас илүү баглаагүй бол оноо буурна.'),
        ('Нөөцийн таамаг хэрхэн бодогдох вэ?', 'Сүүлийн 30 хоногт өдөрт дунджаар хэд зарагдсанаар үлдэгдлийг хуваана. 14 хоногоос бага үлдсэн бол самбар дээр сануулна.'),
        ('Ажлын төлөвлөгөө юунд хэрэгтэй вэ?', 'Долоо хоног бүрийн ажил, өдөр тутмын дадлаа хянаж, долоо хоногийг хадгалан архивлана. Гүйцэтгэлийн хувь «Архив» хэсэгт үлдэнэ.'),
    ]),
]


@extras_only
def help_page(request):
    """How buying and selling work; opens inside the seller center for sellers and inside the shop for everyone else."""
    in_seller = hasattr(request.user, 'seller') and request.GET.get('from') == 'seller'
    ctx = {'sections': HELP, 'layout': 'market/seller/base.html' if in_seller else 'market/base.html'}
    if in_seller:
        from .views_seller import _render
        ctx['store'] = request.user.seller.store
        return _render(request, 'market/help.html', ctx)
    return render(request, 'market/help.html', ctx)


def not_found(request, exception=None):
    return render(request, 'market/404.html', status=404)


def server_error(request):
    """`handler500`: a friendly Mongolian page instead of Django's English, trace-showing default."""
    return render(request, 'market/500.html', status=500)


def _category_counts(scope, selected_slug):
    """Parent categories (and the children of the selected one) with how many goods of `scope` each holds."""
    leaf = {r['category_id']: r['n'] for r in scope.order_by().values('category_id').annotate(n=Count('id', distinct=True))}
    nodes = list(Category.objects.select_related('parent').order_by('sort', 'name'))
    by_id = {c.pk: c for c in nodes}
    parent_count: dict[int, int] = {}
    for cid, n in leaf.items():
        c = by_id.get(cid)
        if c is None:
            continue
        root = c.parent_id or c.pk
        parent_count[root] = parent_count.get(root, 0) + n
    selected = next((c for c in nodes if c.slug == selected_slug), None) if selected_slug else None
    cat_node = selected.parent if selected is not None and selected.parent_id else selected
    sub_node = selected if selected is not None and selected.parent_id else None
    parents = []
    for c in nodes:
        if c.parent_id is None and parent_count.get(c.pk):
            parents.append({'pk': c.pk, 'slug': c.slug, 'name': c.name, 'count': parent_count[c.pk], 'emoji': c.emoji, 'on': bool(cat_node and cat_node.pk == c.pk)})
    subs = []
    if cat_node is not None:
        for c in nodes:
            if c.parent_id == cat_node.pk and leaf.get(c.pk):
                c.count = leaf[c.pk]
                subs.append(c)
    return parents, cat_node, sub_node, subs, sum(leaf.values())


def _shops_ranked():
    """Active shops that have goods on sale, best sellers first."""
    return (
        Store.objects.filter(status=StoreStatus.ACTIVE)
        .annotate(
            n=Count('products', filter=Q(products__status='active'), distinct=True),
            sold_total=Sum('products__sold', filter=Q(products__status='active')),
        ).filter(n__gt=0).order_by('-sold_total', 'name')
    )


def _category_tiles(scope, cats):
    """Category cards with a sample photo (the best-selling item that has one)."""
    tiles = []
    for c in cats:
        in_cat = scope.filter(Q(category_id=c['pk']) | Q(category__parent_id=c['pk']))
        sample = in_cat.exclude(image='', image_url='').order_by('-sold').first() or in_cat.first()
        tiles.append({**c, 'sample': sample})
    return tiles


def _with_thumbs(shops, scope, n=3):
    """Each shop with photos of its best-selling goods (for the shop card) and how many goods are left beyond them."""
    out = []
    for shop in shops:
        goods = list(scope.filter(store=shop).exclude(image='', image_url='').order_by('-sold')[:n])
        shop.thumbs = goods
        shop.more = max(0, shop.n - len(goods))
        shop.stars = shop.rating()   # the average of «Бараа үнэлэх» on this shop's goods
        out.append(shop)
    return out


def home(request):
    """Landing page in the manner of Shoppy.mn: one full-width banner, the categories once as round icons, the newest
    goods, then the shops of the market (all approved by the admin); the way through the shop sits in the footer."""
    if request.GET:
        # Old search/filter links pointed at "/?..."; the listing has its own page now.
        return redirect(f"{reverse('market:catalog')}?{request.GET.urlencode()}")
    base = market_products()
    cats, *_ = _category_counts(base, '')
    in_stock = base.filter(stock__gt=0)
    cats = _category_tiles(in_stock, cats)   # each category shown with a real photo of its best-selling good
    steps = [
        (1, 'search', 'Хайж үзэх', 'Ангилал, үнээр шүүж, хайлтаар бараагаа ол.'),
        (2, 'shopping-bag', 'Сагслах', 'Олон дэлгүүрийн барааг нэг сагсанд хий.'),
        (3, 'truck', 'Захиалах', 'Хаяг, төлбөрийн хэлбэрээ сонгоод захиалгаа өг.'),
        (4, 'star', 'Хүлээн авах', 'Бараагаа авснаа баталгаажуулж, үнэлгээ бич.'),
    ]
    return render(request, 'market/shop/home.html', {
        'steps': steps, 'cats': cats,
        'arrivals': list(in_stock.order_by('-created_at')[:10]),
        'shops': _with_thumbs(_shops_ranked()[:9], in_stock),
        'hero_goods': list(in_stock.exclude(image='', image_url='').order_by('-sold')[:4]),
        'goods_total': base.count(),
    })


def _filter_chips(request, applied, active_store, cat_node, sub_node, fav_only):
    """What is filtered right now, each with the link that removes just that filter (the sort and the page stay out of it)."""
    params = {k: v for k, v in request.GET.items() if k not in ('page', 'sort')}

    def without(*keys):
        rest = {k: v for k, v in params.items() if k not in keys}
        return '?' + urlencode(rest) if rest else reverse('market:catalog')

    chips = []
    if applied['q']:
        chips.append((f'Хайлт: «{applied["q"]}»', without('q')))
    if applied['category']:
        node = sub_node or cat_node
        if node:
            chips.append((node.name, without('category')))
    # the shop is not a chip: its banner above the goods already names it and leads back to all goods
    if applied['min'] != '' or applied['max'] != '':
        lo = f"{applied['min']:,}" if applied['min'] != '' else '0'
        hi = f"{applied['max']:,}" if applied['max'] != '' else '∞'
        chips.append((f'Үнэ: {lo} – {hi} ₮', without('min', 'max')))
    if applied['in_stock']:
        chips.append(('Зөвхөн нөөцтэй', without('in_stock')))
    if applied['free']:
        chips.append(('Хүргэлт үнэгүй', without('free')))
    if fav_only:
        chips.append(('Дуртай бараа', without('fav')))
    return chips


def _store_options(base, params):
    """The shops of the filter as links (one shop at a time), each with how many goods it has under the other filters,
    the way Shoppy.mn lists categories and brands."""
    others = params.copy()
    others.pop('store', None)
    others.pop('page', None)
    goods, _ = filter_products(base, others)
    counts = {row['store__slug']: row['n'] for row in goods.order_by().values('store__slug').annotate(n=Count('id', distinct=True))}
    shops = list(Store.objects.filter(status=StoreStatus.ACTIVE).order_by('name'))
    chosen = params.get('store', '')
    for shop in shops:
        shop.count = counts.get(shop.slug, 0)
        shop.on = shop.slug == chosen
        shop.url = '?' + urlencode({**{k: v for k, v in others.items() if v}, 'store': shop.slug})
    rest = {k: v for k, v in others.items() if v}
    return shops, ('?' + urlencode(rest)) if rest else reverse('market:catalog')


def _in_stock_count(base, params):
    """How many goods are left under the other filters once only goods in stock are shown."""
    others = params.copy()
    others.pop('in_stock', None)
    goods, _ = filter_products(base, others)
    return goods.filter(stock__gt=0).count()


def catalog(request):
    """All goods with search, filters, sort and paging (optionally one shop's or the customer's favourites)."""
    customer = getattr(request.user, 'customer', None) if request.user.is_authenticated else None
    base = market_products()
    fav_only = request.GET.get('fav') == '1'
    if fav_only:
        if customer is None:
            return redirect(f"{reverse('market:login')}?next={quote(request.get_full_path())}")
        base = base.filter(favourited_by__customer=customer)

    active_store = None
    store_slug = (request.GET.get('store') or '').strip()
    if store_slug:
        active_store = Store.objects.filter(slug=store_slug, status=StoreStatus.ACTIVE).first()
        if active_store is None:
            messages.info(request, 'Ийм дэлгүүр олдсонгүй. Бүх дэлгүүрийн бараа харуулж байна.')
            return redirect('market:catalog')
    scope = base.filter(store=active_store) if active_store else base

    filtered, applied = filter_products(scope, request.GET)
    searching = bool(
        applied['q'] or applied['category'] or applied['store'] or applied['min'] != '' or applied['max'] != ''
        or applied['in_stock'] or applied['free'] or fav_only
    )
    page = Paginator(filtered, PAGE_SIZE).get_page(request.GET.get('page'))

    filter_cats, cat_node, sub_node, sub_nodes, scope_total = _category_counts(scope, applied['category'])
    best_ids = set(market_products().filter(sold__gt=0).order_by('-sold').values_list('pk', flat=True)[:3])
    for p in page.object_list:
        p.is_best = p.pk in best_ids

    keep = {}
    for key in ('q', 'store', 'min', 'max'):
        if applied.get(key) not in ('', None):
            keep[key] = applied[key]
    for key in ('in_stock', 'free'):
        if applied.get(key):
            keep[key] = '1'
    if fav_only:
        keep['fav'] = '1'
    chips = _filter_chips(request, applied, active_store, cat_node, sub_node, fav_only)
    store_options, all_stores_url = _store_options(base, request.GET)
    in_stock_count = _in_stock_count(scope, request.GET)
    # every sort order as a link: one click instead of opening a list and picking
    base_params = {k: v for k, v in request.GET.items() if k not in ('page', 'sort')}
    sort_links = [{'key': k, 'label': v[1], 'on': applied['sort'] == k, 'url': '?' + urlencode({**base_params, 'sort': k})} for k, v in SORTS.items()]
    keep_q = ''.join(f'&{k}={quote(str(v))}' for k, v in keep.items())
    keep_q_only = ('?' + keep_q[1:]) if keep_q else ''

    ctx = {
        'page': page, 'applied': applied, 'searching': searching, 'sorts': SORTS,
        'total': page.paginator.count, 'fav_only': fav_only, 'active_store': active_store,
        # the shop's stars = the average of «Бараа үнэлэх» on its goods (a view of the diagram's own data, not a new feature)
        'store_rating': active_store.rating() if active_store else None,
        'store_total': scope.count() if active_store else 0,
        'store_options': store_options, 'all_stores_url': all_stores_url, 'in_stock_count': in_stock_count,
        # a choice that would not change the goods shown only adds to what has to be read
        'show_stores': bool(applied['store']) or sum(1 for s in store_options if s.count) > 1,
        'show_in_stock': applied['in_stock'] or in_stock_count < page.paginator.count,
        'filter_cats': filter_cats, 'cat_node': cat_node, 'sub_node': sub_node, 'sub_nodes': sub_nodes,
        'chips': chips, 'sort_links': sort_links, 'scope_total': scope_total, 'keep': keep, 'keep_q': keep_q, 'keep_q_only': keep_q_only,
    }
    return render(request, 'market/shop/catalog.html', ctx)


@extras_only
def best_sellers(request):
    """Most sold goods across all shops, ranked."""
    ranked = market_products().filter(sold__gt=0).order_by('-sold', 'name')
    page = Paginator(ranked, PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'market/shop/best.html', {'page': page, 'rank_from': page.start_index()})


@extras_only
def stores(request):
    """Every verified shop with its goods count, sales and rating."""
    shops = list(_shops_ranked())
    for s in shops:
        s.stars = s.rating()
        s.trust = trust_of(s) if settings.FOCUS_EXTRAS else None
    return render(request, 'market/shop/stores.html', {'shops': shops})


def categories(request):
    """One category at a time (master and detail): the list of categories on the left, the chosen one on the right with
    its sub-categories. Few things on the screen at once, so nothing has to be kept in mind while choosing."""
    base = market_products()
    cats, *_ = _category_counts(base, '')
    chosen = next((c for c in cats if c['slug'] == request.GET.get('c')), cats[0] if cats else None)
    subs = []
    if chosen:
        for child in Category.objects.filter(parent_id=chosen['pk']).order_by('sort', 'name'):
            goods = base.filter(category=child)
            count = goods.count()
            if count:  # an empty sub-category would only lead to an empty page
                sample = goods.exclude(image='', image_url='').order_by('-sold').first()
                subs.append({'name': child.name, 'slug': child.slug, 'count': count, 'sample': sample})
    return render(request, 'market/shop/categories.html', {'cats': cats, 'chosen': chosen, 'subs': subs})


def _rating_distribution(product):
    """How many 5, 4, 3, 2 and 1 star reviews a product has, with each one's share of all."""
    counts = {row['rating']: row['n'] for row in product.reviews.values('rating').annotate(n=Count('id'))}
    total = sum(counts.values())
    return [{'stars': s, 'n': counts.get(s, 0), 'pct': round(counts.get(s, 0) * 100 / total) if total else 0} for s in (5, 4, 3, 2, 1)]


def product_detail(request, pk):
    product = get_object_or_404(market_products(), pk=pk)
    customer = getattr(request.user, 'customer', None) if request.user.is_authenticated else None
    in_cart = 0
    for line in CartService(request).lines():
        if line.product.pk == product.pk:
            in_cart = line.quantity
    room = max(0, product.stock - in_cart)
    if settings.FOCUS_EXTRAS:
        similar = market_products().filter(category=product.category).exclude(store=product.store).exclude(pk=product.pk)[:6]
    else:   # goods of the same category that can be bought now; a lone good takes its neighbours under the same parent
        others = market_products().filter(stock__gt=0).exclude(pk=product.pk).order_by('-sold')
        similar = list(others.filter(category=product.category)[:4])
        if not similar and product.category.parent_id:
            similar = list(others.filter(category__parent_id=product.category.parent_id)[:4])
    ctx = {
        'product': product, 'rating': product.rating(), 'in_cart': in_cart, 'room': room,
        'reviews': product.reviews.select_related('customer')[:20],
        'dist': _rating_distribution(product),
        'store_goods': market_products().filter(store=product.store).count(),
        'more': market_products().filter(store=product.store).exclude(pk=product.pk)[:6],
        'similar': similar,
        'is_fav': bool(customer and customer.favourites.filter(product=product).exists()),
        'trust': trust_of(product.store) if settings.FOCUS_EXTRAS else None,
        'crumb_cat': product.category.parent or product.category,
        'crumb_sub': product.category if product.category.parent_id else None,
    }
    return render(request, 'market/shop/product.html', ctx)


def store_page(request, slug):
    """The goods listing narrowed to one shop (the link of a shop in the market)."""
    store = get_object_or_404(Store, slug=slug, status=StoreStatus.ACTIVE)
    return redirect(f"{reverse('market:catalog')}?store={store.slug}")


@extras_only
@customer_required
@require_POST
def fav_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk)
    fav, created = Favourite.objects.get_or_create(customer=request.user.customer, product=product)
    if not created:
        fav.delete()
    target = request.POST.get('next') or ''
    if not target or not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = reverse('market:home')
    return redirect(target)


def suggest(request):
    return JsonResponse({'items': suggestions(request.GET.get('q', ''))})


# ---------------------------------------------------------------- cart


def cart_view(request):
    cart = CartService(request)
    return render(request, 'market/shop/cart.html', {'groups': cart.groups(), 'totals': cart.totals(), 'count': cart.count()})


def _cart_gate(request, fallback):
    """Only a signed-in customer has a cart (as in the use case diagram); anyone else is sent to sign in and back."""
    if request.user.is_authenticated and hasattr(request.user, 'customer'):
        return None
    target = request.POST.get('next') or ''
    if not target or not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = fallback
    if request.user.is_authenticated:
        messages.error(request, 'Сагс зөвхөн худалдан авагчийн эрхээр ажиллана.')
        return redirect(target)
    messages.info(request, 'Сагсанд бараа нэмэхийн тулд нэвтэрнэ үү.')
    return redirect_to_login(target)


@require_POST
def cart_add(request, pk):
    blocked = _cart_gate(request, reverse('market:product', args=[pk]))
    if blocked:
        return blocked
    cart = CartService(request)
    try:
        qty = int(request.POST.get('quantity', 1))
    except ValueError:
        qty = 1
    try:
        cart.add(pk, qty)
    except ServiceError as e:
        messages.error(request, str(e))
    else:
        if request.POST.get('buy_now') == '1':   # «Шууд авах»: straight on to «Бараа захиалах»
            return redirect('market:checkout')
        messages.success(request, 'Бараа сагсанд нэмэгдлээ.', extra_tags='cart')
    return redirect(request.POST.get('next') or 'market:cart')


@require_POST
def cart_update(request, pk):
    blocked = _cart_gate(request, reverse('market:cart'))
    if blocked:
        return blocked
    cart = CartService(request)
    action = request.POST.get('action')
    if action == 'remove':
        cart.remove(pk)
    else:
        try:
            cart.set_quantity(pk, int(request.POST.get('quantity', 1)))
        except ValueError:
            pass
    return redirect('market:cart')


# ---------------------------------------------------------------- checkout & payment


@customer_required
def checkout(request):
    cart = CartService(request)
    customer = request.user.customer
    groups = cart.groups()
    if not groups:
        messages.info(request, 'Сагс хоосон байна.')
        return redirect('market:home')
    options = payment_options(groups)
    enabled = [o['value'] for o in options if o['enabled']]
    initial = {
        'phone': customer.phone, 'region': customer.city if is_region(customer.city) else CAPITAL,
        'district': customer.district, 'khoroo': customer.khoroo, 'details': customer.building,
    }
    form = CheckoutForm(request.POST or None, initial=initial)
    chosen = request.POST.get('payment_method', '')   # «include» Төлбөр сонгох: nothing is chosen for the customer
    method_error = ''
    region = (request.POST.get('region') if request.method == 'POST' else initial['region']) or CAPITAL
    zone = zone_of(region if is_region(region) else CAPITAL)
    summary = zone_summary(groups, zone)
    for g in groups:
        g.fee_now = g.delivery_in(zone)
        g.serves = not summary['blocked'] or g.store.name not in summary['blocked']
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        if chosen not in enabled:
            method_error = 'Төлбөрийн хэлбэрээ сонгоно уу.'
        elif summary['blocked']:
            messages.error(request, f'Орон нутаг руу хүргэдэггүй дэлгүүр байна: {", ".join(summary["blocked"])}. Сагснаасаа хасах эсвэл Улаанбаатар хаяг сонгоно уу.')
        else:
            wanted = {line.product.pk: line.quantity for g in groups for line in g.lines}
            address = compose_address(d['region'], d['district'], d['khoroo'], d['details'])
            try:
                order = place_order(customer, wanted, d['phone'], address, d['note'], payment_method=chosen, region=d['region'])
            except ServiceError as e:
                messages.error(request, str(e))
            else:
                # remember the address for the next order
                customer.city, customer.district, customer.khoroo, customer.building = d['region'], d['district'], d['khoroo'], d['details']
                customer.save(update_fields=['city', 'district', 'khoroo', 'building'])
                cart.clear()
                if order.payment_method == PaymentMethod.COD:
                    messages.success(request, 'Захиалга бүртгэгдлээ. Бараагаа хүлээн авахдаа бэлнээр төлнө үү.')
                    return redirect('market:order_detail', order_number=order.order_number)
                return redirect('market:pay', order_number=order.order_number)
    return render(request, 'market/shop/checkout.html', {
        'form': form, 'groups': groups, 'summary': summary, 'steps': STEPS, 'options': options, 'chosen': chosen,
        'method_error': method_error, 'districts': UB_DISTRICTS,
    })


@customer_required
def pay(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, customer=request.user.customer)
    if order.payment_method == PaymentMethod.COD:
        return redirect('market:order_detail', order_number=order.order_number)
    return render(request, 'market/shop/pay.html', {
        'order': order, 'steps': STEPS, 'banks': BANKS, 'platform': PlatformSettings.load(), 'demo': demo_gateway_on(), 'hours': TRANSFER_HOLD_HOURS,
    })


@customer_required
@require_POST
def pay_confirm(request, order_number):
    """Demo gateway: stands in for the bank's callback. Only for orders paid with the demo method while it is enabled."""
    order = get_object_or_404(Order, order_number=order_number, customer=request.user.customer)
    try:
        if request.POST.get('result') == 'cancel':
            cancel_unpaid(order)
            messages.info(request, 'Захиалга цуцлагдаж, бараа нөөцөд буцаж орлоо.')
            return redirect('market:orders')
        if order.payment_method != PaymentMethod.QPAY or not demo_gateway_on():
            raise ServiceError('Энэ захиалгыг ийм хэлбэрээр төлөх боломжгүй.')
        mark_paid(order, reference=f'DEMO-{order.order_number}')
        messages.success(request, 'Төлбөр амжилттай хийгдлээ. Дэлгүүрүүд захиалгыг бэлтгэж эхэллээ.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:order_detail', order_number=order.order_number)


@customer_required
@require_POST
def pay_report(request, order_number):
    """The buyer says the bank transfer is done; the admin confirms it against the bank statement."""
    order = get_object_or_404(Order, order_number=order_number, customer=request.user.customer)
    try:
        report_transfer(order, request.POST.get('note', ''))
        # only the buyer's word so far: the order is paid once the admin finds the money («Төлбөр баталгаажуулах»)
        messages.success(request, 'Шилжүүлгийн мэдэгдэл хүлээн авлаа. Админ шалгаж баталгаажуулна.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:pay', order_number=order.order_number)


@customer_required
@require_POST
def order_cancel(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, customer=request.user.customer)
    try:
        cancel_unpaid(order)
        messages.info(request, 'Захиалга цуцлагдаж, бараа нөөцөд буцаж орлоо.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:order_detail', order_number=order.order_number)


# ---------------------------------------------------------------- private order link (orders taken in a chat)


def _link_order(token):
    """A chat order is reached through its secret token: the buyer has no account, the link is the proof."""
    return get_object_or_404(
        Order.objects.prefetch_related('sub_orders__items', 'sub_orders__store', 'sub_orders__delivery'),
        pay_token=token, source=OrderSource.CHAT,
    )


def order_link(request, token):
    order = _link_order(token)
    subs = _with_stage(order)
    can_cancel = order.payment_status == PaymentStatus.PENDING or (
        order.payment_status == PaymentStatus.COD and not order.sub_orders.exclude(status=SubStatus.PENDING).exists()
    )
    return render(request, 'market/shop/order_link.html', {
        'order': order, 'subs': subs, 'flow': FLOW, 'headline': _order_headline(order, subs), 'platform': PlatformSettings.load(),
        'hours': TRANSFER_HOLD_HOURS, 'can_cancel': can_cancel, 'live': order.payment_status in LIVE_STATUSES,
    })


@require_POST
def link_report(request, token):
    order = _link_order(token)
    try:
        report_transfer(order, request.POST.get('note', ''))
        messages.success(request, 'Шилжүүлгийн мэдэгдэл хүлээн авлаа. Админ шалгаж баталгаажуулна.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:order_link', token=token)


@require_POST
def link_received(request, token, sub_id):
    order = _link_order(token)
    sub = get_object_or_404(SubOrder, pk=sub_id, order=order)
    if sub.status != SubStatus.SHIPPED:
        messages.error(request, 'Энэ захиалга хүргэлтэнд гараагүй байна.')
    else:
        try:
            advance_sub_order(sub)
            messages.success(request, 'Хүлээн авсныг баталгаажууллаа. Баярлалаа!')
        except ServiceError as e:
            messages.error(request, str(e))
    return redirect('market:order_link', token=token)


@require_POST
def link_cancel(request, token):
    order = _link_order(token)
    try:
        cancel_unpaid(order)
        messages.info(request, 'Захиалга цуцлагдлаа.')
    except ServiceError as e:
        messages.error(request, str(e))
    return redirect('market:order_link', token=token)


def _receipt_page(request, order, back):
    if order.payment_status not in LIVE_STATUSES:
        raise Http404
    return render(request, 'market/shop/receipt.html', {'order': order, 'blocks': receipt_of(order), 'back': back})


@extras_only
@customer_required
def receipt(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, customer=request.user.customer)
    return _receipt_page(request, order, reverse('market:order_detail', args=[order.order_number]))


@extras_only
def link_receipt(request, token):
    order = _link_order(token)
    return _receipt_page(request, order, reverse('market:order_link', args=[token]))


# ---------------------------------------------------------------- orders & reviews


TABS = [('all', 'Бүгд'), ('pay', 'Төлөх'), ('ship', 'Хүргэгдэх'), ('receive', 'Хүлээн авах'), ('review', 'Үнэлэх')]
CORE_TABS = [t for t in TABS if t[0] != 'ship']   # no seller step in the diagram: nothing waits on «shipping»


@customer_required
def orders(request):
    customer = request.user.customer
    all_orders = list(
        Order.objects.filter(customer=customer).select_related('payment').prefetch_related('sub_orders__items', 'sub_orders__store', 'sub_orders__delivery')
    )
    tabs = {o.pk: order_tab(o, customer) for o in all_orders}
    tab_list = TABS if settings.FOCUS_EXTRAS else CORE_TABS
    counts = {key: 0 for key, _ in tab_list}
    counts['all'] = len(all_orders)
    for t in tabs.values():
        if t in counts:
            counts[t] += 1
    active = request.GET.get('tab', 'all')
    if active not in counts:
        active = 'all'
    shown = all_orders if active == 'all' else [o for o in all_orders if tabs[o.pk] == active]
    for o in shown:   # what waits on this order: pay / ship / receive / review, or nothing (done)
        o.tab = tabs[o.pk]
        o.goods = [i for sub in o.sub_orders.all() for i in sub.items.all()]
    page = Paginator(shown, 10).get_page(request.GET.get('page'))
    return render(request, 'market/shop/orders.html', {
        'orders': page.object_list, 'page': page, 'tabs': [(k, v, counts[k]) for k, v in tab_list], 'active': active,
    })


@customer_required
def order_detail(request, order_number):
    customer = request.user.customer
    order = get_object_or_404(
        Order.objects.prefetch_related('sub_orders__items', 'sub_orders__store', 'sub_orders__delivery'),
        order_number=order_number, customer=customer,
    )
    can_cancel = order.payment_status == PaymentStatus.PENDING or (
        order.payment_status == PaymentStatus.COD and not order.sub_orders.exclude(status=SubStatus.PENDING).exists()
    )
    subs = _with_stage(order)
    for s in subs:
        s.can_receive = receivable(s)
    return render(request, 'market/shop/order_detail.html', {
        'order': order, 'subs': subs, 'flow': FLOW, 'to_review': reviewable_items(order, customer), 'can_cancel': can_cancel,
        'status': _detail_status(order, subs), 'steps': _core_steps(order, subs),
        'goods_total': sum(s.sub_total for s in subs if s.status != SubStatus.CANCELLED),
        'delivery_total': sum(s.delivery_fee for s in subs if s.status != SubStatus.CANCELLED),
    })


def _detail_status(order, subs):
    """The order's state in words for the top of its page: (title, what to do next)."""
    live = [s for s in subs if s.status != SubStatus.CANCELLED]
    if order.payment_status == PaymentStatus.FAILED or not live:
        return ('Цуцлагдсан', 'Захиалга цуцлагдаж, бараа нөөцөд буцсан.')
    if order.awaiting_check:
        return ('Төлбөр шалгагдаж байна', 'Админ шилжүүлгийг баталгаажуулмагц барааг тань хүргэнэ.')
    if order.payment_status == PaymentStatus.PENDING:
        return ('Төлбөр хүлээгдэж байна', 'Төлбөрөө төлсний дараа барааг тань хүргэнэ.')
    if all(s.status == SubStatus.COMPLETED for s in live):
        return ('Хүлээн авсан', 'Бүх бараа хүлээн авагдсан. Бараагаа үнэлээрэй.')
    if settings.FOCUS_EXTRAS:
        stage = min(s.stage_index for s in live)
        return (FLOW[stage][1], 'Дэлгүүр захиалгыг тань бэлтгэж, хүргэнэ.')
    if order.payment_status == PaymentStatus.COD:
        return ('Хүлээн авахыг хүлээж байна', 'Барааг тань хүргэнэ. Хүлээн авахдаа бэлнээр төлж, баталгаажуулна уу.')
    return ('Хүлээн авахыг хүлээж байна', 'Барааг тань хүргэнэ. Хүлээн авмагц баталгаажуулна уу.')


def _core_steps(order, subs):
    """The diagram's order path, with dates: Захиалсан → (Төлөгдсөн) → Хүлээн авсан."""
    live = [s for s in subs if s.status != SubStatus.CANCELLED]
    paid_at = getattr(getattr(order, 'payment', None), 'paid_at', None)
    received = [d.delivered_at for s in live for d in [getattr(s, 'delivery', None)] if d and d.delivered_at]
    done = bool(live) and all(s.status == SubStatus.COMPLETED for s in live)
    steps = [('Захиалсан', order.created_at, True)]
    if order.payment_method != PaymentMethod.COD:
        steps.append(('Төлөгдсөн', paid_at, order.payment_status == PaymentStatus.PAID))
    steps.append(('Хүлээн авсан', max(received) if done and received else None, done))
    # the line to the next step is drawn as done only when that next step is done
    return [(label, when, ok, i + 1 < len(steps) and steps[i + 1][2]) for i, (label, when, ok) in enumerate(steps)]


@customer_required
@require_POST
def confirm_received(request, order_number, sub_id):
    customer = request.user.customer
    sub = get_object_or_404(SubOrder, pk=sub_id, order__order_number=order_number, order__customer=customer)
    if not receivable(sub):
        messages.error(request, 'Энэ захиалгыг одоо хүлээн авсан гэж тэмдэглэх боломжгүй.')
    else:
        try:
            receive_sub_order(sub)
            messages.success(request, 'Хүлээн авсныг баталгаажууллаа. Одоо бараагаа үнэлнэ үү.')
        except ServiceError as e:
            messages.error(request, str(e))
        else:   # «include» Бараа үнэлэх: straight to the rating
            return redirect(reverse('market:order_detail', args=[order_number]) + '#review')
    return redirect('market:order_detail', order_number=order_number)


@customer_required
@require_POST
def review_create(request, order_number):
    customer = request.user.customer
    order = get_object_or_404(Order, order_number=order_number, customer=customer)
    form = ReviewForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Үнэлгээ 1–5 хооронд байх ёстой.')
    else:
        try:
            submit_review(customer, order, form.cleaned_data['product_id'], form.cleaned_data['rating'], form.cleaned_data['comment'])
            messages.success(request, 'Үнэлгээ илгээгдлээ. Баярлалаа!')
        except ServiceError as e:
            messages.error(request, str(e))
    return redirect('market:order_detail', order_number=order_number)


# What the customer sees as the headline of the whole order: (icon, title, explanation, tone).
ORDER_HEADLINES = {
    'unpaid': ('qr-code', 'Төлбөр хүлээгдэж байна', 'Төлбөрөө төлсний дараа дэлгүүрүүд захиалгыг бэлдэж эхэлнэ.', 'amber'),
    'failed': ('circle-x', 'Захиалга цуцлагдсан', 'Төлбөр хийгдээгүй тул захиалга цуцлагдсан.', 'red'),
    'pending': ('clock-3', 'Захиалга хүлээн авсан', 'Дэлгүүр таны захиалгыг удахгүй баглаж эхэлнэ.', 'mk'),
    'packed': ('package', 'Баглаж байна', 'Дэлгүүр таны барааг илгээхэд бэлдэж байна.', 'mk'),
    'shipped': ('truck', 'Хүргэлтэнд гарсан', 'Илгээмж замдаа явж байна. Утсаа ойрхон байлгаарай.', 'mk'),
    'completed': ('circle-check', 'Хүргэгдсэн', 'Бүх бараа хүлээн авагдсан. Үнэлгээ үлдээгээрэй!', 'emerald'),
    'cancelled': ('circle-x', 'Цуцлагдсан', 'Дэлгүүр захиалгыг цуцалсан.', 'red'),
}


def _order_headline(order, subs):
    """The least advanced live parcel decides how far the order as a whole has got."""
    if order.payment_status == 'failed':
        key = 'failed'
    elif order.payment_status not in LIVE_STATUSES:
        key = 'unpaid'
    else:
        live = [s for s in subs if s.status != SubStatus.CANCELLED]
        key = min(live, key=lambda s: s.stage_index).status if live else 'cancelled'
    icon, title, text, tone = ORDER_HEADLINES[key]
    return {'key': key, 'icon': icon, 'title': title, 'text': text, 'tone': tone}
