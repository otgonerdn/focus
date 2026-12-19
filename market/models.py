"""Focus marketplace data model.

Money is stored as whole tugrik (integers) so totals never drift. Every row of a shop carries its store, so
a seller can only ever see their own data (shared schema, logical tenant isolation).
"""
import secrets
import string

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Avg, Count
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

phone_validator = RegexValidator(r'^\d{8}$', '8 оронтой утасны дугаар оруулна уу')

CYR = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'j', 'з': 'z', 'и': 'i', 'й': 'i',
    'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'ө': 'u', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ү': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sh', 'ъ': '', 'ы': 'y', 'ь': '',
    'э': 'e', 'ю': 'yu', 'я': 'ya',
}


def latin_slug(text: str) -> str:
    """URL part of a name; Mongolian letters are transliterated first."""
    latin = ''.join(CYR.get(c, c) for c in text.lower())
    return slugify(latin) or 'item'


# ---------------------------------------------------------------- platform


class PlatformSettings(models.Model):
    """One row: the rules the platform owner controls."""

    commission_rate = models.DecimalField(
        'Платформын шимтгэл (%)', max_digits=5, decimal_places=2, default=2.5,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    bank_name = models.CharField('Банк', max_length=60, blank=True)
    bank_account = models.CharField('Дансны дугаар', max_length=40, blank=True)
    bank_holder = models.CharField('Дансны эзэмшигч', max_length=120, blank=True)

    class Meta:
        verbose_name = 'Платформын тохиргоо'
        verbose_name_plural = 'Платформын тохиргоо'

    def __str__(self):
        return f'Шимтгэл {self.commission_rate}%'

    @property
    def accepts_transfer(self) -> bool:
        return bool(self.bank_name and self.bank_account and self.bank_holder)

    @classmethod
    def load(cls) -> 'PlatformSettings':
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# ---------------------------------------------------------------- people


class LoginAttempt(models.Model):
    """One sign-in try (phone or admin username), kept so a customer can see their own recent history."""
    identifier = models.CharField('Нэвтрэх нэр', max_length=32, db_index=True)
    success = models.BooleanField('Амжилттай')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Нэвтрэх оролдлого'
        verbose_name_plural = 'Нэвтрэх оролдлогууд'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.identifier}: {"OK" if self.success else "X"} ({self.created_at:%Y-%m-%d %H:%M})'


