"""Fills an empty database with the shared category tree, two active shops, a pending shop and a few orders.

    python manage.py seed_demo

Local development only: the demo accounts use a well-known password (see README).

Before showing the system: `python manage.py seed_demo --recent` adds paid orders for the last 7 days (so the admin's
chart is not empty) and one transfer waiting for the admin's check.
"""
import random
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from market import planner
from market.models import (
    Category, Customer, Delivery, Expense, ExpenseCategory, Income, Order, OrderItem, PaymentMethod, PaymentStatus, PlatformSettings,
    Product, ProductStatus, Review, Seller, Store, StoreStatus,
)
from market.services import (
    ServiceError, advance_sub_order, confirm_transfer, mark_paid, place_order, register_customer, register_seller, report_transfer,
    save_report,
)

User = get_user_model()

TAXONOMY = [
    ('apparel', 'Хувцас', '👕', [('tops', 'Цамц, свитер'), ('outerwear', 'Пальто, куртка'), ('headwear', 'Малгай, ороолт'), ('gloves', 'Бээлий, оймс')]),
    ('shoes', 'Гутал', '👟', [('sneakers', 'Пүүз'), ('boots', 'Өвлийн гутал')]),
    ('bags', 'Цүнх, хэрэгсэл', '👜', [('handbags', 'Цүнх'), ('wallets', 'Түрийвч'), ('belts', 'Бүс, оосор'), ('eyewear', 'Нүдний шил')]),
    ('beauty', 'Гоо сайхан', '🧴', [('skincare', 'Арьс арчилгаа'), ('makeup', 'Будалт'), ('fragrance', 'Үнэртэн'), ('haircare', 'Үсний арчилгаа')]),
    ('electronics', 'Электроник', '📱', [('smartphones', 'Ухаалаг утас'), ('phone-accessories', 'Утасны дагалдах'), ('devices', 'Төхөөрөмж')]),
    ('home', 'Гэр ахуй', '🏠', [('decor', 'Чимэглэл'), ('kitchen', 'Гал тогоо')]),
    ('food', 'Хүнс', '🍎', []),
    ('other', 'Бусад', '📦', []),
]


def photo(pid: str) -> str:
    return f'https://images.unsplash.com/photo-{pid}?w=600&auto=format&fit=crop&q=80'


# (store key, name, category slug, price, stock, sold, photo id) — every price under 200,000₮, like the wireframes
PRODUCTS = [
    ('mobi', 'iPhone 15 гэр', 'phone-accessories', 35000, 30, 128, '1597740985671-2a8a3b80502e'),
    ('mobi', 'Galaxy S24 гэр', 'phone-accessories', 35000, 28, 96, '1707438095940-1eee18e85400'),
    ('mobi', 'Дэлгэцийн шил', 'phone-accessories', 19000, 60, 74, '1746123726090-c8e262cb3341'),
    ('mobi', 'Pixel 8 Pro гэр', 'phone-accessories', 32000, 20, 58, '1727941035071-910fd07135bb'),
    ('mobi', 'Линз хамгаалагч', 'phone-accessories', 15000, 40, 43, '1576082712285-cf3fd8b3be17'),
    ('mobi', 'Nothing Phone гэр', 'phone-accessories', 29000, 25, 38, '1483478550801-ceba5fe50e8e'),
    ('mobi', 'Утасгүй чихэвч', 'phone-accessories', 189000, 6, 210, '1590658268037-6bf12165a8df'),
    ('mobi', 'Зөөврийн цэнэглэгч', 'phone-accessories', 69000, 11, 95, '1585995603413-eb35b5f4a50b'),
    ('nova', 'Энгийн худи', 'tops', 129000, 25, 120, '1564557287817-3785e38ec1f5'),
    ('nova', 'Сонгодог худи', 'tops', 119000, 30, 118, '1688111421205-a0a85415b224'),
    ('nova', 'Гүйлтийн пүүз', 'sneakers', 189000, 12, 98, '1626379616459-b2ce1d9decbc'),
    ('nova', 'Толгойн чихэвч', 'phone-accessories', 136000, 35, 156, '1505740420928-5e560c06d30e'),
    ('nova', 'Ухаалаг бугуйвч', 'devices', 129000, 14, 87, '1546868871-7041f2a55e12'),
    ('nova', 'Ган усны сав', 'kitchen', 45000, 50, 76, '1602143407151-7111542de6e8'),
    ('nova', 'Авиатор нарны шил', 'eyewear', 99000, 22, 113, '1589642380614-4a8c2147b857'),
    ('nova', 'Bluetooth чихэвч', 'phone-accessories', 179000, 8, 75, '1618366712010-f4ae9c647dcb'),
]

