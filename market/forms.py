from django.conf import settings
from django import forms
from django.contrib.auth import authenticate

from .models import Category, Customer, DeliveryTime, Expense, Income, Product, Seller, Store
from .locations import REGIONS
from .services import is_valid_phone, normalize_phone

INPUT = {'class': 'fld'}


class PhoneLoginForm(forms.Form):
    phone = forms.CharField(label='Утасны дугаар', max_length=16, widget=forms.TextInput(attrs={**INPUT, 'inputmode': 'numeric', 'autocomplete': 'username', 'placeholder': '9911 2233', 'data-check': 'phone', 'data-msg': '8 оронтой утасны дугаар оруулна уу.'}))
    password = forms.CharField(label='Нууц үг', widget=forms.PasswordInput(attrs={**INPUT, 'autocomplete': 'current-password', 'placeholder': '••••••'}))

    def clean(self):
        data = super().clean()
        phone, password = normalize_phone(data.get('phone', '')), data.get('password', '')
        if phone and password:
            user = authenticate(username=phone, password=password)
            if user is None:
                raise forms.ValidationError('Утасны дугаар эсвэл нууц үг буруу байна.')
            if not user.is_active:
                raise forms.ValidationError('Энэ бүртгэл идэвхгүй байна.')
            data['user'] = user
        return data


class AdminLoginForm(forms.Form):
    """The platform admin signs in with a user name on the shop's own look (not Django's English admin page)."""
    username = forms.CharField(label='Нэвтрэх нэр', max_length=150, widget=forms.TextInput(attrs={**INPUT, 'autocomplete': 'username', 'placeholder': 'admin'}))
    password = forms.CharField(label='Нууц үг', widget=forms.PasswordInput(attrs={**INPUT, 'autocomplete': 'current-password', 'placeholder': '••••••'}))

    def clean(self):
        data = super().clean()
        if data.get('username') and data.get('password'):
            user = authenticate(username=data['username'].strip(), password=data['password'])
            if user is None or not user.is_staff or not user.is_active:
                raise forms.ValidationError('Нэвтрэх нэр эсвэл нууц үг буруу байна.')
            data['user'] = user
        return data


class RegisterForm(forms.Form):
    full_name = forms.CharField(label='Нэр', max_length=120, widget=forms.TextInput(attrs={**INPUT, 'autocomplete': 'name', 'placeholder': 'Болд'}))
    phone = forms.CharField(label='Утасны дугаар', max_length=16, widget=forms.TextInput(attrs={**INPUT, 'inputmode': 'numeric', 'autocomplete': 'username', 'placeholder': '9911 2233', 'data-check': 'phone', 'data-msg': '8 оронтой утасны дугаар оруулна уу.'}))
    password = forms.CharField(label='Нууц үг', min_length=6, widget=forms.PasswordInput(attrs={**INPUT, 'autocomplete': 'new-password', 'placeholder': 'Хамгийн багадаа 6 тэмдэгт', 'data-msg': 'Нууц үг хамгийн багадаа 6 тэмдэгт байна.'}),
                               error_messages={'min_length': 'Нууц үг хамгийн багадаа 6 тэмдэгт байна.'})

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not is_valid_phone(phone):
            raise forms.ValidationError('8 оронтой утасны дугаар оруулна уу.')
        return normalize_phone(phone)


class SellerRegisterForm(RegisterForm):
    store_name = forms.CharField(label='Дэлгүүрийн нэр', max_length=80, widget=forms.TextInput(attrs={**INPUT, 'placeholder': 'Urban Style'}))


