import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def mnt(value):
    """4090000 -> 4,090,000₮"""
    try:
        return f'{int(value):,}₮'
    except (TypeError, ValueError):
        return '—'


@register.filter
def phone(value):
    s = ''.join(c for c in str(value or '') if c.isdigit())
    return f'{s[:4]} {s[4:]}' if len(s) == 8 else value


@register.simple_tag
def stars(avg, count=None):
    full = int(round(float(avg or 0)))
    out = ''.join('★' if i < full else '☆' for i in range(5))
    tail = f' <span class="muted">({count})</span>' if count is not None else ''
    return format_html('<span class="stars" aria-label="{} / 5">{}</span>{}', avg, out, format_html(tail) if tail else '')


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def status_class(value):
    return {
        'pending': 'tag-warn', 'packed': 'tag-info', 'shipped': 'tag-info', 'completed': 'tag-ok',
        'cancelled': 'tag-bad', 'paid': 'tag-ok', 'failed': 'tag-bad', 'active': 'tag-ok', 'blocked': 'tag-bad',
        'hidden': 'tag-bad',
    }.get(value, '')


@register.simple_tag
def icon(name, size=16, cls=''):
    """Inline lucide icon: {% icon 'search' 18 'text-slate-400' %}"""
    from .lucide_icons import ICONS

    body = ICONS.get(name, '')
    return format_html(
        '<svg xmlns="http://www.w3.org/2000/svg" width="{0}" height="{0}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="{1}" aria-hidden="true">{2}</svg>',
        size, cls, mark_safe(body),
    )


@register.filter
def money(value):
    """4090000 -> '4,090,000 ₮' (the format of the Next.js shop)."""
    try:
        return f'{int(round(float(value))):,} ₮'
    except (TypeError, ValueError):
        return '—'


@register.filter
def initial(value):
    return (str(value or '?').strip()[:1] or '?').upper()


@register.filter
def pct(value, total):
    try:
        return max(0, min(100, int(float(value) / float(total) * 100)))
    except (TypeError, ValueError, ZeroDivisionError):
        return 0


@register.filter
def num(value):
    """4090000 -> '4,090,000'"""
    try:
        return f'{int(round(float(value))):,}'
    except (TypeError, ValueError):
        return '—'


@register.simple_tag
def qr_svg(seed):
    """Deterministic example QR for the demo payment screen (not a real, scannable code)."""
    n = 17
    h = 0
    for ch in str(seed):
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF

    def nxt():
        nonlocal h
        h = (h * 1103515245 + 12345) & 0xFFFFFFFF
        return (h >> 16) & 1

    def finder(x, y):
        return (x < 7 and y < 7) or (x >= n - 7 and y < 7) or (x < 7 and y >= n - 7)

    def finder_on(x, y):
        fx = x - (n - 7) if x >= n - 7 else x
        fy = y - (n - 7) if y >= n - 7 else y
        return fx in (0, 6) or fy in (0, 6) or (2 <= fx <= 4 and 2 <= fy <= 4)

    cells = []
    for y in range(n):
        for x in range(n):
            on = finder_on(x, y) if finder(x, y) else nxt() == 1
            if on:
                cells.append(f'<rect x="{x}" y="{y}" width="1" height="1"/>')
    return mark_safe(
        f'<svg viewBox="0 0 {n} {n}" class="h-44 w-44 fill-slate-900 dark:fill-slate-100" aria-hidden="true" '
        f'shape-rendering="crispEdges">{"".join(cells)}</svg>'
    )


@register.filter
def compact(value):
    from ..charts import compact as _compact

    try:
        return _compact(float(value))
    except (TypeError, ValueError):
        return '—'


@register.filter
def abs_value(value):
    try:
        return abs(int(value))
    except (TypeError, ValueError):
        return value


@register.inclusion_tag('market/partials/gradient_donut.html')
def gradient_donut(a, b, center, size=224, uid='d'):
    """Two-segment donut of Bizflow: first value violet, second pink, text in the middle."""
    from ..charts import donut as _donut

    return {'d': _donut(float(a or 0), float(b or 0)), 'center': center, 'size': size, 'uid': uid}


@register.simple_tag
def asset(path):
    """A static file's URL that changes whenever the file changes, so a browser never keeps showing an old stylesheet."""
    found = finders.find(path)
    version = int(os.path.getmtime(found)) if found else 0
    return f'{static(path)}?v={version}'


# top-level category -> lucide icon (the database keeps an emoji for the admin form; the shop draws line icons)
CATEGORY_ICONS = {
    'apparel': 'shirt', 'shoes': 'footprints', 'bags': 'handbag', 'beauty': 'sparkles',
    'electronics': 'smartphone', 'home': 'house', 'food': 'apple',
}


@register.filter
def cat_icon(category):
    """Icon name of a category (a Category, or a dict with a "slug"); sub-categories take their parent's icon."""
    if isinstance(category, dict):
        slug = category.get('slug', '')
    else:
        root = getattr(category, 'parent', None) or category
        slug = getattr(root, 'slug', '')
    return CATEGORY_ICONS.get(slug, 'package')


@register.simple_tag(takes_context=True)
def pager_links(context, page):
    """The numbered links of a pager: 1 … 4 5 [6] 7 8 … 20, each keeping the other GET parameters."""
    request = context.get('request')
    params = request.GET.copy() if request is not None else None

    def url(n):
        if params is None:
            return f'?page={n}'
        q = params.copy()
        q['page'] = n
        return '?' + q.urlencode()

    links = []
    for n in page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1):
        if n == page.paginator.ELLIPSIS:
            links.append({'gap': True})
        else:
            links.append({'n': n, 'url': url(n), 'on': n == page.number})
    return {
        'links': links,
        'prev': url(page.previous_page_number()) if page.has_previous() else '',
        'next': url(page.next_page_number()) if page.has_next() else '',
    }
