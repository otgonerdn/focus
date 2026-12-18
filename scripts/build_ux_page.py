"""Writes docs/focus-ux.html: how much each screen asks of its user, Focus against Shoppy.mn and AliExpress, and the
screen design of every use case of the diagram (boundary, control and entity classes).

Focus figures come from docs/mockups/manifest.json, measured by scripts/capture_mockups.mjs on the running site.
Shoppy.mn and AliExpress were measured by hand with the same rules on 2026-11-29 (desktop, 1440x900, after load,
without scrolling); their pages change every day, so treat them as a snapshot.
"""
import html
import json
import math
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / 'docs'
shots = {m['file']: m for m in json.loads((DOCS / 'mockups/manifest.json').read_text())}
e = html.escape


def focus(file):
    return shots[file]['metrics']


# controls = visible links, buttons and fields; above = of those, the ones in the first 900 px; words = visible text
COMPARE = [
    ('Нүүр хуудас', {
        'Shoppy.mn': dict(controls=89, above=42, words=337, images=87, dom=1180),
        'AliExpress': dict(controls=224, above=35, words=4068, images=435, dom=3840),
        'Focus': None, 'focus_file': '00-guest-home'}),
    ('Барааны жагсаалт', {
        'Shoppy.mn': dict(controls=436, above=109, words=1311, images=168, dom=3949),
        'AliExpress': dict(controls=253, above=44, words=1486, images=115, dom=2069),
        'Focus': None, 'focus_file': '01-guest-browse'}),
    ('Барааны хуудас', {
        'Shoppy.mn': dict(controls=108, above=74, words=806, images=50, dom=907),
        'AliExpress': dict(controls=96, above=16, words=571, images=56, dom=1088),
        'Focus': None, 'focus_file': '03-guest-product'}),
]
for _, row in COMPARE:
    m = focus(row['focus_file'])
    row['Focus'] = dict(controls=m['controls'], above=m['aboveFold'], words=m['words'], images=m['images'], dom=m['dom'])

SITES = ['Shoppy.mn', 'AliExpress', 'Focus']
METRICS = [('controls', 'Control (товч, холбоос, талбар)'), ('above', 'Эхний дэлгэцэнд харагдах control'),
           ('words', 'Үгийн тоо'), ('dom', 'Хуудасны элемент (DOM)')]


def bits(n):
    """Hick-Hyman: the time to choose grows with log2(n + 1) of the choices on offer."""
    return math.log2(n + 1)


def read_min(words):
    return words / 200  # a common silent-reading speed of about 200 words per minute

