from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.http import Http404
from django.shortcuts import redirect


def _guard(check, message, fallback, login_url=None):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), login_url)
            if not check(request.user):
                messages.error(request, message)
                return redirect(fallback)
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


customer_required = _guard(
    lambda u: hasattr(u, 'customer'), 'Энэ хэсэг зөвхөн худалдан авагчид зориулагдсан.', 'market:home',
)
seller_required = _guard(
    lambda u: hasattr(u, 'seller'), 'Борлуулагчийн эрх байхгүй байна. Эхлээд дэлгүүрээ нээнэ үү.', 'market:seller_register',
)
staff_required = _guard(lambda u: u.is_staff, 'Зөвхөн админд нээлттэй.', 'market:home', 'market:manage_login')


def extras_only(view):
    """Optional features: a 404 unless FOCUS_EXTRAS is on (read per request, so tests can switch it)."""
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not getattr(settings, 'FOCUS_EXTRAS', False):
            raise Http404
        return view(request, *args, **kwargs)

    return wrapped