class OpenStoreForm(forms.Form):
    store_name = forms.CharField(label='Дэлгүүрийн нэр', max_length=80, widget=forms.TextInput(attrs={**INPUT, 'placeholder': 'Urban Style'}))


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['full_name', 'city', 'district', 'khoroo', 'building']
        widgets = {f: forms.TextInput(attrs=INPUT) for f in fields}
        labels = {'city': 'Аймаг, хот', 'district': 'Дүүрэг / сум', 'khoroo': 'Хороо / баг', 'building': 'Байр, орц, тоот'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['city'] = forms.ChoiceField(label='Аймаг, хот', choices=[(r, r) for r in REGIONS], widget=forms.Select(attrs=INPUT))


class CheckoutForm(forms.Form):
    """The delivery address is asked the way Mongolian addresses are written: aimag/city, district/sum, khoroo/bag, details."""

    phone = forms.CharField(label='Холбоо барих утас', max_length=16, widget=forms.TextInput(attrs={**INPUT, 'inputmode': 'numeric', 'placeholder': '9911 2233', 'data-check': 'phone', 'data-msg': '8 оронтой утасны дугаар оруулна уу.'}))
    region = forms.ChoiceField(label='Аймаг, хот', choices=[(r, r) for r in REGIONS], widget=forms.Select(attrs=INPUT))
    district = forms.CharField(label='Дүүрэг / сум', max_length=60, widget=forms.TextInput(attrs={**INPUT, 'list': 'district-list', 'autocomplete': 'off', 'placeholder': 'Сүхбаатар'}))
    khoroo = forms.CharField(label='Хороо / баг', max_length=60, widget=forms.TextInput(attrs={**INPUT, 'placeholder': '1-р хороо'}))
    details = forms.CharField(label='Байр, орц, тоот, дэлгэрэнгүй хаяг', max_length=200, widget=forms.TextInput(attrs={**INPUT, 'placeholder': 'Peace Tower, 2-р орц, 12 тоот'}))
    note = forms.CharField(label='Нэмэлт тайлбар', max_length=240, required=False, widget=forms.TextInput(attrs=INPUT))

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not is_valid_phone(phone):
            raise forms.ValidationError('8 оронтой утасны дугаар оруулна уу.')
        return normalize_phone(phone)


class ReviewForm(forms.Form):
    product_id = forms.IntegerField(widget=forms.HiddenInput)
    rating = forms.IntegerField(min_value=1, max_value=5, widget=forms.HiddenInput)
    comment = forms.CharField(max_length=500, required=False, widget=forms.TextInput(attrs={**INPUT, 'placeholder': 'Сэтгэгдэл (заавал биш)'}))


class ProductForm(forms.ModelForm):
    category = forms.ModelChoiceField(
        label='Ангилал', queryset=Category.objects.none(), widget=forms.Select(attrs=INPUT), empty_label='— Ангилал сонгоно уу —',
    )

    class Meta:
        model = Product
        fields = ['name', 'category', 'price', 'stock', 'description', 'image', 'image_url', 'status']
        labels = {'name': 'Барааны нэр', 'status': 'Төлөв'}
        widgets = {
            'name': forms.TextInput(attrs={**INPUT, 'placeholder': 'Жишээ: Essential Hoodie, хар, L'}),
            'price': forms.NumberInput(attrs={**INPUT, 'min': 1, 'placeholder': '45000', 'data-msg': 'Үнэ 1 ₮-өөс их байна.'}),
            'stock': forms.NumberInput(attrs={**INPUT, 'min': 0, 'data-msg': 'Үлдэгдэл 0 ба түүнээс их байна.'}),
            'description': forms.Textarea(attrs={**INPUT, 'rows': 4, 'placeholder': 'Материал, хэмжээ, өнгө, анхаарах зүйл'}),
            'image_url': forms.URLInput(attrs=INPUT),
            'status': forms.Select(attrs=INPUT),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['price'].widget.attrs['min'] = 1   # the model field would write min="0"; a price starts at 1 ₮
        # Pick a leaf category: a child when the parent has children, otherwise the parent itself.
        leaves = [c.pk for c in Category.objects.prefetch_related('children') if not c.children.all()]
        self.fields['category'].queryset = Category.objects.filter(pk__in=leaves).select_related('parent').order_by('parent__sort', 'sort', 'name')
        # the stock the seller was looking at: it goes back with the form, because a sale may change the real one meanwhile
        posted = self.data.get('stock_shown', '') if self.is_bound else ''
        self.stock_shown = int(posted) if posted.isdigit() else (self.instance.stock if self.instance.pk else None)

    def clean(self):
        data = super().clean()
        typed, now = data.get('stock'), self.instance.stock
        if self.instance.pk and 'stock_shown' in self.data and typed is not None:
            if typed == self.stock_shown:
                data['stock'] = now   # the seller did not touch the number: keep what the shop has now
            elif now != self.stock_shown:
                self.stock_shown = now
                self.add_error('stock', f'Энэ хооронд үлдэгдэл {now} болсон байна. Шалгаад дахин хадгална уу.')
        return data

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price < 1:
            raise forms.ValidationError('Үнэ 1 ₮-өөс их байна.')
        return price


class StoreSettingsForm(forms.ModelForm):
    delivery_time = forms.TypedChoiceField(
        label='Хүргэх хугацаа', choices=DeliveryTime.choices, coerce=int, required=False, empty_value=0, widget=forms.Select(attrs=INPUT))

    class Meta:
        model = Store
        fields = [
            'name', 'logo', 'description', 'phone', 'delivery_fee', 'delivery_time', 'free_delivery_over', 'delivers_countryside', 'countryside_fee', 'accepts_cod',
            'tin', 'vat_payer',
        ]
        widgets = {
            'tin': forms.TextInput(attrs={**INPUT, 'inputmode': 'numeric', 'placeholder': '1234567'}),
            'vat_payer': forms.CheckboxInput(attrs={'class': 'h-4 w-4 accent-[#2b7fff]'}),
            'name': forms.TextInput(attrs={**INPUT, 'placeholder': 'Urban Style', 'data-preview': 'name'}),
            'logo': forms.FileInput(attrs={'accept': 'image/png,image/jpeg,image/webp', 'class': 'block w-full text-xs text-slate-500 file:mr-3 file:cursor-pointer file:rounded-full file:border-0 file:bg-mk-soft file:px-4 file:py-2 file:text-xs file:font-semibold file:text-mk'}),
            'description': forms.TextInput(attrs={**INPUT, 'placeholder': 'Жишээ: Хувцас, пүүз, малгай: өдөр тутмын хэв маяг', 'data-preview': 'description'}),
            'phone': forms.TextInput(attrs={**INPUT, 'inputmode': 'numeric', 'placeholder': '9911 2233', 'data-check': 'phone', 'data-msg': '8 оронтой утасны дугаар оруулна уу.'}),
            'delivery_fee': forms.NumberInput(attrs={**INPUT, 'min': 0, 'placeholder': '5000', 'data-preview': 'fee', 'data-msg': '0 ба түүнээс их дүн оруулна уу.'}),
            'free_delivery_over': forms.NumberInput(attrs={**INPUT, 'min': 0, 'placeholder': '0', 'data-preview': 'free', 'data-msg': '0 ба түүнээс их дүн оруулна уу.'}),
            'countryside_fee': forms.NumberInput(attrs={**INPUT, 'min': 0, 'placeholder': '15000', 'data-msg': '0 ба түүнээс их дүн оруулна уу.'}),
            'delivers_countryside': forms.CheckboxInput(attrs={'class': 'peer sr-only', 'data-preview': 'countryside', 'data-toggle': 'countryside'}),
            'accepts_cod': forms.CheckboxInput(attrs={'class': 'h-4 w-4 accent-[#2b7fff]'}),
        }


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not getattr(settings, 'FOCUS_EXTRAS', False):
            self.fields.pop('accepts_cod')   # core: every shop takes cash on delivery, as the diagram has no rule about it
            self.fields.pop('tin')            # the tax number and VAT serve the receipts, which are extras
            for name in ('free_delivery_over', 'delivers_countryside', 'countryside_fee'):
                self.fields.pop(name)   # one delivery price per shop; zones and thresholds are extras
            self.fields.pop('vat_payer')

    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        if logo and logo.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Лого 2 MB-аас ихгүй байна.')
        return logo

    def clean_tin(self):
        tin = ''.join(self.cleaned_data.get('tin', '').split())
        if tin and not (tin.isdigit() and 5 <= len(tin) <= 12):
            raise forms.ValidationError('ТТД нь 5–12 оронтой тоо байх ёстой.')
        return tin

    def clean(self):
        data = super().clean()
        if data.get('vat_payer') and not data.get('tin'):
            self.add_error('tin', 'НӨАТ төлөгч бол ТТД-аа оруулна уу.')
        return data


class ChatOrderForm(forms.Form):
    """An order the seller took in a chat: who the buyer is, where it goes and how it is paid. Goods are chosen beside the form."""

    buyer_name = forms.CharField(label='Худалдан авагчийн нэр', max_length=120, widget=forms.TextInput(attrs=INPUT))
    phone = forms.CharField(label='Утасны дугаар', max_length=16, widget=forms.TextInput(attrs={**INPUT, 'inputmode': 'numeric'}))
    region = forms.ChoiceField(label='Аймаг, хот', choices=[(r, r) for r in REGIONS], widget=forms.Select(attrs=INPUT))
    district = forms.CharField(label='Дүүрэг / сум', max_length=60, widget=forms.TextInput(attrs={**INPUT, 'list': 'district-list', 'autocomplete': 'off'}))
    khoroo = forms.CharField(label='Хороо / баг', max_length=60, required=False, widget=forms.TextInput(attrs=INPUT))
    details = forms.CharField(label='Байр, орц, тоот, дэлгэрэнгүй хаяг', max_length=200, widget=forms.TextInput(attrs=INPUT))
    note = forms.CharField(label='Нэмэлт тайлбар', max_length=240, required=False, widget=forms.TextInput(attrs=INPUT))
    payment_method = forms.ChoiceField(
        label='Төлбөр', choices=[('transfer', 'Дансаар шилжүүлнэ (холбоосоор)'), ('cod', 'Хүргэлтээр бэлнээр')],
        initial='transfer', widget=forms.Select(attrs=INPUT),
    )

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not is_valid_phone(phone):
            raise forms.ValidationError('8 оронтой утасны дугаар оруулна уу.')
        return normalize_phone(phone)


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['date', 'category', 'amount', 'note']
        widgets = {
            'date': forms.DateInput(attrs={**INPUT, 'type': 'date'}, format='%Y-%m-%d'),
            'category': forms.Select(attrs=INPUT),
            'amount': forms.NumberInput(attrs={**INPUT, 'min': 1}),
            'note': forms.TextInput(attrs=INPUT),
        }


class IncomeForm(forms.ModelForm):
    class Meta:
        model = Income
        fields = ['date', 'amount', 'note']
        widgets = {
            'date': forms.DateInput(attrs={**INPUT, 'type': 'date'}, format='%Y-%m-%d'),
            'amount': forms.NumberInput(attrs={**INPUT, 'min': 1}),
            'note': forms.TextInput(attrs=INPUT),
        }


class SellerProfileForm(forms.ModelForm):
    class Meta:
        model = Seller
        fields = ['full_name']
        widgets = {'full_name': forms.TextInput(attrs=INPUT)}