# --------------------------------------------------------------------------------------------------- use cases
# n, name, actor, include-of, screen file, url, primary action, chunks (what the eye groups), control class,
# Django views that realise it, entities (names of docs/focus-er-chen.svg)
UCS = [
    ('1', 'Бараа хайж үзэх', 'Зочин', None, '01-guest-browse', '/products/', 'Барааг нээх',
     ['Толгой (хайлт, сагс)', 'Шүүлтүүр', 'Хэрэглэгдсэн шүүлтүүр', 'Эрэмбэ', 'Барааны жагсаалт', 'Хуудаслалт'],
     'ProductSearchControl', 'home, catalog, categories, product_detail, suggest', 'PRODUCT, CATEGORY, STORE'),
    ('2', 'Бүртгүүлэх', 'Зочин', None, '04-guest-register', '/register/', 'Бүртгүүлэх',
     ['Нэвтрэх | Бүртгүүлэх таб', 'Нэр, утас, нууц үг', 'Бүртгүүлэх товч', 'Дэлгүүр нээх холбоос'],
     'RegistrationControl', 'register_view, login_view', 'CUSTOMER'),
    ('3', 'Сагсанд бараа нэмж, хасах', 'Хэрэглэгч', None, '05-customer-cart', '/cart/', 'Захиалах',
     ['Дэлгүүрийн бүлэг', 'Бараа: тоо +/−, хасах ×', 'Нийт дүн', 'Захиалах товч'],
     'CartControl', 'cart_add, cart_update, cart_view', 'CART, CART_ITEM, PRODUCT'),
    ('4', 'Бараа захиалах', 'Хэрэглэгч', None, '06-customer-checkout-address', '/checkout/', 'Захиалга баталгаажуулах',
     ['Алхам', '① Хаяг оруулах', '② Төлбөр сонгох', 'Захиалгын дүн', 'Баталгаажуулах товч'],
     'OrderControl', 'checkout', 'ORDER, SUB_ORDER, ORDER_ITEM'),
    ('4.1', 'Хаяг оруулах', 'Хэрэглэгч', '4', '06-customer-checkout-address', '/checkout/', '(4-ийн нэг хэсэг)',
     ['Утас', 'Аймаг, хот', 'Дүүрэг/сум, хороо/баг', 'Дэлгэрэнгүй хаяг'],
     'AddressControl', 'checkout (CheckoutForm, locations)', 'ORDER, DELIVERY'),
    ('4.2', 'Төлбөр сонгох', 'Хэрэглэгч', '4', '07-customer-payment', '/pay/…/', 'Би шилжүүлсэн',
     ['Алхам', 'Дансны мэдээлэл', 'Би шилжүүлсэн', 'Захиалгын дүн', 'Цуцлах'],
     'PaymentControl', 'checkout (сонголт), pay, pay_report', 'PAYMENT'),
    ('5', 'Захиалга цуцлах', 'Хэрэглэгч', None, '08-customer-order-cancel', '/orders/…/', 'Захиалга цуцлах',
     ['Захиалгын төлөв', 'Бараа', 'Цуцлах товч'],
     'OrderCancelControl', 'order_cancel', 'ORDER, SUB_ORDER, PRODUCT'),
    ('6', 'Хүлээн авсныг баталгаажуулах', 'Хэрэглэгч', None, '09-customer-confirm-receipt', '/orders/…/', 'Хүлээн авснаа баталгаажуулах',
     ['Төлөвийн шугам', 'Бараа', 'Баталгаажуулах товч'],
     'ReceiptConfirmControl', 'confirm_received', 'SUB_ORDER, DELIVERY'),
    ('6.1', 'Бараа үнэлэх', 'Хэрэглэгч', '6', '10-customer-rate-goods', '/orders/…/#review', 'Илгээх',
     ['Бараа', 'Од 1–5', 'Сэтгэгдэл', 'Илгээх товч'],
     'ReviewControl', 'review_create', 'REVIEW, CUSTOMER, PRODUCT'),
    ('7', 'Дэлгүүр нээж тохируулах', 'Борлуулагч', None, '11-seller-shop-settings', '/seller/shop/', 'Хадгалах',
     ['Цэс', 'Дэлгүүрийн мэдээлэл', 'Хүргэлтийн нөхцөл', 'Хадгалах товч'],
     'StoreSetupControl', 'seller_register, shop_settings', 'SELLER, STORE'),
    ('8', 'Бараа нэмж, хасах, засах', 'Борлуулагч', None, '14-seller-product-form', '/seller/products/new/', 'Хадгалах',
     ['Цэс', 'Нэр, ангилал, төлөв', 'Үнэ, үлдэгдэл', 'Зураг', 'Тайлбар', 'Хадгалах товч'],
     'ProductEditControl', 'product_create, product_edit, product_toggle, product_delete', 'PRODUCT, CATEGORY'),
    ('9', 'Үнэ шинэчлэх', 'Борлуулагч', None, '13b-seller-update-price', '/seller/products/', 'Үнэ хадгалах',
     ['Барааны мөр', 'Шинэ үнэ', 'Хадгалах'],
     'PriceUpdateControl', 'product_price', 'PRODUCT'),
    ('10', 'Бараа орлого авах', 'Борлуулагч', None, '13c-seller-receive-goods', '/seller/products/', 'Бараа орлого авах',
     ['Барааны мөр', 'Орсон тоо', 'Тэмдэглэл', 'Бүртгэх'],
     'StockReceiptControl', 'product_restock, stock_history', 'STOCK_RECEIPT, PRODUCT'),
    ('11', 'Дэлгүүр баталгаажуулж, хаах', 'Admin', None, '16-admin-approve-and-close-shops', '/manage/', 'Баталгаажуулах / Хаах',
     ['Дэлгүүрийн жагсаалт', 'Төлөв', 'Баталгаажуулах, Хаах'],
     'StoreApprovalControl', 'dashboard, store_status', 'STORE, ADMIN'),
    ('12', 'Ангилал нэмж, засах', 'Admin', None, '17-admin-categories', '/manage/categories/', 'Ангилал нэмэх',
     ['Ангиллын мод', 'Нэр, дүрс, эрэмбэ', 'Хадгалах товч'],
     'CategoryControl', 'categories, category_save, category_delete', 'CATEGORY'),
    ('13', 'Борлуулалтын статистик харах', 'Admin', None, '16b-admin-statistics-totals', '/manage/', '— (зөвхөн харах)',
     ['Нийт борлуулалт', 'Төлөгдсөн захиалга', 'Дэлгүүр тус бүрээр'],
     'SalesStatisticsControl', 'dashboard (platform_stats)', 'ORDER, SUB_ORDER, PAYMENT'),
]
# --------------------------------------------------------------------------------------------------- ideas taken
# per use case: what Shoppy.mn showed, what AliExpress showed (only what was seen on 2026-11-29, otherwise "—"),
# how Focus does it, and why that is easier
IDEAS = {
    '1': ('«АНГИЛАЛ» товч ба mega menu, ангиллын тойрог дүрс, хуудаслалт',
          'Ангиллын хуудас (зүүн талд таб, баруун талд тойрог зураг), шүүлтүүрийн чип, хайлтын санал',
          '«Бараа эсвэл дэлгүүр хайх», дэлгүүр/бараа гэж бүлэглэсэн санал; ангилал нэг товчинд (mega menu); шүүлтүүр −/+ хэсгүүдтэй, хэрэглэгдсэн шүүлтүүр чипээр; «‹ Өмнөх 1 2 3 Дараах ›»',
          'Ангилал нүүрэнд нэг л газар; хоосон утгатай шүүлтүүр нуугдана; шүүлтүүрийг нэг даралтаар арилгана; карт бүр нэг линк (4 → 3 control); барааны хуудсанд борлуулагч нэрний доор, үлдэгдэл тоо ширхэгийн хажууд (Shoppy.mn).'),
    '2': ('Толгойд «Нэвтрэх»', '«Sign in / Register» нэг картад, таб',
          'Нэвтрэх | Бүртгүүлэх таб нэг картад, цэс, хайлтгүй цэвэр хуудас; жишээ placeholder; нууц үг харах 👁; алдаа талбарын доор улаанаар',
          '3 талбар, 10 control. Алдааг илгээхээс өмнө харуулж, дахин бөглөлтийг багасгана.'),
    '3': ('Толгойд «Сагс» дүрс', 'Сагсны дүрс дээр тоолуур',
          'Сагсны дүрсний буланд улаан тоолуур (хоосон бол нуугдана); дэлгүүрээр бүлэглэсэн сагс; +/−/×',
          'Купон, үнэгүй хүргэлтийн босго зэрэг диаграмд байхгүй зүйлгүй: зөвхөн нэмэх, хасах. Мөр бүр нэг линк, «−» 1 дээр зогсоно (санамсаргүй хасахгүй), «30,000 × 2 = 60,000», утсан дээр «Төлөх дүн · Захиалах» доод талд үргэлж харагдана.'),
    '4': ('—', 'Checkout нэг хуудсанд',
          'Сагс → Хаяг, төлбөр → Баталгаажилт; хуудас дотор ① Хаяг оруулах ② Төлбөр сонгох («include» 2)',
          'Диаграмын 2 «include» хуудсан дээр дугаартай харагдана. Дутуу талбар, сонгоогүй төлбөрийг илгээхээс өмнө улаанаар хэлнэ.'),
    '4.1': ('—', '—', 'Аймаг, хот → дүүрэг, сум → хороо, баг → дэлгэрэнгүй; бүгд заавал, жишээтэй; дараагийн удаа автоматаар бөглөгдөнө',
            'Монголын хаягийн бүтэцтэй; хаягаа дахин бичихгүй.'),
    '4.2': ('Олон төлбөрийн хэлбэр', '—', 'Дансаар шилжүүлэх эсвэл хүргэлтээр бэлнээр: 2 сонголт, урьдчилан сонгогдоогүй; бэлэн мөнгөний хязгааргүй',
            'Сонголт цөөн (Хикийн хууль); хэрэглэгч өөрөө ухамсартай сонгоно.'),
    '5': ('—', '—', 'Захиалгын дэлгэрэнгүйд нэг «Захиалга цуцлах» товч, бараа нөөцөд буцна', '3 бүлэг, нэг товч.'),
    '6': ('—', '«Confirm received» товч, захиалгын төлөвүүд', 'Дээр нь төлөв үгээр, доор нь diagram-ын зам огноотой (Захиалсан → Төлөгдсөн → Хүлээн авсан); таб: Бүгд · Төлөх · Хүлээн авах · Үнэлэх; жагсаалтаас шууд «Хүлээн авснаа баталгаажуулах»',
          'Захиалга хаана явааг нэг харцаар ойлгоно. Жагсаалтад захиалга бүр төлөв, бараа, хүлээгдэж буй ганц алхмаа (Төлөх / Хүлээн авснаа баталгаажуулах / Бараа үнэлэх) харуулна; 10-аар хуудаслана.'),
    '6.1': ('—', 'Хүлээн авсны дараа үнэлгээ',
            'Баталгаажуулмагц «Бараагаа үнэлэх» хэсэг рүү шууд шилжинэ (#review); 1–5 од, сэтгэгдэл заавал биш',
            '«include» харилцааг хэрэглэгч алхам болгон мэдэрнэ; хүлээн авсан хүн л үнэлнэ; од урьдчилан сонгогдоогүй, сонгосон үнэлгээ үгээр («Сайн») гарна.'),
    '7': ('Толгойд «Хамтран ажиллах»', '—', 'Цэнхэр туузны баруун үзүүрт «Дэлгүүр нээх» товч; нэг дэлгэцийн бүртгэл; баталгаажтал «хүлээж байна» тууз',
          'Борлуулагч болох зам ил; админы баталгааг хүлээж байгааг тодорхой хэлнэ.'),
    '8': ('—', '—', 'Нэг маягт: нэр, ангилал, үнэ, үлдэгдэл, зураг, тайлбар; жишээтэй, илгээхээс өмнө шалгана. Жагсаалтад «…» цэс: Засах · Нуух · Устгах (бичигтэй)', '6 бүлэг, 8 талбар; мөр бүрд нэг харандаа (үнэ).'),
    '9': ('—', '—', 'Жагсаалтаас шууд үнэ солих; самбарт «Үнэ шинэчлэх» карт', 'Тусдаа хуудас нээлгүй нэг мөрөнд.'),
    '10': ('—', '—', 'Жагсаалтаас шууд «Бараа орлого авах»; самбарын карт үлдэгдэл бага бараа руу шууд хөтөлнө; бага үлдэгдэл шар өнгөтэй', 'Нэг мөрөнд, түүх нь мөрдөх боломжтой.'),
    '11': ('—', '—', 'Хүлээгдэж буй дэлгүүр эхэнд, барааны тоотой; «Баталгаажуулах», «Хаах» (хаахаас өмнө асууна); баталгаажсан дэлгүүр нүүрэнд ✓ тэмдэгтэй', 'Нэг дэлгэц; баталгаа нь худалдан авагчид харагдана.'),
    '12': ('—', '—', 'Ангиллын мод: нэр дээр дарж засна, устгах товч зөвхөн хоосон ангилалд; дэд ангилал, барааны тоо; маягт: нэр, эрэмбэ, эцэг ангилал', '3 бүлэг; 62 → 40 control.'),
    '13': ('—', '—', 'Нийт борлуулалт, төлөгдсөн захиалга, дэлгүүр тус бүрээр (зураасан график)', 'Тоонууд нэг дэлгэцэнд.'),
}

