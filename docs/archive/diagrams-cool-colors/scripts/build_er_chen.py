"""Draws the Focus ER diagram in the classic (Chen) style: rectangles = entities, diamonds = relationships,
ovals = attributes (the key underlined), 1 / N on the lines. Output: docs/focus-er-chen.svg.

The entities are exactly the tables the system keeps for the use cases of the diagram (market/models.py), so the
ER and the running site say the same thing:
  * ЗОЧИН is not an entity: a visitor who has not signed up leaves no data behind.
  * There is no price history table: «Үнэ шинэчлэх» changes PRODUCT.үнэ, and an order keeps the price it was sold at
    in ORDER_ITEM.нэгж үнэ.
  * An order of several shops is split into one SUB_ORDER per shop; the status and the delivery belong to it.

    python3 scripts/build_er_chen.py
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'docs' / 'focus-er-chen.svg'
W, H = 3150, 2700
EW, EH = 150, 46      # entity box
DW, DH = 156, 78      # relationship diamond
SLATE, LINK, INK = '#475569', '#64748b', '#0f172a'
# one cool colour per group, the same as in the other diagrams: (solid, oval fill)
GROUPS = {
    'admin': ('#7C3AED', '#F5F3FF'), 'seller': ('#0E7490', '#ECFEFF'), 'customer': ('#2563EB', '#EFF6FF'),
    'catalog': ('#047857', '#ECFDF5'), 'order': ('#4F46E5', '#EEF2FF'), 'review': ('#1E3A8A', '#F1F5F9'),
}
GROUP = {
    'ADMIN': 'admin', 'SELLER': 'seller', 'CUSTOMER': 'customer', 'CART': 'customer', 'CART_ITEM': 'customer',
    'STORE': 'catalog', 'CATEGORY': 'catalog', 'PRODUCT': 'catalog', 'STOCK_RECEIPT': 'catalog', 'ORDER': 'order',
    'SUB_ORDER': 'order', 'ORDER_ITEM': 'order', 'PAYMENT': 'order', 'DELIVERY': 'order', 'REVIEW': 'review',
}

# name: (x, y, attributes (the first is the key), arc centre in degrees (0 = right, 90 = down), span, radius);
# a crowded entity (arc centre None) gets its attributes at the given offsets instead, in the free space around it
E = {
    'SELLER':        (700, 200, ['id', 'нэр', 'утас', 'нууц үг'], -90, 140, 150),
    'STORE':         (700, 560, ['id', 'нэр', 'тайлбар', 'утас', 'хүргэлтийн үнэ', 'төлөв'], None, 0,
                      [(-170, -60), (-230, -150), (-110, -210), (130, -200), (310, -90), (170, -135)]),
    'ADMIN':         (220, 560, ['id', 'нэвтрэх нэр', 'нууц үг'], -125, 90, 150),
    'CATEGORY':      (220, 1000, ['id', 'нэр', 'эцэг ангилал', 'эрэмбэ'], 180, 110, 150),
    'PRODUCT':       (700, 1000, ['id', 'нэр', 'тайлбар', 'үнэ', 'үлдэгдэл', 'зураг', 'төлөв'], None, 0,
                      [(-170, -60), (-230, -150), (-195, -100), (140, -180), (260, -130), (360, -70), (140, -70)]),
    'STOCK_RECEIPT': (220, 1450, ['id', 'тоо ширхэг', 'тэмдэглэл', 'үлдэгдэл', 'огноо'], 120, 110, 170),
    'REVIEW':        (700, 1660, ['id', 'үнэлгээ (1–5)', 'сэтгэгдэл', 'огноо'], 90, 120, 160),
    'DELIVERY':      (1450, 200, ['id', 'утас', 'хаяг', 'илгээсэн огноо', 'хүргэгдсэн огноо'], -90, 150, 170),
    'SUB_ORDER':     (1450, 560, ['id', 'барааны дүн', 'хүргэлтийн төлбөр', 'төлөв'], -40, 56, 230),
    'ORDER_ITEM':    (1450, 1000, ['id', 'нэр', 'тоо', 'нэгж үнэ'], 25, 90, 170),
    'CART_ITEM':     (1450, 1400, ['id', 'тоо ширхэг'], 100, 70, 150),
    'PAYMENT':       (2200, 200, ['id', 'арга', 'дүн', 'төлөв', 'огноо'], -60, 120, 170),
    'ORDER':         (2200, 560, ['id', 'дугаар', 'утас', 'хаяг', 'нийт дүн', 'төлбөрийн хэлбэр', 'төлбөрийн төлөв', 'огноо'], 0, 130, 250),
    'CUSTOMER':      (2200, 1000, ['id', 'нэр', 'утас', 'нууц үг', 'хаяг'], 180, 110, 210),
    'CART':          (2200, 1400, ['id', 'үүссэн огноо'], 55, 70, 150),
}

# diamond: (x, y, label, [(entity, cardinality), (entity, cardinality)])
R = [
    (700, 380, 'эзэмшинэ',       [('SELLER', '1'), ('STORE', '1')]),
    (460, 560, 'баталгаажуулна', [('ADMIN', '1'), ('STORE', 'N')]),
    (220, 780, 'хариуцна',       [('ADMIN', '1'), ('CATEGORY', 'N')]),
    (460, 1000, 'хамаарна',      [('CATEGORY', '1'), ('PRODUCT', 'N')]),
    (700, 780, 'байршуулна',     [('STORE', '1'), ('PRODUCT', 'N')]),
    (460, 1225, 'орлогодно',     [('PRODUCT', '1'), ('STOCK_RECEIPT', 'N')]),
    (700, 1330, 'үнэлэгдэнэ',    [('PRODUCT', '1'), ('REVIEW', 'N')]),
    (1075, 560, 'гүйцэтгэнэ',    [('STORE', '1'), ('SUB_ORDER', 'N')]),
    (1450, 380, 'хүргэгдэнэ',    [('SUB_ORDER', '1'), ('DELIVERY', '1')]),
    (1825, 560, 'хуваагдана',    [('ORDER', '1'), ('SUB_ORDER', 'N')]),
    (2200, 380, 'төлөгдөнө',     [('ORDER', '1'), ('PAYMENT', '1')]),
    (1450, 780, 'агуулна',       [('SUB_ORDER', '1'), ('ORDER_ITEM', 'N')]),
    (1075, 1000, 'орно',         [('PRODUCT', '1'), ('ORDER_ITEM', 'N')]),
    (1075, 1200, 'багтана',      [('PRODUCT', '1'), ('CART_ITEM', 'N')]),
    (1825, 1400, 'агуулна',      [('CART', '1'), ('CART_ITEM', 'N')]),
    (2200, 1200, 'эзэмшинэ',     [('CUSTOMER', '1'), ('CART', '1')]),
    (2200, 780, 'захиална',      [('CUSTOMER', '1'), ('ORDER', 'N')]),
]
# CUSTOMER — бичнэ — REVIEW goes round the bottom: REVIEW → diamond → corner → corner → CUSTOMER
BICHNE = dict(d=(1450, 1660), path=[(2620, 1660), (2620, 1000)])


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;')


def edge_point(cx, cy, tx, ty, hw, hh):
    """Where the line from the shape centre to (tx,ty) leaves a box of half sizes hw,hh."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    t = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * t, cy + dy * t


