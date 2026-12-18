"""Writes docs/report/thesis/tables.json: the columns of the 15 tables of the ERD, read from the Django models.
Run:  .venv/bin/python scripts/thesis_data.py
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'focus.settings')

import django  # noqa: E402

django.setup()
from django.apps import apps  # noqa: E402

# table -> (model, what one row is, {column: meaning}); a column marked * belongs to a feature outside the use case diagram
TABLES = {
    'CUSTOMER': ('market.Customer', 'Бүртгүүлсэн худалдан авагч', {
        'id': 'Анхдагч түлхүүр', 'user_id': 'Нэвтрэлтийн бүртгэл', 'phone': 'Утасны дугаар (нэвтрэх нэр)', 'full_name': 'Нэр',
        'city': 'Аймаг, хот', 'district': 'Дүүрэг, сум', 'khoroo': 'Хороо, баг', 'building': 'Байр, тоот', 'created_at': 'Бүртгүүлсэн огноо'}),
    'AUTH_USER': ('auth.User', 'Нэвтрэлтийн бүртгэл. Admin-ы эрхтэй хэрэглэгчийг тусад нь тэмдэглэнэ', {
        'id': 'Анхдагч түлхүүр', 'username': 'Нэвтрэх нэр', 'password': 'Нууц үгийн hash', 'is_staff': 'Admin эсэх', 'is_active': 'Идэвхтэй эсэх',
        'date_joined': 'Бүртгүүлсэн огноо'}),
    'SELLER': ('market.Seller', 'Дэлгүүрийн эзэн', {
        'id': 'Анхдагч түлхүүр', 'user_id': 'Нэвтрэлтийн бүртгэл', 'phone': 'Утасны дугаар', 'full_name': 'Нэр', 'created_at': 'Бүртгүүлсэн огноо'}),
    'STORE': ('market.Store', 'Дэлгүүр', {
        'id': 'Анхдагч түлхүүр', 'seller_id': 'Эзэн (нэг эзэн нэг дэлгүүртэй)', 'name': 'Дэлгүүрийн нэр', 'slug': 'Хаягт орох нэр',
        'description': 'Тайлбар', 'logo': 'Лого зураг', 'phone': 'Холбоо барих утас', 'status': 'PENDING, ACTIVE, BLOCKED',
        'delivery_fee': 'Хүргэлтийн үнэ, ₮', 'delivery_time': 'Хүргэх хугацааны сонголт', 'free_delivery_over': '*Үнэгүй хүргэлтийн босго',
        'delivers_countryside': '*Орон нутагт хүргэх эсэх', 'countryside_fee': '*Орон нутгийн хүргэлтийн үнэ', 'accepts_cod': '*Бэлнээр төлбөр авах эсэх',
        'tin': '*Татвар төлөгчийн дугаар', 'vat_payer': '*НӨАТ төлөгч эсэх', 'commission_rate': '*Тусгай шимтгэлийн хувь', 'created_at': 'Нээсэн огноо'}),
    'CATEGORY': ('market.Category', 'Барааны ангилал (хоёр түвшин)', {
        'id': 'Анхдагч түлхүүр', 'parent_id': 'Эцэг ангилал', 'name': 'Нэр', 'slug': 'Хаягт орох нэр', 'emoji': 'Дүрс тэмдэг', 'sort': 'Эрэмбэ'}),
    'PRODUCT': ('market.Product', 'Дэлгүүрийн бараа', {
        'id': 'Анхдагч түлхүүр', 'store_id': 'Дэлгүүр', 'category_id': 'Ангилал', 'name': 'Барааны нэр', 'description': 'Тайлбар', 'price': 'Үнэ, ₮',
        'stock': 'Үлдэгдэл', 'image': 'Оруулсан зураг', 'image_url': 'Зургийн холбоос', 'status': 'ACTIVE, HIDDEN', 'sold': 'Зарагдсан тоо',
        'created_at': 'Нэмсэн огноо', 'updated_at': 'Зассан огноо'}),
    'STOCK_RECEIPT': ('market.StockReceipt', 'Бараа орлого авсан бичлэг', {
        'id': 'Анхдагч түлхүүр', 'product_id': 'Бараа', 'store_id': 'Дэлгүүр', 'quantity': 'Орсон тоо', 'note': 'Тэмдэглэл',
        'stock_after': 'Орлогын дараах үлдэгдэл', 'created_at': 'Огноо'}),
    'CART': ('market.Cart', 'Хэрэглэгчийн сагс', {
        'id': 'Анхдагч түлхүүр', 'customer_id': 'Эзэмшигч', 'created_at': 'Үүсгэсэн огноо', 'updated_at': 'Зассан огноо'}),
    'CART_ITEM': ('market.CartItem', 'Сагсны мөр', {
        'id': 'Анхдагч түлхүүр', 'cart_id': 'Сагс', 'product_id': 'Бараа', 'quantity': 'Тоо ширхэг'}),
    'ORDER': ('market.Order', 'Хэрэглэгчийн нэг удаагийн захиалга', {
        'id': 'Анхдагч түлхүүр', 'customer_id': 'Захиалагч', 'buyer_name': '*Бүртгэлгүй худалдан авагчийн нэр', 'source': '*Захиалгын суваг',
        'pay_token': '*Төлбөрийн холбоосын түлхүүр', 'order_number': 'Захиалгын дугаар', 'phone': 'Хүлээн авах утас', 'address': 'Хүргэх хаяг',
        'note': 'Нэмэлт тайлбар', 'total_amount': 'Нийт дүн, ₮', 'payment_status': 'PENDING, PAID, COD, FAILED',
        'payment_method': 'TRANSFER, COD', 'region': 'Аймаг, хот', 'zone': '*Хүргэлтийн бүс', 'created_at': 'Захиалсан огноо'}),
    'SUB_ORDER': ('market.SubOrder', 'Захиалгын нэг дэлгүүрт ноогдох хэсэг', {
        'id': 'Анхдагч түлхүүр', 'order_id': 'Захиалга', 'store_id': 'Дэлгүүр', 'sub_total': 'Барааны дүн, ₮', 'delivery_fee': 'Хүргэлтийн төлбөр, ₮',
        'commission': '*Платформын шимтгэл', 'payout': '*Дэлгүүрт очих дүн', 'status': 'PENDING, COMPLETED, CANCELLED'}),
    'ORDER_ITEM': ('market.OrderItem', 'Захиалгын мөр', {
        'id': 'Анхдагч түлхүүр', 'sub_order_id': 'Дэлгүүрийн захиалга', 'product_id': 'Бараа', 'name': 'Захиалах үеийн нэр',
        'quantity': 'Тоо ширхэг', 'unit_price': 'Захиалах үеийн нэгж үнэ, ₮'}),
    'PAYMENT': ('market.Payment', 'Захиалгын төлбөр', {
        'id': 'Анхдагч түлхүүр', 'order_id': 'Захиалга', 'method': 'Төлбөрийн хэлбэр', 'amount': 'Дүн, ₮', 'status': 'PENDING, PAID, FAILED',
        'reference': 'Гүйлгээний лавлах дугаар', 'paid_at': 'Төлбөр баталгаажсан огноо', 'reported_at': '«Би шилжүүлсэн» гэсэн огноо',
        'payer_note': 'Төлөгчийн тэмдэглэл'}),
    'DELIVERY': ('market.Delivery', 'Дэлгүүрийн захиалгын хүргэлт', {
        'id': 'Анхдагч түлхүүр', 'sub_order_id': 'Дэлгүүрийн захиалга', 'phone': 'Утас', 'address': 'Хаяг', 'note': 'Тайлбар',
        'fee': 'Хүргэлтийн төлбөр, ₮', 'shipped_at': '*Илгээсэн огноо', 'delivered_at': 'Хүлээн авсан огноо'}),
    'REVIEW': ('market.Review', 'Хүлээн авсан барааны үнэлгээ', {
        'id': 'Анхдагч түлхүүр', 'product_id': 'Бараа', 'customer_id': 'Үнэлсэн хэрэглэгч', 'order_id': 'Захиалга', 'rating': '1–5 од',
        'comment': 'Сэтгэгдэл', 'created_at': 'Огноо'}),
}
SQL = {'BigAutoField': 'bigint', 'AutoField': 'int', 'ForeignKey': 'bigint', 'OneToOneField': 'bigint', 'CharField': 'varchar', 'SlugField': 'varchar',
       'FileField': 'varchar', 'TextField': 'text', 'DateTimeField': 'datetime', 'PositiveIntegerField': 'int', 'PositiveSmallIntegerField': 'smallint',
       'BooleanField': 'boolean', 'DecimalField': 'decimal'}

out = []
for table, (label, row, meaning) in TABLES.items():
    model = apps.get_model(label)
    cols = []
    for f in model._meta.fields:
        if f.column not in meaning:
            if table == 'AUTH_USER':
                continue
            raise SystemExit(f'{table}.{f.column} has no description')
        kind = SQL[f.get_internal_type()]
        if f.is_relation and f.related_model._meta.label == 'auth.User':
            kind = 'int'
        if kind == 'varchar':
            kind = f'varchar({f.max_length})'
        keys = [k for k, on in (('PK', f.primary_key), ('FK', f.is_relation), ('UQ', f.unique and not f.primary_key)) if on]
        text = meaning[f.column]
        cols.append({'name': f.column, 'type': kind, 'keys': ' '.join(keys), 'null': bool(f.null),
                     'text': text.lstrip('*'), 'extra': text.startswith('*')})
    unused = set(meaning) - {c['name'] for c in cols}
    if unused:
        raise SystemExit(f'{table}: described but not in the model: {unused}')
    out.append({'table': table, 'db': model._meta.db_table, 'row': row, 'columns': cols,
                'unique': [list(c.fields) for c in model._meta.constraints if hasattr(c, 'fields')] + [list(u) for u in model._meta.unique_together]})

target = ROOT / 'docs/report/thesis/tables.json'
target.write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(len(out), 'tables,', sum(len(t['columns']) for t in out), 'columns ->', target.relative_to(ROOT))