# control budget of the first screen: on a screen where the user fills in / decides, ≤ 5 bits (≤ 31 controls, ≤ 8 fields);
# on a screen the user scans (browse, lists), ≤ 6 bits (≤ 63 controls); in both, ≤ 7 information chunks (Miller)
SCAN = {'1', '11', '12', '13'}


def budget(n):
    return 63 if n in SCAN else 31


# the block shots (a part of a page) were measured on their whole page
WHOLE_PAGE = {'13b-seller-update-price': '13-seller-products', '13c-seller-receive-goods': '13-seller-products', '16b-admin-statistics-totals': '16-admin-approve-and-close-shops'}


def ucm(file):
    m = shots[file].get('metrics') or shots[WHOLE_PAGE[file]]['metrics']
    return m


def bar_rows(metric):
    rows = []
    for title, row in COMPARE:
        top = max(row[s][metric] for s in SITES) or 1
        cells = ''.join(
            f'<div class="bar"><span class="who">{s}</span><span class="track"><span class="fill {"me" if s == "Focus" else ""}" style="width:{row[s][metric] * 100 / top:.0f}%"></span></span><b>{row[s][metric]:,}</b></div>'
            for s in SITES)
        rows.append(f'<div class="cmp"><h4>{e(title)}</h4>{cells}</div>')
    return ''.join(rows)