lines, shapes, labels = [], [], []


def line(x1, y1, x2, y2, colour=LINK):
    lines.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{colour}" stroke-width="1.6"/>')


def card(ex, ey, dx_, dy_, text):
    """Cardinality on the line, just outside the entity box."""
    n = math.hypot(dx_, dy_) or 1
    ux, uy = dx_ / n, dy_ / n
    px, py = edge_point(ex, ey, ex + ux * 500, ey + uy * 500, EW / 2, EH / 2)
    lx, ly = px + ux * 16 - uy * 12, py + uy * 16 + ux * 12
    labels.append(f'<text x="{lx:.0f}" y="{ly + 5:.0f}" text-anchor="middle" font-size="16" font-weight="700" fill="{INK}">{text}</text>')


def diamond(x, y, label):
    shapes.append(f'<polygon points="{x},{y - DH / 2} {x + DW / 2},{y} {x},{y + DH / 2} {x - DW / 2},{y}" fill="{SLATE}"/>')
    shapes.append(f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="14" fill="#fff">{esc(label)}</text>')


for name, (x, y, attrs, ang, span, rad) in E.items():
    n = len(attrs)
    solid, soft = GROUPS[GROUP[name]]
    for i, a in enumerate(attrs):
        if ang is None:
            ax, ay = x + rad[i][0], y + rad[i][1]
        else:
            t = math.radians(ang + (0 if n == 1 else (i / (n - 1) - 0.5) * span))
            r = rad + (48 if i % 2 else 0)
            ax, ay = x + r * math.cos(t), y + r * math.sin(t)
        rx = max(40, 12 + 4.6 * len(a))
        line(x, y, ax, ay, solid)
        shapes.append(f'<ellipse cx="{ax:.0f}" cy="{ay:.0f}" rx="{rx:.0f}" ry="17" fill="{soft}" stroke="{solid}" stroke-width="1.4"/>')
        shapes.append(f'<text x="{ax:.0f}" y="{ay + 4.5:.0f}" text-anchor="middle" font-size="13" fill="{INK}"'
                      + (' text-decoration="underline" font-weight="700"' if i == 0 else '') + f'>{esc(a)}</text>')

for dx, dy, label, ends in R:
    for ent, c in ends:
        ex, ey = E[ent][0], E[ent][1]
        line(ex, ey, dx, dy)
        card(ex, ey, dx - ex, dy - ey, c)
    diamond(dx, dy, label)

# бичнэ: REVIEW — N — (diamond) — 1 — CUSTOMER, drawn round the bottom right
bx, by = BICHNE['d']
rv, cu = E['REVIEW'], E['CUSTOMER']
line(rv[0], rv[1], bx, by)
card(rv[0], rv[1], bx - rv[0], by - rv[1], 'N')
pts = [(bx, by)] + BICHNE['path'] + [(cu[0], cu[1])]
for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
    line(x1, y1, x2, y2)
card(cu[0], cu[1], 1, 0, '1')
diamond(bx, by, 'бичнэ')

# бүртгэнэ: STORE — 1 — (diamond) — N — STOCK_RECEIPT, goes down the left of PRODUCT (x = 590)
st, sr = E['STORE'], E['STOCK_RECEIPT']
line(st[0], st[1], 590, 760)
line(590, 760, 590, 1450)
card(st[0], st[1], 590 - st[0], 760 - st[1], '1')
line(590, 1450, sr[0], sr[1])
card(sr[0], sr[1], 1, 0, 'N')
diamond(590, 1450, 'бүртгэнэ')

for name, (x, y, *_rest) in E.items():
    shapes.append(f'<rect x="{x - EW / 2}" y="{y - EH / 2}" width="{EW}" height="{EH}" rx="4" fill="{GROUPS[GROUP[name]][0]}"/>')
    shapes.append(f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">{name}</text>')

# use case → entities, under the drawing
MAP = [
    ('Бараа хайж үзэх', 'PRODUCT, CATEGORY, STORE, REVIEW (★ дундаж)'),
    ('Бүртгүүлэх', 'CUSTOMER (нэр, утас, нууц үг)'),
    ('Сагсанд бараа нэмж, хасах', 'CART, CART_ITEM, PRODUCT'),
    ('Бараа захиалах', 'ORDER, SUB_ORDER (дэлгүүр бүрээр), ORDER_ITEM'),
    ('   «include» Хаяг оруулах', 'ORDER.утас, хаяг → DELIVERY'),
    ('   «include» Төлбөр сонгох', 'ORDER.төлбөрийн хэлбэр, PAYMENT'),
    ('Захиалга цуцлах', 'ORDER.төлбөрийн төлөв, SUB_ORDER.төлөв, PRODUCT.үлдэгдэл (буцна)'),
    ('Хүлээн авсныг баталгаажуулах', 'SUB_ORDER.төлөв, DELIVERY.хүргэгдсэн огноо'),
    ('   «include» Бараа үнэлэх', 'REVIEW (CUSTOMER бичнэ, PRODUCT үнэлэгдэнэ)'),
    ('Дэлгүүр нээж тохируулах', 'SELLER, STORE (нэр, утас, тайлбар, хүргэлтийн үнэ)'),
    ('Бараа нэмж, хасах, засах', 'PRODUCT, CATEGORY'),
    ('Үнэ шинэчлэх', 'PRODUCT.үнэ (зарагдсан үнэ ORDER_ITEM.нэгж үнэ-д үлдэнэ)'),
    ('Бараа орлого авах', 'STOCK_RECEIPT, PRODUCT.үлдэгдэл'),
    ('Дэлгүүр баталгаажуулж, хаах', 'ADMIN, STORE.төлөв'),
    ('Ангилал нэмж, засах', 'ADMIN, CATEGORY'),
    ('Борлуулалтын статистик харах', 'ORDER, SUB_ORDER, PAYMENT-аас тооцоолно (тусдаа хүснэгтгүй)'),
]
ly = 2150
legend = [f'<text x="60" y="{ly - 34}" font-size="21" font-weight="700" fill="{INK}">Use case → ER харгалзаа</text>']
for i, (uc, ent) in enumerate(MAP):
    y = ly + i * 30
    legend.append(f'<text x="60" y="{y}" font-size="16" fill="{INK}">{esc(uc)}</text>')
    legend.append(f'<text x="560" y="{y}" font-size="16" fill="#1D4ED8" font-weight="700">{esc(ent)}</text>')
notes = [
    'ЗОЧИН (нэвтрээгүй хүн) хадгалагдах мэдээлэлгүй тул объект биш; бүртгүүлэхэд CUSTOMER болно.',
    'Нэг захиалга олон дэлгүүрийн бараатай бол дэлгүүр бүрт нэг SUB_ORDER үүснэ: төлөв, хүргэлт нь түүнийх.',
    'Дэлгүүрийн ★ = түүний барааны REVIEW-ийн дундаж (тусдаа хүснэгтгүй).',
    'Нэг захиалгын нэг барааг нэг хэрэглэгч нэг л удаа үнэлнэ.',
    'REVIEW нь аль захиалгын (ORDER) бараа болохыг хадгална (order_id): зөвхөн хүлээн авсан, төлсөн захиалгын барааг үнэлнэ.',
    'ORDER_ITEM нь барааны нэрийг хуулж хадгална: бараа устсан ч захиалгын түүх үлдэнэ.',
]
for i, t in enumerate(notes):
    legend.append(f'<text x="1720" y="{ly + i * 30}" font-size="15" fill="#555">• {esc(t)}</text>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">'
       f'<rect width="{W}" height="{H}" fill="#fff"/>'
       f'<text x="40" y="52" font-size="28" font-weight="700" fill="{INK}">Focus — ER диаграм</text>'
       f'<text x="40" y="84" font-size="16" fill="#555">Тэгш өнцөгт — объект (15), ромб — холбоос, зууван — атрибут (доогуур зураастай нь түлхүүр), 1 / N — холбоосын чанар. Объект бүр системийн хүснэгт бөгөөд use case-ээс гарсан (доорх хүснэгт).</text>'
       + '<g transform="translate(170,150)">' + ''.join(lines) + ''.join(shapes) + ''.join(labels) + '</g>'
       + '<g transform="translate(40,0)">' + ''.join(legend) + '</g></svg>')
OUT.write_text(svg, encoding='utf-8')
print('written', OUT, len(E), 'entities,', len(R) + 2, 'relationships')