# what a seller would write about a good, by its category (the site shows it under «Тайлбар»)
DESCRIPTIONS = {
    'tops': 'Зөөлөн, амьсгалдаг хөвөн даавуу. Хэмжээ: S–XL. 30°C-д машинд угаана.',
    'outerwear': 'Салхинаас хамгаалах гадар, дотроо дулаалгатай. Хэмжээ: S–XL.',
    'headwear': 'Өдөр тутмын малгай, ар талдаа тохируулгатай. Нэг хэмжээ.',
    'sneakers': 'Хөнгөн, уян ул, зөөлөн дотортой. Хэмжээ: 36–45.',
    'handbags': 'Бат бөх материал, дотроо 2 тасалгаа, цахилгаан түгжээтэй.',
    'wallets': 'Жинхэнэ арьс, 8 картын тасалгаа, зоосны халаастай.',
    'eyewear': 'UV400 хамгаалалттай шил, хатуу хайрцагтай.',
    'skincare': 'Бүх төрлийн арьсанд тохиромжтой. Өглөө, оройд цэвэр арьсан дээр түрхэнэ.',
    'makeup': 'Удаан тогтдог, арьс хуурайшуулахгүй.',
    'fragrance': 'Цэцэг, жимсний зөөлөн үнэртэй, 6–8 цаг тогтдог.',
    'phone-accessories': 'Ихэнх ухаалаг утсанд тохирно. 6 сарын баталгаатай.',
    'devices': 'Албан ёсны 1 жилийн баталгаатай. Хайрцаг, цэнэглэгчтэй.',
    'kitchen': 'Хүнсний аюулгүй материал. Аяга таваг угаагчид угааж болно.',
    'decor': 'Гэрийн орчинд дулаан, тав тухтай өнгө нэмнэ.',
}


def describe(cat: str) -> str:
    return DESCRIPTIONS.get(cat, 'Чанартай, өдөр тутамд хэрэглэхэд тохиромжтой.')



# extra "sold" so these shops come first among the featured ones on the home page
HOME_BOOST = {'nova': 400, 'mobi': 400, 'nano': 400, 'gobi': 400}
CASHMERE = 'Зөөлөн, дулаан ноолууран хийцтэй. Бүлээн усанд гараар угаана.'