def table():
    head = ''.join(f'<th>{e(t)}</th>' for t in ['Хуудас', 'Сайт', 'Control', 'Эхний дэлгэцэнд', 'Шийдвэрийн бит¹', 'Үг', 'Унших хугацаа²', 'Элемент (DOM)'])
    body = []
    for title, row in COMPARE:
        for i, s in enumerate(SITES):
            r = row[s]
            body.append(f'<tr class="{"me" if s == "Focus" else ""}">' + (f'<td rowspan="3"><b>{e(title)}</b></td>' if i == 0 else '')
                        + f'<td>{s}</td><td>{r["controls"]:,}</td><td>{r["above"]:,}</td><td>{bits(r["above"]):.1f}</td><td>{r["words"]:,}</td>'
                        + f'<td>{read_min(r["words"]):.1f} мин</td><td>{r["dom"]:,}</td></tr>')
    return f'<table class="data"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def bce(uc):
    """Robustness diagram of one use case: actor → boundary (screen) → control → entities."""
    n, name, actor, _, _, url, *_rest = uc
    ctl, ents = uc[8], uc[10]
    ent_list = [x.strip() for x in ents.split(',')]
    h = 86 + max(0, len(ent_list) - 2) * 34
    cy = h / 2
    parts = [f'<svg viewBox="0 0 640 {h}" role="img" aria-label="Boundary, control, entity">',
             '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10" fill="none" stroke="#64748b"/></marker></defs>',
             f'<g stroke="#0f172a" fill="none" stroke-width="1.5"><circle cx="30" cy="{cy - 16}" r="7"/><path d="M30 {cy - 9}v18M18 {cy - 2}h24M30 {cy + 9}l-10 14M30 {cy + 9}l10 14"/></g>',
             f'<text x="30" y="{cy + 36}" text-anchor="middle" font-size="10" font-weight="700" fill="#2b7fff">{e(actor)}</text>',
             f'<line x1="48" y1="{cy}" x2="120" y2="{cy}" stroke="#64748b" marker-end="url(#ar)"/>',
             # boundary: circle with a bar on its left
             f'<g stroke="#2b7fff" stroke-width="1.6" fill="#e8f1ff"><line x1="128" y1="{cy - 16}" x2="128" y2="{cy + 16}"/><line x1="128" y1="{cy}" x2="136" y2="{cy}"/><circle cx="152" cy="{cy}" r="16"/></g>',
             f'<text x="152" y="{cy + 32}" text-anchor="middle" font-size="9.5" fill="#334155">{e(url)}</text>',
             f'<line x1="170" y1="{cy}" x2="268" y2="{cy}" stroke="#64748b" marker-end="url(#ar)"/>',
             # control: circle with an arrow head on top
             f'<g stroke="#0b8a5c" stroke-width="1.6" fill="#e4f7ee"><circle cx="290" cy="{cy}" r="16"/><path d="M286 {cy - 20}l6 4-6 4" fill="none"/></g>',
             f'<text x="290" y="{cy + 32}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0b8a5c">{e(ctl)}</text>']
    for i, ent in enumerate(ent_list):
        ey = cy + (i - (len(ent_list) - 1) / 2) * 34
        parts += [f'<line x1="308" y1="{cy}" x2="452" y2="{ey}" stroke="#64748b" marker-end="url(#ar)"/>',
                  # entity: circle with a line under it
                  f'<g stroke="#b87400" stroke-width="1.6" fill="#fff3d9"><circle cx="472" cy="{ey}" r="13"/><line x1="459" y1="{ey + 16}" x2="485" y2="{ey + 16}"/></g>',
                  f'<text x="494" y="{ey + 4}" font-size="11" font-weight="700" fill="#0f172a">{e(ent)}</text>']
    return ''.join(parts) + '</svg>'


