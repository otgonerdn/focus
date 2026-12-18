from django.conf import settings
from django.utils.functional import SimpleLazyObject

from .models import Category, Product, ProductStatus, StoreStatus
from .services import CartService


def _menu_categories():
    """The «Ангилал» menu: only categories that hold goods on the market (an empty one would only lead to an empty
    page), each top category with its non-empty sub-categories in `shown`."""
    used = set(Product.objects.filter(status=ProductStatus.ACTIVE, store__status=StoreStatus.ACTIVE)
               .values_list('category_id', flat=True).distinct())
    roots = []
    for c in Category.objects.filter(parent=None).prefetch_related('children').order_by('sort', 'name'):
        c.shown = [k for k in c.children.all() if k.pk in used]
        if c.shown or c.pk in used:
            roots.append(c)
    return roots


def shop(request):
    """Things every page of the shop needs: the cart badge, the category menu, who is signed in."""
    cart_count = 0
    if not request.path.startswith(('/admin/', '/static/')):
        try:
            cart_count = CartService(request).count()
        except Exception:  # a broken cart must never take the whole page down
            cart_count = 0
    user = request.user
    fav_ids = set()
    customer = getattr(user, 'customer', None) if user.is_authenticated else None
    if customer and not request.path.startswith(('/admin/', '/static/')):
        fav_ids = set(customer.favourites.values_list('product_id', flat=True))
    match = getattr(request, 'resolver_match', None)
    return {
        'extras': getattr(settings, 'FOCUS_EXTRAS', False),
        'nav': match.url_name if match else '',  # highlights the current page in the menus
        'fav_ids': fav_ids,
        'cart_count': cart_count,
        'menu_categories': SimpleLazyObject(_menu_categories),   # worked out only on pages that show the menu
        'me_customer': getattr(user, 'customer', None) if user.is_authenticated else None,
        'me_seller': getattr(user, 'seller', None) if user.is_authenticated else None,
    }