# --more (the mock screens only): six more approved shops and ~44 more goods, so the pages look like a living market.
MORE_SHOPS = [
    # key, phone, owner, shop, delivery fee, free over, description
    ('tech', '99220000', 'Тэмүүлэн', 'PC Mall', 5000, 1000000, 'Зөөврийн компьютер, таблет, камер, ухаалаг цаг'),
    ('nano', '99660000', 'Анар', 'Nano Tech Store', 5000, 1000000, 'Ухаалаг цаг, чихэвч, камер'),
    ('urban', '99330000', 'Номин', 'Chamin', 6000, 250000, 'Эрэгтэй, эмэгтэй хувцас, гутал, цүнх'),
    ('gobi', '99770000', 'Мөнх', 'Gobi', 6000, 250000, 'Говь Кашмер: ноолууран хувцас'),
    ('glow', '99440000', 'Ану', 'Lhamour', 4000, 150000, 'Арьс арчилгаа, гоо сайхан'),
    ('nest', '99550000', 'Дорж', 'Baranda', 7000, 300000, 'Гэр ахуйн бараа, хүргэлттэй'),
]
MORE_PRODUCTS = [
    ('tech', 'Ноутбүкний тавиур', 'devices', 69000, 6, 64, '1517336714731-489689fd1ca8'),
    ('tech', 'Ноутбүкний цүнх', 'devices', 59000, 9, 41, '1496181133206-80ce9b88a853'),
    ('tech', 'USB-C салаалагч', 'devices', 89000, 5, 33, '1593642632559-0c6d3fc62b89'),
    ('tech', 'iPad 10.9" хавтас', 'devices', 49000, 11, 57, '1544244015-0df4b3ffc6b0'),
    ('tech', 'Таблетын тавиур', 'devices', 39000, 14, 29, '1585790050230-5dd28404ccb9'),
    ('nano', 'Камерын гурван хөл', 'devices', 89000, 4, 18, '1526170375885-4d8ecf77b99f'),
    ('nano', 'Цаг Classic', 'devices', 199000, 20, 72, '1523275335684-37898b6baf30'),
    ('nano', 'TWS чихэвч Pro', 'phone-accessories', 159000, 18, 140, '1600294037681-c80b4cb5b434'),
    ('nano', 'Студийн чихэвч', 'phone-accessories', 189000, 16, 61, '1583394838336-acd977736f90'),
    ('nano', 'Ухаалаг цаг Sport', 'devices', 179000, 13, 48, '1546868871-7041f2a55e12'),
    ('gobi', 'Ноолууран футболк', 'tops', 39000, 80, 260, '1521572163474-6864f9cf17ab'),
    ('gobi', 'Ноолууран цамц', 'tops', 45000, 60, 190, '1576566588028-4147f3842f27'),
    ('gobi', 'Ноолууран худи', 'tops', 129000, 35, 115, '1556821840-3a63f95609a7'),
    ('urban', 'Арьсан куртка', 'outerwear', 199000, 8, 37, '1551028719-00167b16eac5'),
    ('urban', 'Жинсэн куртка', 'outerwear', 189000, 15, 66, '1591047139829-d91aecb6caea'),
    ('gobi', 'Ноолууран пальто', 'outerwear', 199000, 7, 25, '1544923246-77307dd654cb'),
    ('gobi', 'Ноолууран малгай', 'headwear', 35000, 45, 140, '1576871337632-b9aef4c17ab9'),
    ('urban', 'Бейсболын малгай', 'headwear', 42000, 50, 118, '1588850561407-ed78c282e89b'),
    ('urban', 'Snapback малгай', 'headwear', 49000, 30, 54, '1556306535-0f09a537f0a3'),
    ('urban', 'Улаан спорт пүүз', 'sneakers', 169000, 14, 88, '1542291026-7eec264c27ff'),
    ('urban', 'Өдөр тутмын пүүз', 'sneakers', 139000, 18, 77, '1491553895911-0055eca6402d'),
    ('urban', 'Цагаан спорт пүүз', 'sneakers', 149000, 16, 69, '1606107557195-0e29a4b5b4aa'),
    ('urban', 'Өндөр түрийт пүүз', 'sneakers', 179000, 10, 45, '1608231387042-66d1773070a5'),
    ('urban', 'Уулын замын пүүз', 'sneakers', 189000, 9, 31, '1600185365483-26d7a4cc7519'),
    ('urban', 'Даавуун пүүз', 'sneakers', 159000, 25, 92, '1549298916-b41d501d3772'),
    ('urban', 'Арьсан гар цүнх', 'handbags', 189000, 10, 52, '1584917865442-de89df76afd3'),
    ('urban', 'Жижиг мөрний цүнх', 'handbags', 119000, 12, 47, '1548036328-c9fa89d128fa'),
    ('urban', 'Том гар цүнх', 'handbags', 149000, 20, 63, '1590874103328-eac38a683ce7'),
    ('urban', 'Хотын үүргэвч', 'handbags', 199000, 17, 71, '1553062407-98eeb64c6a62'),
    ('urban', 'Арьсан түрийвч', 'wallets', 89000, 30, 99, '1627123424574-724758594e93'),
    ('urban', 'Дугуй нарны шил', 'eyewear', 129000, 24, 58, '1511499767150-a48a237f0083'),
    ('urban', 'Дөрвөлжин шил', 'eyewear', 149000, 21, 49, '1572635196237-14b3f281503f'),
    ('glow', 'Үнэртэн 50мл', 'fragrance', 129000, 15, 74, '1585386959984-a4155224a1ad'),
    ('glow', 'Үнэртэн 100мл', 'fragrance', 159000, 10, 52, '1541643600914-78b084683601'),
    ('glow', 'Өдрийн нүүрний тос', 'skincare', 69000, 40, 166, '1556228578-8c89e6adf883'),
    ('glow', 'C витаминтай серум', 'skincare', 89000, 35, 143, '1620916566398-39f1143ab7be'),
    ('glow', 'Чийгшүүлэх тоник', 'skincare', 59000, 45, 121, '1598440947619-2c35fc9aa908'),
    ('glow', 'Арьс арчлах багц', 'skincare', 159000, 18, 64, '1608571423902-eed4a5ad8108'),
    ('glow', 'Бийрний багц', 'makeup', 79000, 28, 87, '1522335789203-aabd1fc54bc9'),
    ('glow', 'Уруулын будаг', 'makeup', 99000, 26, 95, '1512496015851-a90fb38ba796'),
    ('nest', 'Аяганы багц', 'kitchen', 49000, 40, 108, '1514228742587-6b1558fcca3d'),
    ('nest', 'Гал тогооны багц', 'kitchen', 119000, 22, 56, '1556909114-f6e7ad7d3136'),
    ('nest', 'Үнэртэй лаа', 'decor', 39000, 60, 134, '1603006905003-be475563bc59'),
    ('nest', 'Керамик ваар', 'decor', 69000, 25, 47, '1610701596007-11502861dcfa'),
    ('nest', 'Чимэглэлийн сандал', 'decor', 199000, 5, 14, '1592078615290-033ee584e267'),
    ('nest', 'Чимэглэлийн багц', 'decor', 159000, 12, 23, '1513519245088-0e12902e5a38'),
]