class Customer(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='customer')
    phone = models.CharField('Утас', max_length=8, unique=True, validators=[phone_validator])
    full_name = models.CharField('Нэр', max_length=120)
    city = models.CharField('Хот', max_length=60, default='Улаанбаатар', blank=True)
    district = models.CharField('Дүүрэг', max_length=60, blank=True)
    khoroo = models.CharField('Хороо', max_length=60, blank=True)
    building = models.CharField('Байр, тоот', max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Хэрэглэгч'
        verbose_name_plural = 'Хэрэглэгчид'

    def __str__(self):
        return f'{self.full_name} ({self.phone})'

    @property
    def address_line(self) -> str:
        return ' · '.join(p.strip() for p in (self.city, self.district, self.khoroo, self.building) if p.strip())

    @property
    def has_address(self) -> bool:
        return bool(self.district.strip() and self.building.strip())


class Seller(models.Model):
    """The person who runs a shop. A seller first creates the store (1:1), then lists products."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='seller')
    phone = models.CharField('Утас', max_length=8, unique=True, validators=[phone_validator])
    full_name = models.CharField('Нэр', max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Борлуулагч'
        verbose_name_plural = 'Борлуулагчид'

    def __str__(self):
        return f'{self.full_name} ({self.phone})'


class StoreStatus(models.TextChoices):
    PENDING = 'pending', 'Хүлээгдэж байна'
    ACTIVE = 'active', 'Идэвхтэй'
    BLOCKED = 'blocked', 'Хаагдсан'


class DeliveryTime(models.IntegerChoices):
    """How soon a shop brings its goods. Nothing is shown until the shop has chosen."""
    UNSET = 0, 'Заагаагүй'
    DAY = 1, '24 цагийн дотор'
    TWO_DAYS = 2, '24–48 цагт'
    THREE_DAYS = 3, '2–3 хоногт'
    WEEK = 7, '3–7 хоногт'


class Store(models.Model):
    seller = models.OneToOneField(Seller, on_delete=models.CASCADE, related_name='store')
    name = models.CharField('Дэлгүүрийн нэр', max_length=80)
    slug = models.SlugField(unique=True, max_length=90, blank=True)
    description = models.CharField('Тайлбар', max_length=240, blank=True)
    logo = models.ImageField('Лого', upload_to='stores/', blank=True)
    phone = models.CharField('Холбоо барих утас', max_length=8, blank=True, validators=[phone_validator])
    status = models.CharField(max_length=10, choices=StoreStatus.choices, default=StoreStatus.PENDING, db_index=True)
    delivery_fee = models.PositiveIntegerField('Хүргэлтийн үнэ (₮)', default=5000)
    delivery_time = models.PositiveSmallIntegerField('Хүргэх хугацаа', choices=DeliveryTime.choices, default=DeliveryTime.UNSET)
    free_delivery_over = models.PositiveIntegerField(
        'Үнэгүй хүргэлтийн босго (₮)', default=0, help_text='0 бол хүргэлт хэзээ ч үнэгүй болохгүй',
    )
    delivers_countryside = models.BooleanField('Орон нутаг руу хүргэнэ', default=False)
    countryside_fee = models.PositiveIntegerField(
        'Орон нутаг руу хүргэлтийн үнэ (₮)', default=0, help_text='Автобус, ачааны компаниар явуулах үнэ. Үнэгүй хүргэлтийн босго энд хамаарахгүй',
    )
    accepts_cod = models.BooleanField('Хүргэлтээр бэлнээр төлөхийг зөвшөөрнө', default=True)
    tin = models.CharField('Татвар төлөгчийн дугаар (ТТД)', max_length=12, blank=True)
    vat_payer = models.BooleanField('НӨАТ төлөгч', default=False, help_text='Тийм бол баримт дээр НӨАТ-ыг тусад нь харуулна')
    commission_rate = models.DecimalField(
        'Тусгай шимтгэл (%)', max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Хоосон бол платформын нийтлэг шимтгэл хэрэглэгдэнэ',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Дэлгүүр'
        verbose_name_plural = 'Дэлгүүрүүд'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = latin_slug(self.name)
            slug, n = base, 2
            while Store.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f'{base}-{n}', n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('market:store', args=[self.slug])

    @property
    def is_open(self) -> bool:
        return self.status == StoreStatus.ACTIVE

    @property
    def rate(self):
        """Commission percent that applies to this shop."""
        return self.commission_rate if self.commission_rate is not None else PlatformSettings.load().commission_rate

    def rating(self) -> dict:
        agg = Review.objects.filter(product__store=self).aggregate(avg=Avg('rating'), count=Count('id'))
        return {'avg': round(agg['avg'] or 0, 1), 'count': agg['count']}


# ---------------------------------------------------------------- catalogue


class Category(models.Model):
    """Shared taxonomy of the whole market: shops with different words end up under the same heading."""

    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='children')
    name = models.CharField('Нэр', max_length=80)
    slug = models.SlugField(unique=True, max_length=90)
    emoji = models.CharField(max_length=4, blank=True, default='📦')
    sort = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'Ангилал'
        verbose_name_plural = 'Ангилал'
        ordering = ['sort', 'name']

    def __str__(self):
        return f'{self.parent.name} / {self.name}' if self.parent_id else self.name


class ProductStatus(models.TextChoices):
    ACTIVE = 'active', 'Зарагдаж байна'
    HIDDEN = 'hidden', 'Нуусан'


class Product(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='products')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    name = models.CharField('Нэр', max_length=140)
    description = models.TextField('Тайлбар', blank=True)
    price = models.PositiveIntegerField('Үнэ (₮)', validators=[MinValueValidator(1)])
    stock = models.PositiveIntegerField('Үлдэгдэл', default=0)
    image = models.ImageField('Зураг', upload_to='products/', blank=True)
    image_url = models.URLField('Зургийн холбоос', blank=True, max_length=500)
    status = models.CharField(max_length=8, choices=ProductStatus.choices, default=ProductStatus.ACTIVE, db_index=True)
    sold = models.PositiveIntegerField('Зарагдсан', default=0)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Бараа'
        verbose_name_plural = 'Бараа'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['store', 'status'])]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('market:product', args=[self.pk])

    @property
    def picture(self) -> str:
        if self.image:
            return self.image.url
        return self.image_url

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def purchasable(self) -> bool:
        return self.status == ProductStatus.ACTIVE and self.stock > 0 and self.store.status == StoreStatus.ACTIVE

    def rating(self) -> dict:
        agg = self.reviews.aggregate(avg=Avg('rating'), count=Count('id'))
        return {'avg': round(agg['avg'] or 0, 1), 'count': agg['count']}


class StockReceipt(models.Model):
    """Goods that arrived at a shop: every restock is written down so the shop can see when and how much came in."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='receipts')
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='stock_receipts')
    quantity = models.PositiveIntegerField('Тоо', validators=[MinValueValidator(1)])
    note = models.CharField('Тэмдэглэл', max_length=120, blank=True)
    stock_after = models.PositiveIntegerField('Орлогын дараах үлдэгдэл', default=0)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        verbose_name = 'Барааны орлого'
        verbose_name_plural = 'Барааны орлого'
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.product} +{self.quantity}'


