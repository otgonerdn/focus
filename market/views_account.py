from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import customer_required
from .forms import OpenStoreForm, PhoneLoginForm, ProfileForm, RegisterForm, SellerRegisterForm
from .services import (
    CartService, ServiceError, check_login_rate_limit, normalize_phone, open_store_for, record_login_failure,
    record_login_success, recent_login_attempts, register_customer, register_seller,
)


def _next(request, default='market:home'):
    target = request.POST.get('next') or request.GET.get('next') or ''
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return target
    return default


def _signin(request, user):
    login(request, user)
    CartService(request).merge_session_into_db()


def login_view(request):
    if request.user.is_authenticated:
        return redirect(_next(request))
    form = PhoneLoginForm(request.POST or None)
    if request.method == 'POST':
        key = normalize_phone(request.POST.get('phone', '')) or 'login'
        try:
            check_login_rate_limit(key)
        except ServiceError as e:
            form.add_error(None, str(e))
        else:
            if form.is_valid():
                record_login_success(key)
                _signin(request, form.cleaned_data['user'])
                if request.user.is_staff and not request.POST.get('next'):
                    return redirect('market:manage')
                return redirect(_next(request, 'market:seller' if hasattr(request.user, 'seller') and not hasattr(request.user, 'customer') else 'market:home'))
            record_login_failure(key)
    return render(request, 'market/account/login.html', {'form': form, 'next': request.GET.get('next', '')})


def register_view(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            customer = register_customer(form.cleaned_data['phone'], form.cleaned_data['full_name'], form.cleaned_data['password'])
        except ServiceError as e:
            form.add_error(None, str(e))
        else:
            _signin(request, customer.user)
            messages.success(request, 'Тавтай морил! Бүртгэл амжилттай үүслээ.')
            return redirect(_next(request))
    return render(request, 'market/account/register.html', {'form': form, 'next': request.GET.get('next', '')})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('market:home')


@customer_required
def profile(request):
    history = recent_login_attempts(request.user.username)
    if not settings.FOCUS_EXTRAS:
        # no use case edits a name or an address: the address is asked and kept at checkout (UC4a), so nothing is saved here
        return render(request, 'market/account/profile.html', {'login_history': history})
    form = ProfileForm(request.POST or None, instance=request.user.customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        request.user.first_name = form.cleaned_data['full_name'][:150]
        request.user.save(update_fields=['first_name'])
        messages.success(request, 'Өөрчлөлт хадгалагдлаа.')
        return redirect('market:profile')
    return render(request, 'market/account/profile.html', {'form': form, 'login_history': history})


def seller_register(request):
    """Open a shop. A signed-in person keeps the same login; a new person gets an account together with the shop."""
    if request.user.is_authenticated:
        if hasattr(request.user, 'seller'):
            return redirect('market:seller')
        form = OpenStoreForm(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            try:
                open_store_for(request.user, form.cleaned_data['store_name'])
            except ServiceError as e:
                form.add_error(None, str(e))
            else:
                messages.success(request, 'Дэлгүүр амжилттай үүслээ. Админ баталгаажуулсны дараа бараа нийтэд харагдана.')
                return redirect('market:seller')
        return render(request, 'market/seller/register.html', {'form': form, 'signed_in': True})
    form = SellerRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        try:
            seller = register_seller(d['phone'], d['full_name'], d['password'], d['store_name'])
        except ServiceError as e:
            form.add_error(None, str(e))
        else:
            _signin(request, seller.user)
            messages.success(request, 'Дэлгүүр амжилттай үүслээ. Админ баталгаажуулсны дараа бараа нийтэд харагдана.')
            return redirect('market:seller')
    return render(request, 'market/seller/register.html', {'form': form, 'signed_in': False})