# --more: a few more buyers who received goods of the extra shops and rated them («Бараа үнэлэх»), so every shop card
# in the mock screens has stars. (phone, name)
MORE_REVIEWERS = [('99001122', 'Сараа'), ('99001133', 'Тэмүүжин'), ('99001144', 'Мишээл')]
# shop key: [(good, stars, comment), ...]
MORE_REVIEWS = {
    'urban': [('Ноолууран футболк', 5, 'Даавуу нь зузаан, размер таарсан.'), ('Улаан спорт пүүз', 5, 'Хөнгөн, гүйхэд эвтэйхэн.'),
              ('Ноолууран малгай', 4, 'Дулаахан.'), ('Хотын үүргэвч', 5, 'Зөөврийн компьютер багтдаг.'), ('Жинсэн куртка', 4, 'Размер нь жаахан том.')],
    'glow': [('C витаминтай серум', 5, 'Арьс гэрэлтсэн.'), ('Өдрийн нүүрний тос', 5, 'Арьс зөөлөрсөн.'), ('Үнэртэн 50мл', 5, 'Үнэр нь удаан тогтдог.'),
             ('Бийрний багц', 4, 'Үс нь зөөлөн.')],
    'tech': [('TWS чихэвч Pro', 5, 'Хурдан хүргэсэн.'), ('Цаг Classic', 4, 'Батарей нь 5 хоног болдог.'), ('iPad 10.9" хавтас', 4, 'Сайхан таарсан.'),
             ('Студийн чихэвч', 5, 'Дуу нь цэвэрхэн.')],
    'nest': [('Үнэртэй лаа', 5, 'Үнэр нь гоё.'), ('Аяганы багц', 4, 'Өнгө нь зурагтайгаа адил.'), ('Гал тогооны багц', 5, 'Чанартай, бат бөх.')],
}

DEMO_NOTE = 'Демо'