class Favourite(models.Model):
    """A customer's saved goods (the heart on a product card)."""

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='favourites')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='favourited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Дуртай бараа'
        verbose_name_plural = 'Дуртай бараа'
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['customer', 'product'], name='uniq_favourite')]


# ---------------------------------------------------------------- cart


class Cart(models.Model):
    """A signed-in customer's basket; guests keep theirs in the session and it is merged on sign-in."""

    customer = models.OneToOneField(Customer, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Сагс'
        verbose_name_plural = 'Сагс'

    def __str__(self):
        return f'Сагс #{self.pk}'


class CartItem(models.Model):
    """The M:N link between a cart and a product, with the quantity that belongs to the link."""

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        constraints = [models.UniqueConstraint(fields=['cart', 'product'], name='uniq_cart_product')]


# ---------------------------------------------------------------- orders


def new_pay_token() -> str:
    return secrets.token_urlsafe(12)


def new_order_number() -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(20):
        number = f"FC-{timezone.localdate():%y%m%d}-{''.join(secrets.choice(alphabet) for _ in range(4))}"
        if not Order.objects.filter(order_number=number).exists():
            return number
    raise RuntimeError('could not allocate an order number')


class PaymentStatus(models.TextChoices):
    PENDING = 'pending', 'Төлбөр хүлээгдэж байна'
    PAID = 'paid', 'Төлөгдсөн'
    FAILED = 'failed', 'Цуцлагдсан'
    COD = 'cod', 'Хүргэлтээр төлнө'


class PaymentMethod(models.TextChoices):
    TRANSFER = 'transfer', 'Дансаар шилжүүлэх'
    COD = 'cod', 'Хүргэлтээр бэлнээр'
    QPAY = 'qpay', 'QPay (демо)'


class OrderSource(models.TextChoices):
    WEB = 'web', 'Вэб дэлгүүр'
    CHAT = 'chat', 'Чатаар ирсэн'


# Orders a shop has to work on: already paid, or paid in cash when the parcel arrives.
LIVE_STATUSES = (PaymentStatus.PAID, PaymentStatus.COD)


class Order(models.Model):
    """What the customer pays once. It is split into one SubOrder per shop."""

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True, related_name='orders')
    buyer_name = models.CharField('Худалдан авагч', max_length=120, blank=True, help_text='Бүртгэлгүй (чатаар ирсэн) захиалгад')
    source = models.CharField('Суваг', max_length=4, choices=OrderSource.choices, default=OrderSource.WEB)
    pay_token = models.CharField(max_length=24, unique=True, default=new_pay_token, editable=False)
    order_number = models.CharField(max_length=20, unique=True, default=new_order_number)
    phone = models.CharField('Утас', max_length=8, validators=[phone_validator])
    address = models.CharField('Хаяг', max_length=300)
    note = models.CharField('Нэмэлт тайлбар', max_length=240, blank=True)
    total_amount = models.PositiveIntegerField(default=0)
    payment_status = models.CharField(max_length=8, choices=PaymentStatus.choices, default=PaymentStatus.PENDING, db_index=True)
    payment_method = models.CharField(max_length=8, choices=PaymentMethod.choices, default=PaymentMethod.TRANSFER)
    region = models.CharField('Аймаг, хот', max_length=40, default='Улаанбаатар')
    zone = models.CharField(max_length=12, default='city', db_index=True)
    cancel_reason = models.CharField('Цуцалсан шалтгаан', max_length=240, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        verbose_name = 'Захиалга'
        verbose_name_plural = 'Захиалга'
        ordering = ['-created_at']

    @property
    def awaiting_check(self) -> bool:
        """The buyer reported the bank transfer and the admin has not confirmed it yet."""
        payment = getattr(self, 'payment', None)
        return bool(self.payment_status == PaymentStatus.PENDING and payment and payment.reported_at)

    def __str__(self):
        return self.order_number

    @property
    def is_paid(self) -> bool:
        return self.payment_status == PaymentStatus.PAID

    @property
    def buyer(self) -> str:
        return self.customer.full_name if self.customer_id else (self.buyer_name or 'Зочин')

    def get_pay_link(self) -> str:
        return reverse('market:order_link', args=[self.pay_token])


class SubStatus(models.TextChoices):
    PENDING = 'pending', 'Шинэ'
    PACKED = 'packed', 'Баглаж байна'
    SHIPPED = 'shipped', 'Хүргэлтэнд гарсан'
    COMPLETED = 'completed', 'Хүлээн авсан'
    CANCELLED = 'cancelled', 'Цуцлагдсан'


# The only moves a sub-order is allowed to make.
NEXT_STATUS = {
    SubStatus.PENDING: SubStatus.PACKED,
    SubStatus.PACKED: SubStatus.SHIPPED,
    SubStatus.SHIPPED: SubStatus.COMPLETED,
}


class SubOrder(models.Model):
    """The part of an order that belongs to one shop: its own subtotal, delivery, commission and payout."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='sub_orders')
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name='sub_orders')
    sub_total = models.PositiveIntegerField('Барааны дүн')
    delivery_fee = models.PositiveIntegerField('Хүргэлт', default=0)
    commission = models.PositiveIntegerField('Шимтгэл', default=0)
    payout = models.PositiveIntegerField('Дэлгүүрт очих', default=0)
    status = models.CharField(max_length=10, choices=SubStatus.choices, default=SubStatus.PENDING, db_index=True)

    class Meta:
        verbose_name = 'Дэлгүүрийн захиалга'
        verbose_name_plural = 'Дэлгүүрийн захиалга'
        constraints = [models.UniqueConstraint(fields=['order', 'store'], name='uniq_order_store')]

    def __str__(self):
        return f'{self.order.order_number} · {self.store}'

    @property
    def amount_due(self) -> int:
        return self.sub_total + self.delivery_fee

    @property
    def next_status(self):
        return NEXT_STATUS.get(self.status)


class OrderItem(models.Model):
    """The M:N link between a sub-order and a product; name and price are copied so history never changes."""

    sub_order = models.ForeignKey(SubOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name='order_items')
    name = models.CharField(max_length=140)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.PositiveIntegerField()

    @property
    def line_total(self) -> int:
        return self.quantity * self.unit_price


class Payment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    method = models.CharField(max_length=12, default='qpay')
    amount = models.PositiveIntegerField()
    status = models.CharField(max_length=8, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    reference = models.CharField(max_length=60, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    reported_at = models.DateTimeField('Худалдан авагч шилжүүлснээ мэдэгдсэн', null=True, blank=True)
    payer_note = models.CharField('Шилжүүлэгчийн тэмдэглэл', max_length=100, blank=True)

    class Meta:
        verbose_name = 'Төлбөр'
        verbose_name_plural = 'Төлбөр'
        ordering = ['-id']


class Delivery(models.Model):
    """Where one shop's parcel goes and when it left and arrived."""

    sub_order = models.OneToOneField(SubOrder, on_delete=models.CASCADE, related_name='delivery')
    phone = models.CharField(max_length=8)
    address = models.CharField(max_length=300)
    note = models.CharField(max_length=240, blank=True)
    fee = models.PositiveIntegerField(default=0)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Хүргэлт'
        verbose_name_plural = 'Хүргэлт'


# ---------------------------------------------------------------- reviews


class Review(models.Model):
    """Only a customer who got the goods can rate them, once per order."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='reviews')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Үнэлгээ'
        verbose_name_plural = 'Үнэлгээ'
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['product', 'order', 'customer'], name='uniq_review_per_order')]


# ---------------------------------------------------------------- seller finance


class Income(models.Model):
    """Money a shop received. Sales are written automatically when an order is paid; others by hand."""

    SALE = 'sale'
    MANUAL = 'manual'

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='incomes')
    sub_order = models.OneToOneField(SubOrder, null=True, blank=True, on_delete=models.SET_NULL, related_name='income')
    source = models.CharField(max_length=8, choices=[(SALE, 'Борлуулалт'), (MANUAL, 'Бусад орлого')], default=MANUAL)
    amount = models.PositiveIntegerField('Дүн (₮)', validators=[MinValueValidator(1)])
    commission = models.PositiveIntegerField('Платформын шимтгэл', default=0)
    date = models.DateField('Огноо', default=timezone.localdate, db_index=True)
    note = models.CharField('Тайлбар', max_length=200, blank=True)

    class Meta:
        verbose_name = 'Орлого'
        verbose_name_plural = 'Орлого'
        ordering = ['-date', '-id']


class ExpenseCategory(models.TextChoices):
    GOODS = 'goods', 'Бараа материал'
    SHIPPING = 'shipping', 'Хүргэлт'
    PACKAGING = 'packaging', 'Сав баглаа'
    ADS = 'ads', 'Реклам'
    RENT = 'rent', 'Түрээс'
    SALARY = 'salary', 'Цалин'
    OTHER = 'other', 'Бусад'


class Expense(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='expenses')
    category = models.CharField('Төрөл', max_length=10, choices=ExpenseCategory.choices, default=ExpenseCategory.OTHER)
    amount = models.PositiveIntegerField('Дүн (₮)', validators=[MinValueValidator(1)])
    date = models.DateField('Огноо', default=timezone.localdate, db_index=True)
    note = models.CharField('Тайлбар', max_length=200, blank=True)

    class Meta:
        verbose_name = 'Зарлага'
        verbose_name_plural = 'Зарлага'
        ordering = ['-date', '-id']


class Report(models.Model):
    """A saved month of a shop: income, commission, expense and the net profit that is left."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='reports')
    period = models.CharField('Сар', max_length=7, help_text='YYYY-MM')
    total_income = models.BigIntegerField(default=0)
    total_commission = models.BigIntegerField(default=0)
    total_expense = models.BigIntegerField(default=0)
    net_profit = models.BigIntegerField(default=0)
    generated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Тайлан'
        verbose_name_plural = 'Тайлан'
        ordering = ['-period']
        constraints = [models.UniqueConstraint(fields=['store', 'period'], name='uniq_report_period')]

    def __str__(self):
        return f'{self.store} · {self.period}'


# ---------------------------------------------------------------- seller work plan (weekly tasks and habits)

DAY_NAMES = ['Да', 'Мя', 'Лх', 'Пү', 'Ба', 'Бя', 'Ня']


class WeekPlan(models.Model):
    """One week of a shop's work: tasks per weekday plus a focus, a reward and a mantra.

    `week_start` is always a Monday. Saving a week archives it: it becomes read-only and keeps a snapshot of
    how much of it was done.
    """

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='week_plans')
    week_start = models.DateField(db_index=True)
    focus = models.CharField('Долоо хоногийн гол зорилго', max_length=200, blank=True)
    reward = models.CharField('Шагнал', max_length=200, blank=True)
    mantra = models.CharField('Уриа', max_length=200, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    done_count = models.PositiveIntegerField(default=0)
    total_count = models.PositiveIntegerField(default=0)
    habit_rate = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'Долоо хоногийн төлөвлөгөө'
        verbose_name_plural = 'Долоо хоногийн төлөвлөгөө'
        ordering = ['-week_start']
        constraints = [models.UniqueConstraint(fields=['store', 'week_start'], name='uniq_week_per_store')]

    def __str__(self):
        return f'{self.store} · {self.week_start}'

    @property
    def archived(self) -> bool:
        return self.archived_at is not None

    @property
    def percent(self) -> int:
        return round(self.done_count / self.total_count * 100) if self.total_count else 0


class Task(models.Model):
    plan = models.ForeignKey(WeekPlan, on_delete=models.CASCADE, related_name='tasks')
    day = models.PositiveSmallIntegerField(validators=[MaxValueValidator(6)])  # 0 = Monday
    text = models.CharField(max_length=200)
    done = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Ажил'
        verbose_name_plural = 'Ажил'
        ordering = ['day', 'position', 'id']


class Habit(models.Model):
    """A routine the seller wants to keep every day (packing before noon, replying to messages...)."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='habits')
    text = models.CharField(max_length=80)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Дадал'
        verbose_name_plural = 'Дадал'
        ordering = ['position', 'id']


class HabitCheck(models.Model):
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='checks')
    week_start = models.DateField(db_index=True)
    day = models.PositiveSmallIntegerField(validators=[MaxValueValidator(6)])

    class Meta:
        constraints = [models.UniqueConstraint(fields=['habit', 'week_start', 'day'], name='uniq_habit_day')]


class ExpenseBudget(models.Model):
    """Monthly spending limit of one shop for one expense category."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='budgets')
    category = models.CharField(max_length=10, choices=ExpenseCategory.choices)
    monthly_limit = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = 'Төсөв'
        verbose_name_plural = 'Төсөв'
        constraints = [models.UniqueConstraint(fields=['store', 'category'], name='uniq_budget_category')]


# ---------------------------------------------------------------- escrow-lite: money is released to the shop after delivery


class Settlement(models.Model):
    """One bank transfer from the platform to a shop that settles everything released so far."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='settlements')
    amount = models.BigIntegerField('Шилжүүлсэн дүн')
    reference = models.CharField('Гүйлгээний лавлах', max_length=80, blank=True)
    note = models.CharField('Тэмдэглэл', max_length=200, blank=True)
    paid_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Тооцоо'
        verbose_name_plural = 'Тооцоо'
        ordering = ['-paid_at', '-id']


class Payout(models.Model):
    """What the platform owes a shop (+) or the shop owes the platform (-) once a sub-order is delivered.

    Paid or transferred orders: the platform holds the money, so the shop is owed its payout (+).
    Cash on delivery orders: the shop kept the cash, so it owes the commission (-), taken from its next payout.
    """

    SALE = 'sale'
    COD = 'cod'

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='payouts')
    sub_order = models.OneToOneField(SubOrder, on_delete=models.CASCADE, related_name='payout_entry')
    kind = models.CharField(max_length=4, choices=[(SALE, 'Борлуулалтын орлого'), (COD, 'Бэлэн мөнгөний шимтгэл')])
    amount = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    settlement = models.ForeignKey(Settlement, null=True, blank=True, on_delete=models.SET_NULL, related_name='entries')

    class Meta:
        verbose_name = 'Шилжүүлэх дүн'
        verbose_name_plural = 'Шилжүүлэх дүн'
        ordering = ['-created_at']