cards = []
for uc in UCS:
    n, name, actor, parent, file, url, action, chunks, ctl, views, ents = uc
    m = ucm(file)
    ok = len(chunks) <= 7
    inc = f'<span class="chip">«include» → {parent}</span>' if parent else ''
    cards.append(f'''<article class="uc">
<header><span class="no">{n}</span><div><h3>{e(name)}</h3><p class="who"><span class="actor">{e(actor)}</span>{inc}</p></div></header>
<div class="grid2">
  <div>
    <div class="ctx">{bce(uc)}</div>
    <table class="spec">
      <tr><th>Дэлгэц (Boundary)</th><td><code>{e(url)}</code></td></tr>
      <tr><th>Гол үйлдэл</th><td><b>{e(action)}</b> (нэг дэлгэцэнд нэг гол товч)</td></tr>
      <tr><th>Мэдээллийн бүлэг</th><td><b class="{"good" if ok else "bad"}">{len(chunks)}</b> / 7: {e(" · ".join(chunks))}</td></tr>
      <tr><th>Control</th><td>{m["controls"]} нийт · {m["aboveFold"]} эхний дэлгэцэнд · {m["inputs"]} бөглөх талбар · {bits(m["aboveFold"]):.1f} бит</td></tr>
      <tr><th>Төсөв</th><td class="{"good" if m["aboveFold"] <= budget(n) else "bad"}">эхний дэлгэцэнд ≤ {budget(n)} control ({"харах" if n in SCAN else "бөглөх, шийдэх"} дэлгэц) · {"✓ багтсан" if m["aboveFold"] <= budget(n) else "✗ хэтэрсэн"}</td></tr>
      <tr><th>Авсан санаа</th><td>{e(IDEAS[n][2])}</td></tr>
      <tr><th>Давуу тал</th><td>{e(IDEAS[n][3])}</td></tr>
      <tr><th>Control class</th><td><code>{e(ctl)}</code></td></tr>
      <tr><th>Хэрэгжүүлсэн view</th><td><code>{e(views)}</code></td></tr>
      <tr><th>Entity (ER)</th><td><code>{e(ents)}</code></td></tr>
    </table>
  </div>
  <figure class="win"><div class="bar3"><i></i><i></i><i></i><span>{e(url)}</span></div><div class="view"><img src="mockups/{file}.png" alt="{e(name)}" loading="lazy"></div></figure>
</div>
</article>''')

ideas_rows = ''.join(f'<tr><td>{u[0]}</td><td>{e(u[1])}</td>' + ''.join(f'<td>{e(x)}</td>' for x in IDEAS[u[0]]) + '</tr>' for u in UCS)

n_ctl = len(UCS)
n_boundary = len({u[4] if u[4] not in WHOLE_PAGE else WHOLE_PAGE[u[4]] for u in UCS})
entities = sorted({x.strip() for u in UCS for x in u[10].split(',')})
summary_rows = ''.join(
    f'<tr><td>{u[0]}</td><td>{e(u[1])}</td><td>{e(u[2])}</td><td><code>{e(u[8])}</code></td><td>{len(u[7])}</td><td>{ucm(u[4])["controls"]}</td><td>{ucm(u[4])["aboveFold"]}</td>'
    f'<td class="{"good" if ucm(u[4])["aboveFold"] <= budget(u[0]) else "bad"}">≤ {budget(u[0])} {"✓" if ucm(u[4])["aboveFold"] <= budget(u[0]) else "✗"}</td></tr>' for u in UCS)
over = [u for u in UCS if ucm(u[4])['aboveFold'] > budget(u[0])]

f_prod, s_prod, a_prod = COMPARE[2][1]['Focus'], COMPARE[2][1]['Shoppy.mn'], COMPARE[2][1]['AliExpress']
f_list, s_list, a_list = COMPARE[1][1]['Focus'], COMPARE[1][1]['Shoppy.mn'], COMPARE[1][1]['AliExpress']


def less(a, b):
    return f'{(1 - a / b) * 100:.0f}%'