def add_history(store: Store, rng: random.Random, months: int = 8) -> int:
    """Fills the last `months` months with sales, expenses and budgets so the charts and reports have a story.

    Sales grow a little every month with some noise. Rows are marked with a note that starts with "Демо", and a
    store that already has such rows is skipped, so running it twice changes nothing.
    """
    if Income.objects.filter(store=store, note__startswith=DEMO_NOTE).exists():
        return 0
    today = timezone.localdate()
    scale = {'mobistore': 900_000, 'novatrend': 260_000}.get(store.slug, 200_000)
    created = 0
    for back in range(months, 0, -1):
        y, m = today.year, today.month - back
        while m <= 0:
            y, m = y - 1, m + 12
        growth = 1 + (months - back) * 0.09
        for _ in range(rng.randint(6, 12)):
            day = date(y, m, rng.randint(1, 28))
            amount = int(scale * growth * rng.uniform(0.25, 1.6) / 1000) * 1000 or 1000
            Income.objects.create(
                store=store, source=Income.SALE, amount=amount, commission=round(amount * 0.025), date=day,
                note=f'{DEMO_NOTE}: захиалга',
            )
            created += 1
        spend = {
            ExpenseCategory.GOODS: 0.35, ExpenseCategory.ADS: 0.07, ExpenseCategory.SHIPPING: 0.04,
            ExpenseCategory.PACKAGING: 0.02, ExpenseCategory.RENT: 0.06, ExpenseCategory.SALARY: 0.08,
        }
        month_income = sum(i.amount for i in Income.objects.filter(store=store, date__year=y, date__month=m))
        for cat, share in spend.items():
            if cat == ExpenseCategory.GOODS and rng.random() < 0.15:
                continue
            Expense.objects.create(
                store=store, category=cat, amount=max(1000, int(month_income * share * rng.uniform(0.7, 1.3) / 1000) * 1000),
                date=date(y, m, rng.randint(1, 28)), note=f'{DEMO_NOTE}: {cat.label}',
            )
            created += 1
    planner.set_budget(store, ExpenseCategory.ADS, int(scale * 0.35) // 1000 * 1000)
    planner.set_budget(store, ExpenseCategory.SHIPPING, int(scale * 0.25) // 1000 * 1000)
    return created


def add_plan(store: Store, rng: random.Random, past_weeks: int = 5) -> None:
    """Habits, this week's tasks and a few archived weeks for the work plan and archive pages."""
    if store.habits.exists() or store.week_plans.exists():
        return
    habits = [planner.add_habit(store, t) for t in ('Захиалгыг 12 цагаас өмнө баглах', 'Сэтгэгдэл, мессежид хариулах', 'Нөөцөө шалгах')]
    tasks = ['Захиалга баглах', 'Нийлүүлэгчтэй холбогдох', 'Шинэ бараа зураг авах', 'Реклам тохируулах', 'Нөөц тоолох', 'Тайлан харах', 'Хүргэлтийн хуудас хэвлэх', 'Үнэ шинэчлэх']
    this_week = planner.monday_of(timezone.localdate())
    for back in range(past_weeks, -1, -1):
        week = this_week - timedelta(days=7 * back)
        plan = planner.get_plan(store, week)
        for day in range(7):
            for text in rng.sample(tasks, rng.randint(2, 4) if day < 6 else 1):
                t = planner.add_task(plan, day, text)
                if back > 0 or day < timezone.localdate().weekday():
                    if rng.random() < (0.55 + 0.07 * (past_weeks - back)):
                        t.done = True
                        t.save(update_fields=['done'])
        for h in habits:
            for day in range(7):
                if rng.random() < 0.6 and (back > 0 or day <= timezone.localdate().weekday()):
                    planner.toggle_habit(store, h.pk, week, day)
        if back == 0:
            planner.save_notes(plan, 'Борлуулалтаа 20%-иар өсгөх', 'Амралтын өдөр найзуудтайгаа уулзах', 'Жижиг алхам, том үр дүн')
        else:
            planner.save_notes(plan, 'Захиалгаа цагт нь хүргэх', '', '')
            planner.archive_week(plan)


class Command(BaseCommand):
    help = 'Create demo categories, shops, products, customers and orders (idempotent for categories).'

    def add_arguments(self, parser):
        parser.add_argument('--password', default='focus12345', help='password of the demo accounts')
        parser.add_argument('--photos', action='store_true', help='use demo photos from the internet (Unsplash); without it goods get a category icon')
        parser.add_argument('--more', action='store_true', help='add six more approved shops and ~44 more goods (used for the mock screens)')
        parser.add_argument('--history', action='store_true', help='only add 8 months of sales/expenses and plan data to the existing shops')
        parser.add_argument('--recent', action='store_true', help='only add paid orders for the last 7 days and one transfer to confirm')

    @transaction.atomic
    def handle(self, *args, **opts):
        pw = opts['password']
        platform = PlatformSettings.load()
        if not platform.bank_account:   # local demo only: obviously fake account so the bank-transfer option can be tried
            platform.bank_name, platform.bank_account, platform.bank_holder = 'Хаан банк', '5000000000', 'Фокус Маркет ХХК'
            platform.save()

        if opts['recent']:
            self.add_recent_orders()
            return

        for i, (slug, name, emoji, children) in enumerate(TAXONOMY):
            parent, _ = Category.objects.update_or_create(slug=slug, defaults={'name': name, 'emoji': emoji, 'sort': i, 'parent': None})
            for j, (cslug, cname) in enumerate(children):
                Category.objects.update_or_create(slug=cslug, defaults={'name': cname, 'emoji': emoji, 'sort': j, 'parent': parent})

        if opts['history']:
            self.add_demo_history()
            return
        if Store.objects.exists():
            self.stdout.write(self.style.WARNING('Shops already exist; only the category tree was refreshed. Use --history to add months of sample data.'))
            return

        admin, created = User.objects.get_or_create(username='admin', defaults={'is_staff': True, 'is_superuser': True, 'first_name': 'Admin'})
        if created:
            admin.set_password(pw)
            admin.save()

        def seller(phone, name, store, status, fee, free_over, desc):
            s = register_seller(phone, name, pw, store)
            st = s.store
            st.status, st.delivery_fee, st.free_delivery_over, st.description = status, fee, free_over, desc
            st.delivery_time = 2 if status == StoreStatus.ACTIVE else 0
            st.save()
            return st

        mobi = seller('99110000', 'Бат', 'Алимны хальс', StoreStatus.ACTIVE, 5000, 1500000, 'Ухаалаг утас, чихэвч, дагалдах хэрэгсэл')
        nova = seller('88001234', 'Саран', 'NewTech', StoreStatus.ACTIVE, 6000, 300000, 'Компьютер, ноутбүк, таблет, дагалдах хэрэгсэл')
        seller('94941111', 'Оюуна', 'Саруул Цүнх', StoreStatus.PENDING, 5000, 0, 'Гар хийцийн цүнх')
        stores = {'mobi': mobi, 'nova': nova}

        now = timezone.now()
        for n, (key, name, cat, price, stock, sold, pid) in enumerate(PRODUCTS):
            Product.objects.create(
                store=stores[key], category=Category.objects.get(slug=cat), name=name, price=price, stock=stock,
                sold=sold + HOME_BOOST.get(key, 0), image_url=photo(pid) if opts['photos'] else '', created_at=now - timedelta(days=n * 2),
                description=describe(cat),
            )

        if opts['more']:
            for key, phone, owner, name, fee, free_over, desc in MORE_SHOPS:
                stores[key] = seller(phone, owner, name, StoreStatus.ACTIVE, fee, free_over, desc)
            for n, (key, name, cat, price, stock, sold, pid) in enumerate(MORE_PRODUCTS):
                Product.objects.create(
                    store=stores[key], category=Category.objects.get(slug=cat), name=name, price=price, stock=stock,
                    sold=sold + HOME_BOOST.get(key, 0), image_url=photo(pid) if opts['photos'] else '', created_at=now - timedelta(days=40 + n),
                    description=CASHMERE if key == 'gobi' else describe(cat),
                )

        by_shop = {}
        for p in Product.objects.order_by('-created_at'):
            by_shop.setdefault(p.store_id, []).append(p)
        turns, i = [], 0
        while any(by_shop.values()):
            for goods in by_shop.values():
                if goods:
                    turns.append(goods.pop(0))
        for i, p in enumerate(turns):
            Product.objects.filter(pk=p.pk).update(created_at=now - timedelta(hours=6 * i))

        customer = register_customer('99887766', 'Болд', pw)
        customer.district, customer.khoroo, customer.building = 'Сүхбаатар', '1-р хороо', 'Peace Tower 12 тоот'
        customer.save()

        # A paid, delivered order and a paid one still in the shop, so reports and tabs have something to show.
        def order(items, advance=0):
            wanted = {Product.objects.get(name=n).pk: q for n, q in items}
            o = place_order(customer, wanted, customer.phone, customer.address_line)
            mark_paid(o, 'SEED')
            for sub in o.sub_orders.all():
                for _ in range(advance):
                    try:
                        advance_sub_order(sub)
                        sub.refresh_from_db()
                    except ServiceError:
                        break
            return o

        order([('Утасгүй чихэвч', 2), ('Энгийн худи', 1)], advance=3)
        order([('Гүйлтийн пүүз', 1)], advance=1)
        order([('Зөөврийн цэнэглэгч', 3)])

        # Orders of different age and speed, so the trust score, the watch-list and the stock forecast have real input.
        def aged(items, hours_ago, ship_after=None, rating=None):
            o = order(items)
            when = now - timedelta(hours=hours_ago)
            Order.objects.filter(pk=o.pk).update(created_at=when)
            if ship_after is not None:
                for sub in o.sub_orders.all():
                    for _ in range(3):
                        sub.refresh_from_db()
                        advance_sub_order(sub)
                Delivery.objects.filter(sub_order__order=o).update(
                    shipped_at=when + timedelta(hours=ship_after), delivered_at=when + timedelta(hours=ship_after + 20),
                )
                if rating:
                    for it in OrderItem.objects.filter(sub_order__order=o):
                        Review.objects.create(product=it.product, customer=customer, order=o, rating=rating,
                                              comment={5: 'Маш сайн, санал болгож байна.', 4: 'Сайн бараа.', 3: 'Хүргэлт удаан байсан.'}.get(rating, ''))

        for hours_ago, ship, rating in ((300, 6, 5), (240, 9, 5), (150, 12, 4), (90, 14, 5)):   # NewTech ships fast
            aged([('Ган усны сав', 1)], hours_ago, ship, rating)
        for hours_ago, ship, rating in ((330, 40, 3), (260, 70, 3)):                             # Алимны хальс is slow ...
            aged([('Утасгүй чихэвч', 1)], hours_ago, ship, rating)
        for hours_ago in (200, 150, 100):                                                          # ... and leaves paid orders waiting
            aged([('Зөөврийн цэнэглэгч', 1)], hours_ago)
        aged([('iPhone 15 гэр', 4)], 30, 10, 5)                                          # a fast seller: stock runs out soon

        if opts['more']:
            # each extra shop gets delivered orders with reviews, spread over the extra buyers
            buyers = [register_customer(phone, name, pw) for phone, name in MORE_REVIEWERS]
            for b in buyers:
                b.district, b.khoroo, b.building = 'Баянгол', '3-р хороо', '12-р байр'
                b.save()
            k = 0
            for rows in MORE_REVIEWS.values():
                for good, stars, comment in rows:
                    buyer = buyers[k % len(buyers)]
                    k += 1
                    product = Product.objects.get(name=good)
                    o = place_order(buyer, {product.pk: 1}, buyer.phone, buyer.address_line)
                    mark_paid(o, 'SEED')
                    for sub in o.sub_orders.all():
                        for _ in range(3):   # Шинэ → Баглаж байна → Хүргэлтэнд гарсан → Хүлээн авсан
                            sub.refresh_from_db()
                            advance_sub_order(sub)
                    Review.objects.create(product=product, customer=buyer, order=o, rating=stars, comment=comment)

        today = timezone.localdate()
        for store, rows in ((mobi, [(ExpenseCategory.GOODS, 150000, 'Нийлүүлэлт'), (ExpenseCategory.ADS, 80000, 'Facebook реклам')]),
                            (nova, [(ExpenseCategory.PACKAGING, 40000, 'Хайрцаг'), (ExpenseCategory.SHIPPING, 25000, 'Курьер')])):
            for cat, amt, note in rows:
                Expense.objects.create(store=store, category=cat, amount=amt, note=note, date=today)
            save_report(store, today.strftime('%Y-%m'))

        self.add_demo_history()
        if opts['more']:
            self.arrange_shops(stores)
        self.stdout.write(self.style.SUCCESS('Demo data ready. Accounts: admin / 99110000 (seller) / 88001234 (seller) / 99887766 (customer).'))

    def arrange_shops(self, stores):
        """NewTech is a computer shop: after the orders are placed its other goods move out and the computer shop's goods
        move in (old orders stay with the shop that got them). A shop logo is used when its file is in media/stores/."""
        nova, boost = stores['nova'], HOME_BOOST['nova']
        Product.objects.filter(store=nova, name__in=('Энгийн худи', 'Сонгодог худи', 'Гүйлтийн пүүз', 'Авиатор нарны шил')).update(
            store=stores['urban'], sold=F('sold') - boost)
        Product.objects.filter(store=nova, name='Ган усны сав').update(store=stores['nest'], sold=F('sold') - boost)
        Product.objects.filter(store=stores['tech']).update(store=nova, sold=F('sold') + boost)
        for store in Store.objects.all():
            if (settings.MEDIA_ROOT / 'stores' / f'{store.slug}.png').exists():
                Store.objects.filter(pk=store.pk).update(logo=f'stores/{store.slug}.png')
        call_command('load_shop_catalogue', stdout=self.stdout)   # the named shops' own goods
        tech = stores['tech']   # its goods went to NewTech: an empty «идэвхтэй» shop would only puzzle the admin
        if not tech.products.exists() and not tech.sub_orders.exists():
            tech.seller.user.delete()

    def add_recent_orders(self):
        """Fills the days of the last week that have no paid order, and keeps one reported transfer waiting. Safe to repeat."""
        rng = random.Random()
        buyers = [c for c in Customer.objects.all() if c.address_line]
        goods = list(Product.objects.filter(store__status=StoreStatus.ACTIVE, status=ProductStatus.ACTIVE, stock__gt=3))
        if not buyers or not goods:
            self.stdout.write(self.style.WARNING('No buyer with an address or no goods in stock: run seed_demo on an empty database first.'))
            return

        def buy():
            buyer, product = rng.choice(buyers), rng.choice(goods)
            return place_order(buyer, {product.pk: 1}, buyer.phone, buyer.address_line, payment_method=PaymentMethod.TRANSFER)

        now = timezone.now()
        paid = Order.objects.filter(payment_status=PaymentStatus.PAID, created_at__gte=now - timedelta(days=7))
        have = {timezone.localtime(t).date() for t in paid.values_list('created_at', flat=True)}
        added = 0
        for back in range(6, -1, -1):
            when = now - timedelta(days=back)
            if timezone.localtime(when).date() in have:
                continue
            for _ in range(rng.randint(1, 3)):
                order = buy()
                confirm_transfer(order)
                Order.objects.filter(pk=order.pk).update(created_at=when)
                added += 1
        waiting = Order.objects.filter(payment_status=PaymentStatus.PENDING, payment__reported_at__isnull=False)
        if not waiting.exists():
            report_transfer(buy(), 'Хаан банк')
        self.stdout.write(self.style.SUCCESS(f'Recent orders ready: {added} paid orders added, {waiting.count()} transfer(s) to confirm.'))

    def add_demo_history(self):
        rng = random.Random(2026)
        total = 0
        for store in Store.objects.filter(status=StoreStatus.ACTIVE):
            total += add_history(store, rng)
            add_plan(store, rng)
        self.stdout.write(self.style.SUCCESS(f'History ready: {total} rows added.'))