page = f'''<!doctype html>
<html lang="mn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Focus · Хэрэглэхэд хялбар байдлын шинжилгээ ба mock</title>
<style>
  :root {{ --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; --brand:#2b7fff; --bg:#f6f8fd; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font:14.5px/1.55 Inter,-apple-system,"Segoe UI",Roboto,sans-serif; }}
  main {{ max-width:1200px; margin:0 auto; padding:36px 24px 80px; }}
  h1 {{ font-size:30px; letter-spacing:-.02em; margin:0 0 6px; }} h2 {{ font-size:21px; margin:34px 0 10px; }} h3 {{ font-size:18px; margin:0; }} h4 {{ margin:0 0 6px; font-size:13px; }}
  .sub {{ color:var(--muted); max-width:85ch; margin:0 0 18px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:18px; padding:18px 20px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:16px 0; }}
  .kpi b {{ display:block; font-size:26px; color:var(--brand); }} .kpi span {{ color:var(--muted); font-size:12.5px; }}
  .cmps {{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px; }}
  .bar {{ display:grid; grid-template-columns:78px 1fr 58px; align-items:center; gap:8px; font-size:12px; margin:4px 0; }}
  .track {{ height:10px; background:#eef2f7; border-radius:99px; overflow:hidden; }} .fill {{ display:block; height:100%; background:#94a3b8; border-radius:99px; }} .fill.me {{ background:var(--brand); }}
  .bar b {{ text-align:right; font-variant-numeric:tabular-nums; }}
  table.data, table.sum {{ width:100%; border-collapse:collapse; background:#fff; font-size:12.5px; }}
  .data th, .data td, .sum th, .sum td {{ border-bottom:1px solid var(--line); padding:6px 9px; text-align:left; vertical-align:top; }}
  .data th, .sum th {{ background:#f1f5f9; }} tr.me td {{ background:#f3f8ff; font-weight:600; }}
  .rules li {{ margin:4px 0; }}
  .uc {{ background:#fff; border:1px solid var(--line); border-radius:20px; padding:20px; margin-top:22px; }}
  .uc > header {{ display:flex; gap:12px; align-items:center; margin-bottom:10px; }}
  .no {{ flex:none; min-width:38px; height:38px; padding:0 8px; border-radius:99px; background:var(--brand); color:#fff; font-weight:800; display:grid; place-items:center; }}
  .who {{ margin:4px 0 0; display:flex; gap:6px; }} .actor, .chip {{ font-size:11.5px; font-weight:600; border-radius:99px; padding:2px 9px; }}
  .actor {{ background:#e8f1ff; color:#1d4ed8; }} .chip {{ border:1px dashed #94a3b8; color:#475569; }}
  .grid2 {{ display:grid; grid-template-columns:1.05fr 1fr; gap:18px; align-items:start; }}
  .ctx {{ border:1px solid var(--line); border-radius:14px; padding:6px; background:#fbfcff; margin-bottom:10px; }} .ctx svg {{ width:100%; height:auto; display:block; }}
  .spec {{ width:100%; border-collapse:collapse; font-size:12.5px; }} .spec th {{ width:132px; text-align:left; color:var(--muted); font-weight:600; padding:4px 8px 4px 0; vertical-align:top; }} .spec td {{ padding:4px 0; }}
  .spec tr + tr th, .spec tr + tr td {{ border-top:1px solid var(--line); }}
  .good {{ color:#0b8a5c; }} .bad {{ color:#d63a63; }}
  code {{ background:#eef2f7; border-radius:5px; padding:1px 5px; font-size:11.5px; }}
  .win {{ margin:0; border:1px solid #cbd5e1; border-radius:12px; overflow:hidden; background:#fff; }}
  .bar3 {{ display:flex; gap:5px; align-items:center; padding:6px 9px; background:#eef2f7; border-bottom:1px solid #d9e0ea; }} .bar3 i {{ width:8px; height:8px; border-radius:50%; background:#cbd5e1; }}
  .bar3 span {{ margin-left:6px; background:#fff; border-radius:6px; padding:0 8px; font:11px ui-monospace,Menlo,monospace; color:#475569; }}
  .view img {{ display:block; width:100%; height:auto; }}
  .note {{ color:var(--muted); font-size:12px; }}
  .two {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
  @media print {{
    @page {{ size:A4 landscape; margin:9mm; }}
    body {{ background:#fff; font-size:11.5px; }} main {{ max-width:none; padding:0; }}
    .page {{ break-after:page; }} .uc {{ break-inside:avoid; break-after:page; border:none; padding:0; margin:0; }}
    .view {{ max-height:118mm; overflow:hidden; }}
    h2 {{ margin-top:0; }}
  }}
  @media (max-width:860px) {{ .grid2, .two, .cmps, .kpis {{ grid-template-columns:1fr; }} }}
</style></head><body><main>

<section class="page">
<h1>Focus · Хэрэглэхэд хялбар байдлын шинжилгээ ба mock</h1>
<p class="sub">Use case диаграмын 13 use case, 3 «include» дэлгэц бүрийг хэмжиж, Shoppy.mn ба AliExpress-тэй ижил аргаар харьцуулав. Зорилго нь хэрэглэгчийн санах ойд (ажлын санах ой) бага ачаалал өгөх, нэг дэлгэцэнд хэт олон зүйл оруулахгүй байх юм.</p>
<div class="kpis">
  <div class="card kpi"><b>{less(f_prod["controls"], s_prod["controls"])}</b><span>Барааны хуудас: Shoppy.mn-ээс цөөн control ({f_prod["controls"]} / {s_prod["controls"]})</span></div>
  <div class="card kpi"><b>{less(f_prod["words"], a_prod["words"])}</b><span>Барааны хуудас: AliExpress-ээс цөөн үг ({f_prod["words"]} / {a_prod["words"]})</span></div>
  <div class="card kpi"><b>{less(f_list["controls"], s_list["controls"])}</b><span>Барааны жагсаалт: Shoppy.mn-ээс цөөн control ({f_list["controls"]} / {s_list["controls"]})</span></div>
  <div class="card kpi"><b>{n_ctl}</b><span>Control class: use case бүрд нэг (13 + 3 «include»)</span></div>
</div>

<h2>1. Арга зүй</h2>
<div class="two">
<div class="card"><ul class="rules">
  <li><b>Control</b>: харагдаж буй холбоос, товч, бөглөх талбар бүр нэг сонголт. Сонголт олон байх тусам шийдвэр гаргахад удна.</li>
  <li><b>Хикийн хууль</b>: сонгох хугацаа ≈ b · log₂(n + 1). Эндээс «шийдвэрийн бит» = log₂(эхний дэлгэцэнд харагдах control + 1).</li>
  <li><b>Миллерийн 7 ± 2</b>: хүн нэг дор 5–9 бүлэг мэдээллийг санаж чадна. Тиймээс дэлгэц бүрийг ≤ 7 мэдээллийн бүлэгт багтаав.</li>
  <li><b>Үгийн тоо</b>: уншиж ойлгох ачаалал. Дунджаар минутад 200 үг уншина гэж тооцов.</li>
  <li><b>DOM элемент</b>: хуудасны бүтцийн нарийн төвөгтэй байдал, хөтчийн ачаалал.</li>
</ul></div>
<div class="card"><p class="note">Хэмжилт: Focus-ийн дэлгэц бүрийг <code>scripts/capture_mockups.mjs</code> ажиллаж буй сайтаас автоматаар хэмжинэ (1280 px өргөн, эхний 900 px). Shoppy.mn, AliExpress-ийг 2026-11-29-нд адил дүрмээр гараар хэмжив (1440 × 900, ачаалсны дараа, гүйлгээгүй). Тэдний хуудас өдөр бүр өөрчлөгддөг тул энэ нь агшин зуурын зураг юм. Focus-ийг 6 дэлгүүр, 62 бараатай жишээ өгөгдлөөр (нэг хуудсанд 20 бараа), бусад сайтыг хайлтын үр дүнгээр (40–60 бараа) хэмжив.</p>
<p class="note">¹ Шийдвэрийн бит = log₂(эхний дэлгэцний control + 1). ² Бүх үгийг 200 үг/мин хурдаар уншихад.</p></div>
</div>

<h2>2. Харьцуулалт</h2>
<div class="cmps">{bar_rows("controls")}</div>
<p class="note">Дээрх зураас: нийт control-ын тоо. Цэнхэр нь Focus.</p>
</section>

<section class="page">
{table()}
<h2>3. Focus-ийн давуу тал ба дутагдал</h2>
<div class="two">
<div class="card"><h4>Давуу тал</h4><ul class="rules">
  <li><b>Нэг дэлгэц = нэг use case.</b> Дэлгэц бүр диаграмын нэг үйлдэлд зориулагдсан, нэг гол товчтой. Хямдрал, сурталчилгаа, апп татах зэрэг хажуугийн зүйл байхгүй.</li>
  <li><b>Цөөн сонголт.</b> Барааны хуудас {f_prod["controls"]} control-той (Shoppy.mn {s_prod["controls"]}, AliExpress {a_prod["controls"]}), {f_prod["words"]} үгтэй ({s_prod["words"]}, {a_prod["words"]}).</li>
  <li><b>Хөнгөн хуудас.</b> Барааны хуудас {f_prod["dom"]} элементтэй ({s_prod["dom"]}, {a_prod["dom"]}).</li>
  <li><b>Захиалгын алхам ил тод.</b> Сагс → ① Хаяг оруулах ② Төлбөр сонгох → Баталгаажилт; хүлээн авмагц үнэлгээ рүү шууд шилжинэ (диаграмын «include»).</li>
  <li><b>Олон дэлгүүр нэг сагс.</b> Дэлгүүр бүрээр бүлэглэгдэж, хүргэлт нь тусдаа харагдана. Баталгаажсан дэлгүүр ✓ тэмдэгтэй.</li>
  <li><b>Монгол хэл, утасны дугаараар бүртгэл</b>, нэг мөр нэр томьёо (<code>docs/terminology.md</code>).</li>
</ul></div>
<div class="card"><h4>Дутагдал (шударгаар)</h4><ul class="rules">
  <li>Барааны тоо, ассортимент бага. Зургаар хайх, апп, ваучер, хямдрал, хадгалах жагсаалт байхгүй (диаграмд байхгүй тул зориуд оруулаагүй).</li>
  <li>AliExpress-ийн барааны хуудасны эхний дэлгэц илүү цөөн control-той ({a_prod["above"]} / {f_prod["above"]}), учир нь тэд бусад зүйлийг доош нь байрлуулдаг.</li>
  <li>Барааны жагсаалт Focus-ийн хамгийн «хүнд» дэлгэц ({f_list["controls"]} control): толгой ~10 + шүүлтүүр + бараа бүрд ~4.</li>
  <li>Дансаар төлөхөд шилжүүлгийг шалгах алхам үндсэн горимд байхгүй (диаграмд байхгүй).</li>\n  <li>Төсвөөс хэтэрсэн дэлгэц: {e(', '.join(u[1] for u in over)) or 'байхгүй'}.</li>
</ul></div>
</div>

<h2>4. Mock-ийн дүрэм</h2>
<div class="card"><ol class="rules">
  <li>Нэг дэлгэц нэг use case-ийг хэрэгжүүлнэ, нэг <b>гол товч</b>той (цэнхэр).</li>
  <li>Дэлгэц ≤ <b>7 мэдээллийн бүлэг</b>. Бүлэг доторх сонголтуудыг (жишээ нь хаягийн 4 талбар) нэг бүлэг гэж тоолно.</li>
  <li>Толгой хэсэг бүх хуудсанд адилхан (~10 control). Хэрэглэгч нэг удаа сурна, дахин санах шаардлагагүй.</li>
  <li>Бөглөх талбар ≤ 8, шаардлагагүй талбар «заавал биш» гэж бичигдэнэ.</li>
  <li>Robustness шинжилгээгээр: дэлгэц бүр <b>Boundary</b>, use case бүр нэг <b>Control class</b>, өгөгдөл нь ER диаграмын <b>Entity</b>.</li>
</ol></div>

<h2>5. Дэлгэц бүрт хэдэн control байх ёстой вэ? (төсөв)</h2>
<div class="two">
<div class="card"><ul class="rules">
  <li><b>Бөглөх, шийдэх дэлгэц</b> (бүртгэл, сагс, захиалах, тохиргоо, маягт): эхний дэлгэцэнд <b>≤ 31 control</b> (≤ 5 бит), <b>≤ 8 талбар</b>, нэг гол товч.</li>
  <li><b>Харах дэлгэц</b> (бараа хайх, жагсаалт, админы хүснэгт): эхний дэлгэцэнд <b>≤ 63 control</b> (≤ 6 бит); хэрэглэгч бүгдийг биш, нүдээрээ гүйлгэж хайна.</li>
  <li>Аль ч дэлгэц <b>≤ 7 мэдээллийн бүлэг</b> (Миллер). Толгой хэсэг (~10 control) бүх хуудсанд ижил тул нэг бүлэг.</li>
  <li>Ашиглагдсан control-ын төрөл (бүх дэлгэцэд нийт): товч, холбоос, текст талбар, сонгох жагсаалт, радио, чип, таб, хуудаслалт, од (1–5).</li>
</ul></div>
<div class="card"><h4>Ижил төрлийн системийн давуу тал, юу авсан бэ</h4><ul class="rules">
  <li><b>Shoppy.mn</b>: монгол хэл, нэг «АНГИЛАЛ» товчийн mega menu, ангиллын тойрог дүрс, шүүлтүүрийн −/+ хэсгүүд, ил «Хамтран ажиллах» зам → Focus-д ангилал, шүүлтүүр, «Дэлгүүр нээх».</li>
  <li><b>AliExpress</b>: ангиллын хуудас (зүүн таб, баруун тойрог зураг), хэрэглэгдсэн шүүлтүүрийн чип, нэвтрэх/бүртгүүлэх нэг картад, «Confirm received» дараа үнэлгээ → Focus-д ангиллын хуудас, чип, таб, «include» урсгал.</li>
  <li><b>Аваагүй</b> (диаграмд байхгүй): хямдрал, flash deal, купон, хадгалах, апп татах, чат, дэлгүүрийн од, слайдер.</li>
</ul></div>
</div>

<h2>6. Хэдэн control class вэ?</h2>
<table class="sum"><thead><tr><th>№</th><th>Use case</th><th>Оролцогч</th><th>Control class</th><th>Мэдээллийн бүлэг</th><th>Control</th><th>Эхний дэлгэцэнд</th><th>Төсөв</th></tr></thead><tbody>{summary_rows}</tbody></table>
<p class="note">Нийт: <b>{n_ctl} control class</b>, эхний дэлгэцний төсөвт багтсан нь <b>{n_ctl - len(over)} / {n_ctl}</b> (use case бүрд нэг, «include» гурав нь тусдаа), <b>{n_boundary} дэлгэц (Boundary)</b>, <b>{len(entities)} entity</b> ({e(", ".join(entities))}). Django дээр control class бүр <code>market/views_*.py</code>-ийн view функц ба <code>market/services.py</code>-ийн бизнес логикоор хэрэгжсэн.</p>
</section>

<section class="page">
<h2>7. Shoppy.mn ба AliExpress-ээс авсан санаа (use case бүрээр)</h2>
<table class="sum"><thead><tr><th>№</th><th>Use case</th><th>Shoppy.mn</th><th>AliExpress</th><th>Focus-ийн шийдэл</th><th>Давуу тал</th></tr></thead><tbody>{ideas_rows}</tbody></table>
<p class="note">Эх сурвалж: Shoppy.mn ба AliExpress-ийн нүүр, хайлт, барааны хуудсыг 2026-11-29-нд өөрөө харсан; хуваан төлөх нь shoppy.mn-ийн App Store-ийн тайлбараас; AliExpress-ийн «Confirm received», захиалгын төлөв нь худалдан авагчийн гарын авлагуудаас (албан бус эх сурвалж). «—» нь нэвтрэлгүйгээр харж, баталгаажуулж чадаагүй хэсэг (сагс, захиалга, борлуулагч, админ).</p>
</section>

<h2>8. Use case бүрийн дэлгэц</h2>
{"".join(cards)}
<p class="note">Дахин үүсгэх: <code>scripts/make_mockups.sh</code> → <code>python3 scripts/build_ux_page.py</code> → <code>node scripts/build_mockups_pdf.mjs focus-ux</code></p>
</main></body></html>'''
(DOCS / 'focus-ux.html').write_text(page, encoding='utf-8')
print('written docs/focus-ux.html:', n_ctl, 'control classes,', n_boundary, 'screens,', len(entities), 'entities')
