"""Writes docs/focus-mockups.html from the screens in docs/mockups (run scripts/make_mockups.sh first).

Follows docs/focus-usecase-diagram.png exactly: the same four actors, the same 13 use cases in the same order and the
three «include» ones under their parent. One page per use case: who does it, what has to be true before, the steps,
the result, the screens (real screenshots of the running site, never redrawn) and a small piece of the diagram showing
exactly this use case with its actor and its «include» ones.
"""
import html
import json
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / 'docs'
shots = {m['file']: m for m in json.loads((DOCS / 'mockups/manifest.json').read_text())}

# Each use case: number, name (the diagram's words), actor, [«include» names], precondition, steps, result, [(file, caption, steps it shows)], test
GUEST, CUSTOMER, SELLER, ADMIN = 'Зочин', 'Хэрэглэгч', 'Борлуулагч', 'Admin'
ACTORS = [
    (GUEST, 'Нэвтрээгүй хүн. Зөвхөн хайж үзэх, бүртгүүлэх боломжтой.'),
    (CUSTOMER, 'Нэвтэрсэн худалдан авагч. Диаграмд Зочны «төрөлжилт» тул Зочны бүх боломжтой.'),
    (SELLER, 'Дэлгүүрийн эзэн. Зөвхөн өөрийн дэлгүүрийн мэдээллийг харна.'),
    (ADMIN, 'Платформын админ.'),
]
UCS = [
    dict(n='1', name='Бараа хайж үзэх', actor=GUEST, inc=[], pre='Шаардлагагүй: нэвтрэхгүйгээр хийнэ.',
         steps=['Нүүр хуудас эсвэл «Ангилал»-аас эхэлнэ, эсвэл «Бараа эсвэл дэлгүүр хайх»-д бичнэ (санал дэлгүүр, бараа гэж бүлэглэгдэнэ).', 'Ангилал, дэлгүүр, үнээр шүүнэ; эрэмбийг солино; хэрэглэгдсэн шүүлтүүрийг «×»-ээр арилгана.', 'Барааг сонгож үнэ, үлдэгдэл, борлуулагч, ★ үнэлгээг нь харна.'],
         result='Барааны мэдээлэл харагдана. «Сагсанд нэмэх» дарвал нэвтрэх хуудас руу очиж, нэвтэрсний дараа барааны хуудас руу буцна.',
         shots=[('00-guest-home', 'Нүүр: ангилал, онцлох дэлгүүр, шинэ бараа', '1'), ('00b-guest-categories', 'Ангилал: үндсэн ба дэд ангилал', '1'), ('01-guest-browse', 'Бүх бараа: шүүлтүүртэй жагсаалт', '2'), ('02-guest-search', 'Хайлтын үр дүн', '2'), ('03-guest-product', 'Барааны дэлгэрэнгүй', '3')],
         test='GuestCases.test_search_and_browse'),
    dict(n='2', name='Бүртгүүлэх', actor=GUEST, inc=[], pre='Нэвтрээгүй.',
         steps=['«Нэвтрэх | Бүртгүүлэх» картын «Бүртгүүлэх» таб.', 'Нэр, 8 оронтой утасны дугаар, нууц үгээ (👁 харж болно) оруулна; алдаа талбарын доор улаанаар гарна.', 'Систем бүртгэл үүсгэж, автоматаар нэвтрүүлнэ.'],
         result='Зочин Хэрэглэгч болно: сагс, захиалга хийх боломж нээгдэнэ.',
         shots=[('04-guest-register', 'Утасны дугаараар бүртгүүлэх', '1-2')], test='GuestCases.test_register'),
    dict(n='3', name='Сагсанд бараа нэмж, хасах', actor=CUSTOMER, inc=[], pre='Хэрэглэгч нэвтэрсэн.',
         steps=['Барааны хуудсан дээр тоо ширхэгээ сонгоод «Сагсанд нэмэх» дарна; толгой хэсгийн сагсны тоолуур нэмэгдэнэ.', 'Сагсанд бараа дэлгүүр бүрээр бүлэглэгдэж, хүргэлтийн дүнтэй харагдана; мөр бүрд «30,000₮ × 2 = 60,000₮».', 'Тоог − / + товчоор өөрчилнө (− нь 1 дээр зогсоно); «×» дарж сагснаас хасна.'],
         result='Сагс шинэчлэгдэж, дүн дахин бодогдоно.',
         shots=[('05-customer-cart', 'Сагс: дэлгүүр бүрээр, хүргэлтийн дүнтэй', '2-3')], test='CustomerCases.test_cart_add_and_remove'),
    dict(n='4', name='Бараа захиалах', actor=CUSTOMER, inc=['Хаяг оруулах', 'Төлбөр сонгох'], pre='Нэвтэрсэн, сагсанд бараа байгаа.',
         steps=['Сагснаас «Захиалах» дарна.', '① «include» Хаяг оруулах: утас, аймаг/хот, дүүрэг/сум, хороо/баг, дэлгэрэнгүй хаяг (бүгд заавал).', '② «include» Төлбөр сонгох: дансаар шилжүүлэх эсвэл хүргэлтээр бэлнээр (урьдчилан сонгогдоогүй).',
                'Систем нөөцийг шалгаж хасаад, захиалгыг дэлгүүр бүрээр хуваана.'],
         result='Захиалга үүснэ: дансаар бол «төлбөр хүлээгдэж байна», бэлнээр бол «хүргэлтээр төлнө». Нөөц хүрэхгүй бол захиалга үүсэхгүй.',
         shots=[('06-customer-checkout-address', 'Хаяг оруулах, төлбөр сонгох', '2-3'), ('07-customer-payment', 'Сонгосон хэлбэрээр төлөх', '3')],
         test='CustomerCases.test_order_asks_for_address_and_payment'),
    dict(n='5', name='Захиалга цуцлах', actor=CUSTOMER, inc=[], pre='Төлбөр хүлээгдэж буй, эсвэл бэлнээр төлөх бөгөөд хүлээн аваагүй захиалга байгаа.',
         steps=['«Миний захиалга»-аас захиалгаа нээнэ.', '«Захиалга цуцлах» дарж, «Цуцлах уу?» асуултыг зөвшөөрнө.', 'Систем бараануудыг нөөцөд буцааж оруулна.'],
         result='Захиалга «цуцлагдсан» болно, нөөц сэргэнэ.',
         shots=[('08-customer-order-cancel', 'Захиалгын дэлгэрэнгүй дээрх «Захиалга цуцлах»', '1-2')], test='CustomerCases.test_cancel_an_order'),
    dict(n='6', name='Хүлээн авсныг баталгаажуулах', actor=CUSTOMER, inc=['Бараа үнэлэх'], pre='Захиалга төлөгдсөн (эсвэл бэлнээр төлөх) бөгөөд бараа ирсэн. Diagram-д борлуулагчийн илгээх алхам байхгүй тул хэрэглэгч шууд баталгаажуулна.',
         steps=['«Миний захиалга»-ын «Хүлээн авах» табаас захиалгаа нээж, «Хүлээн авснаа баталгаажуулах» дарна.', 'Төлөв «хүлээн авсан» болж, хуудас шууд «Бараагаа үнэлэх» хэсэг рүү шилжинэ.', '«include» Бараа үнэлэх: 1–5 од (урьдчилан сонгогдоогүй, оноо нь үгээр гарна), сэтгэгдэл заавал биш (0 / 500).'],
         result='Захиалга хаагдаж, бараанд үнэлгээ нэмэгдэнэ; дэлгүүрийн ★ нь бараануудынх нь үнэлгээний дундаж.',
         shots=[('09-customer-confirm-receipt', '«Хүлээн авснаа баталгаажуулах»', '1'), ('10-customer-rate-goods', 'Бараагаа үнэлэх', '3')],
         test='CustomerCases.test_confirm_receipt_then_rate'),
    dict(n='7', name='Дэлгүүр нээж тохируулах', actor=SELLER, inc=[], pre='Борлуулагчаар бүртгүүлсэн (эсвэл бүртгүүлж байгаа).',
         steps=['Дэлгүүрийн нэр, холбоо барих мэдээллээр дэлгүүр нээнэ. Шинэ дэлгүүр «хүлээгдэж байна» төлөвтэй байна.', 'Тохиргоонд нэр, тайлбар, утас, хүргэлтийн үнийг оруулна; баруун талд худалдан авагчид хэрхэн харагдахыг шууд харна.'],
         result='Дэлгүүр тохируулагдана. Admin баталгаажуулсны дараа (11-р use case) бараа нь нийтэд харагдана.',
         shots=[('12-seller-register', 'Дэлгүүр нээх бүртгэл', '1'), ('11-seller-shop-settings', 'Дэлгүүрийн тохиргоо', '2'), ('11a-seller-dashboard', 'Борлуулагчийн самбар: бүх use case-ийн эхлэл', '')], test='SellerCases.test_open_and_configure_shop'),
    dict(n='8', name='Бараа нэмж, хасах, засах', actor=SELLER, inc=[], pre='Дэлгүүр нээсэн.',
         steps=['«Бараа нэмэх» маягтад нэр, ангилал, үнэ (≥ 1₮), үлдэгдэл, тайлбар, зургаа оруулна.', 'Жагсаалтын «…» цэснээс барааг засах, нуух, устгах (устгахаас өмнө асууна).'],
         result='Барааны жагсаалт шинэчлэгдэж, нийтэд харагдах эсэх нь «Зарагдаж байна / Нуусан» төлвөөр тодорхойлогдоно.',
         shots=[('14-seller-product-form', 'Бараа нэмэх, засах маягт', '1'), ('13-seller-products', 'Барааны жагсаалт', '2')], test='SellerCases.test_add_edit_remove_goods'),
    dict(n='9', name='Үнэ шинэчлэх', actor=SELLER, inc=[], pre='Дэлгүүрт бараа байгаа.',
         steps=['Барааны жагсаалтад үнэ ✎ дээр дарна.', 'Шинэ үнээ бичээд ✓ дарна.'],
         result='Шинэ үнэ зөвхөн шинэ захиалгад хэрэгжинэ. Өмнөх захиалга хуучин үнээрээ үлдэнэ.',
         shots=[('13b-seller-update-price', 'Үнийн талбар ба хадгалах товч', '1-2')], test='SellerCases.test_update_price_from_the_list'),
    dict(n='10', name='Бараа орлого авах', actor=SELLER, inc=[], pre='Дэлгүүрт бараа байгаа.',
         steps=['Барааны мөрөн дээр «Орлого» дарна (самбараас «Бараа орлого авах» карт үлдэгдэл бага бараа руу хөтөлнө).', 'Орсон тоо, тэмдэглэлээ оруулна.', 'Систем үлдэгдлийг нэмж, орлогын түүхэнд бичнэ.'],
         result='Үлдэгдэл нэмэгдэнэ. Орлого бүр түүхэнд (орлогын дараах үлдэгдэлтэй) үлдэнэ.',
         shots=[('13c-seller-receive-goods', '«Бараа орлого авах» маягт', '1-2'), ('15-seller-receive-history', 'Орлогын түүх', '3')], test='SellerCases.test_receive_goods_adds_stock_and_writes_a_record'),
    dict(n='11', name='Дэлгүүр баталгаажуулж, хаах', actor=ADMIN, inc=[], pre='Admin эрхээр нэвтэрсэн (/manage/login/).',
         steps=['Самбарын «Баталгаажуулах дэлгүүр» картад хүлээгдэж буй дэлгүүр барааны тоотойгоо гарна.', '«Баталгаажуулах» дарж идэвхжүүлнэ, эсвэл «Хаах» дарж (асуултыг зөвшөөрөөд) хаана. «Дэлгүүрүүд» хүснэгтийн табаар төлвөөр нь шүүнэ.'],
         result='Идэвхтэй дэлгүүр нүүрэнд ✓ тэмдэгтэй, бараа нь нийтэд харагдана. Хаасан дэлгүүрийн бараа харагдахаа болино.',
         shots=[('16-admin-approve-and-close-shops', 'Дэлгүүрүүд: «Баталгаажуулах», «Хаах»', '1-2')], test='AdminCases.test_approve_and_close_a_shop'),
    dict(n='12', name='Ангилал нэмж, засах', actor=ADMIN, inc=[], pre='Admin эрхээр нэвтэрсэн (/manage/login/).',
         steps=['Ангиллын хуудсыг нээнэ.', '«Ангилал нэмэх»-ээр нэр, эрэмбийг оруулна. Дэд ангилал бол эцэг ангиллыг заана.', 'Байгаа ангиллыг нэр дээр нь дарж засна.'],
         result='Ангилал хоёр түвшинтэй.',
         shots=[('17-admin-categories', 'Ангиллын мод ба «Ангилал нэмэх»', '1-3')], test='AdminCases.test_add_edit_category'),
    dict(n='13', name='Борлуулалтын статистик харах', actor=ADMIN, inc=[], pre='Admin эрхээр нэвтэрсэн (/manage/login/).',
         steps=['Самбарыг нээнэ.', 'Нийт борлуулалт, төлөгдсөн захиалга, дэлгүүрийн тоог, 7 хоногийн борлуулалтын график, ангиллаар хуваарилалтыг харна.', 'Дэлгүүр тус бүрийн борлуулалтыг «Дэлгүүрүүд» хүснэгтэд зураас, дүнгээр харна (дэлгүүрийн нэр нэг л удаа).'],
         result='Борлуулалтын тоон мэдээлэл харагдана.',
         shots=[('16a-admin-dashboard', 'Admin самбар', '1'), ('16b-admin-statistics-totals', 'Үзүүлэлт, 7 хоногийн график, ангиллаар хуваарилалт', '2'), ('16c-admin-statistics-per-shop', 'Дэлгүүр тус бүрийн борлуулалт', '3')], test='AdminCases.test_sales_statistics'),
]
MOBILE = [('mobile/m1-browse', 'Бүх бараа'), ('mobile/m5-categories', 'Ангилал'), ('mobile/m6-filters', 'Шүүлтүүр'), ('mobile/m2-product', 'Барааны дэлгэрэнгүй'),
          ('mobile/m3-cart', 'Сагс'), ('mobile/m7-checkout', 'Бараа захиалах'), ('mobile/m4-orders', 'Миний захиалга'), ('mobile/m8-order', 'Захиалгын дэлгэрэнгүй')]

e = html.escape
INK, BRAND = '#0f172a', '#2b7fff'


def context_svg(uc):
    """A cut of the use case diagram: the actor, this use case and its «include» ones."""
    inc = uc['inc']
    h = 70 + max(0, len(inc) - 1) * 50
    cy = h / 2 + 10
    parts = [f'<svg viewBox="0 0 620 {h + 30}" role="img" aria-label="Use case диаграмын хэсэг">',
             f'<g stroke="{INK}" fill="none" stroke-width="1.6"><circle cx="40" cy="{cy - 18}" r="9"/><path d="M40 {cy - 9} v22 M22 {cy} h36 M40 {cy + 13} l-14 20 M40 {cy + 13} l14 20"/></g>',
             f'<text x="40" y="{cy + 50}" text-anchor="middle" font-size="12" font-weight="700" fill="{BRAND}">{e(uc["actor"])}</text>',
             f'<line x1="62" y1="{cy}" x2="118" y2="{cy}" stroke="#475569" stroke-width="1.4"/>',
             f'<ellipse cx="270" cy="{cy}" rx="152" ry="30" fill="#fff" stroke="{BRAND}" stroke-width="1.8"/>',
             f'<text x="270" y="{cy + 4}" text-anchor="middle" font-size="13" font-weight="700" fill="{INK}">{e(uc["name"])}</text>']
    n = len(inc)
    for i, name in enumerate(inc):
        iy = cy + (i - (n - 1) / 2) * 56
        parts += [f'<line x1="410" y1="{cy + (iy - cy) * .35}" x2="470" y2="{iy}" stroke="#475569" stroke-width="1.3" stroke-dasharray="5 4" marker-end="url(#a)"/>',
                  f'<text x="436" y="{cy + (iy - cy) * .6 - 6}" text-anchor="middle" font-size="10" fill="#475569">«include»</text>',
                  f'<ellipse cx="545" cy="{iy}" rx="72" ry="25" fill="#fff" stroke="{BRAND}" stroke-width="1.8"/>',
                  f'<text x="545" y="{iy + 4}" text-anchor="middle" font-size="12" font-weight="700" fill="{INK}">{e(name)}</text>']
    parts.insert(1, '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0 L10 5 L0 10" fill="none" stroke="#475569"/></marker></defs>')
    return ''.join(parts) + '</svg>'


# MOCK numbers = the wireframe screens (docs/focus-wireframes.html); see docs/mockups/README.md
MOCK = {
    '00-guest-home': 1, '00b-guest-categories': 1, '01-guest-browse': 2, '02-guest-search': 2, '03-guest-product': 3,
    '04-guest-register': 4, '05-customer-cart': 5, '06-customer-checkout-address': 6, '07-customer-payment': 6,
    '08-customer-order-cancel': 8, '09-customer-confirm-receipt': 8, '10-customer-rate-goods': 9, '11a-seller-dashboard': 10,
    '13-seller-products': 11, '13b-seller-update-price': 11, '13c-seller-receive-goods': 11, '15-seller-receive-history': 11,
    '12-seller-register': 12, '11-seller-shop-settings': 12, '14-seller-product-form': 13,
    '16-admin-approve-and-close-shops': 14, '16a-admin-dashboard': 14, '16b-admin-statistics-totals': 14,
    '16c-admin-statistics-per-shop': 14, '17-admin-categories': 15,
}


def browser(file, caption, steps, mobile=False):
    m = shots[file]
    url = m.get('url', '')
    bar = ('' if mobile else f'<div class="bar"><i></i><i></i><i></i><span class="url">{e(url)}</span></div>')
    badge = f'<span class="step">алхам {e(steps)}</span>' if steps else ''
    if file in MOCK:
        badge = f'<span class="step">MOCK{MOCK[file]:02d}</span>' + badge
    return (f'<figure class="{"phone" if mobile else "win"}"><div class="chrome">{bar}<div class="view"><img src="mockups/{file}.png" alt="{e(caption)}" loading="lazy"></div></div>'
            f'<figcaption>{badge}{e(caption)}</figcaption></figure>')


pages = []
for actor, intro in ACTORS:
    mine = [u for u in UCS if u['actor'] == actor]
    for u in mine:
        incl = ''.join(f'<span class="chip">«include» {e(i)}</span>' for i in u['inc'])
        steps = ''.join(f'<li>{e(s)}</li>' for s in u['steps'])
        figs = ''.join(browser(f, c, s) for f, c, s in u['shots'])
        pages.append(f'''<article class="uc" id="uc{u["n"]}">
<header><span class="no">{u["n"]}</span><div><h2>{e(u["name"])}</h2><p class="who"><span class="actor-chip">{e(actor)}</span>{incl}</p></div></header>
<div class="top"><div class="ctx">{context_svg(u)}</div>
<table class="spec"><tr><th>Урьдчилсан нөхцөл</th><td>{e(u["pre"])}</td></tr><tr><th>Алхам</th><td><ol>{steps}</ol></td></tr><tr><th>Үр дүн</th><td>{e(u["result"])}</td></tr></table></div>
<div class="shots n{len(u["shots"])}">{figs}</div>
</article>''')

toc = ''.join(
    f'<tr><td class="c">{u["n"]}</td><td><a href="#uc{u["n"]}">{e(u["name"])}</a>' + ''.join(f'<span class="chip sm">«include» {e(i)}</span>' for i in u['inc']) + f'</td><td>{e(u["actor"])}</td>'
    f'<td>{", ".join(f"<code>{f.split(chr(45), 1)[0]}</code>" for f, _, _ in u["shots"])}</td><td><code>{e(u["test"])}</code></td></tr>'
    for u in UCS)

actors_html = ''.join(f'<li><b>{e(a)}</b><span>{e(t)}</span></li>' for a, t in ACTORS)
phones = ''.join(browser(f, c, '', mobile=True) for f, c in MOBILE)

page = f'''<!doctype html>
<html lang="mn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Focus · Use case-ийн дагуух mock дэлгэц</title>
<style>
  :root {{ --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; --brand:#2b7fff; --bg:#f6f8fd; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.55 Inter, -apple-system, "Segoe UI", Roboto, sans-serif; }}
  main {{ max-width:1200px; margin:0 auto; padding:40px 24px 80px; }}
  h1 {{ font-size:32px; letter-spacing:-.02em; margin:0 0 6px; }}
  .sub {{ color:var(--muted); max-width:78ch; margin:0 0 26px; }}
  .cover {{ display:grid; grid-template-columns:1.2fr 1fr; gap:28px; align-items:start; }}
  .cover img {{ width:100%; height:auto; background:#fff; border:1px solid var(--line); border-radius:18px; padding:10px; }}
  .actors {{ list-style:none; padding:0; margin:0; display:grid; gap:10px; }}
  .actors li {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:12px 16px; }}
  .actors b {{ color:var(--brand); display:block; }} .actors span {{ color:var(--muted); font-size:13.5px; }}
  .uc {{ background:#fff; border:1px solid var(--line); border-radius:22px; padding:24px; margin-top:26px; }}
  .uc > header {{ display:flex; gap:14px; align-items:center; margin-bottom:14px; }}
  .no {{ flex:none; width:40px; height:40px; border-radius:999px; background:var(--brand); color:#fff; font-weight:800; display:grid; place-items:center; }}
  h2 {{ font-size:21px; margin:0; }}
  .who {{ margin:4px 0 0; display:flex; gap:8px; flex-wrap:wrap; }}
  .actor-chip, .chip {{ font-size:12px; font-weight:600; border-radius:999px; padding:2px 10px; }}
  .actor-chip {{ background:#e8f0ff; color:#1d4ed8; }}
  .chip {{ background:#f1f5f9; color:#475569; border:1px dashed #94a3b8; }} .chip.sm {{ margin-left:8px; font-size:11px; }}
  .top {{ display:grid; grid-template-columns:minmax(0,.9fr) minmax(0,1.3fr); gap:22px; align-items:center; }}
  .ctx {{ background:#fbfcff; border:1px solid var(--line); border-radius:16px; padding:8px; }} .ctx svg {{ width:100%; height:auto; display:block; }}
  .spec {{ border-collapse:collapse; width:100%; font-size:13.5px; }}
  .spec th {{ width:130px; text-align:left; color:var(--muted); font-weight:600; vertical-align:top; padding:6px 10px 6px 0; }}
  .spec td {{ padding:6px 0; }} .spec ol {{ margin:0; padding-left:20px; }} .spec li {{ margin:1px 0; }}
  .spec tr + tr th, .spec tr + tr td {{ border-top:1px solid var(--line); }}
  .shots {{ display:grid; gap:18px; margin-top:20px; align-items:start; }}
  .shots.n1 {{ grid-template-columns:minmax(0,1fr); max-width:760px; margin-left:auto; margin-right:auto; }}
  .shots.n2 {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .shots.n3 {{ grid-template-columns:repeat(3,minmax(0,1fr)); }}
  figure {{ margin:0; }}
  .chrome {{ border:1px solid #cbd5e1; border-radius:12px; overflow:hidden; background:#fff; box-shadow:0 14px 34px -18px rgba(15,23,42,.35); }}
  .bar {{ display:flex; align-items:center; gap:6px; padding:7px 10px; background:#eef2f7; border-bottom:1px solid #d9e0ea; }}
  .bar i {{ width:9px; height:9px; border-radius:50%; background:#cbd5e1; }}
  .url {{ margin-left:8px; flex:1; background:#fff; border-radius:6px; padding:1px 10px; font:11.5px ui-monospace, Menlo, monospace; color:#475569; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
  .view img {{ display:block; width:100%; height:auto; }}
  figcaption {{ margin-top:8px; font-size:13px; color:var(--muted); }}
  .step {{ display:inline-block; margin-right:8px; font-size:11px; font-weight:700; color:#fff; background:var(--brand); border-radius:999px; padding:1px 8px; }}
  .phones {{ display:grid; grid-template-columns:repeat(4,1fr); gap:20px; align-items:start; }}
  .phone .chrome {{ border:6px solid #1e293b; border-radius:26px; }}
  h3 {{ font-size:22px; margin:44px 0 8px; }}
  table.idx {{ width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line); font-size:13.5px; }}
  .idx th, .idx td {{ text-align:left; padding:8px 12px; border-bottom:1px solid var(--line); vertical-align:top; }} .idx th {{ background:#f1f5f9; }} .idx td.c {{ text-align:center; font-weight:700; }}
  code {{ background:#eef2f7; border-radius:6px; padding:1px 6px; font-size:12px; color:#334155; }}
  a {{ color:inherit; text-decoration:none; }}
  .foot {{ color:var(--muted); font-size:13px; margin-top:18px; }}
  @media (max-width:860px) {{ .cover, .top {{ grid-template-columns:1fr; }} .shots.n2, .shots.n3 {{ grid-template-columns:1fr; }} .phones {{ grid-template-columns:repeat(2,1fr); }} }}
  @media print {{
    @page {{ size:A4 landscape; margin:9mm; }}
    body {{ background:#fff; font-size:11.5px; }} main {{ max-width:none; padding:0; }}
    .cover-page, .uc, .phones-page, .index-page {{ break-after:page; break-inside:avoid; }}
    .index-page {{ break-after:auto; }}
    .idx th, .idx td {{ padding:5px 10px; }}
    .uc {{ border:none; padding:0; margin:0; }}
    .uc > header {{ margin-bottom:6mm; }}
    h1 {{ font-size:26px; }}
    .cover {{ grid-template-columns:1fr 1fr; }}
    .cover img {{ max-height:150mm; width:auto; max-width:100%; margin:0 auto; display:block; }}
    .top {{ grid-template-columns:.85fr 1.35fr; gap:8mm; }}
    .spec {{ font-size:12px; }}
    .shots {{ margin-top:6mm; gap:6mm; }}
    .shots.n1 {{ max-width:150mm; }}
    .view {{ max-height:86mm; overflow:hidden; }} .shots.n1 .view {{ max-height:92mm; }}
    .phone .view {{ max-height:118mm; }}
    figure {{ break-inside:avoid; }}
    .chrome {{ box-shadow:none; }}
  }}
</style></head>
<body><main>
<section class="cover-page">
<h1>Focus · Use case-ийн дагуух mock дэлгэц</h1>
<p class="sub">Олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем. Энэ баримт нь use case диаграмын 4 оролцогч, 13 use case, 3 «include»-ийг яг тэр дарааллаар нь нэг нэгээр нь харуулна. Use case бүрийн хуудас нь алхам, үр дүн болон дэлгэцтэй. Дэлгэц бүр ажиллаж буй системээс жишээ өгөгдөлтэйгээр шууд авагдсан: зурсан, засварласан зүйл байхгүй.</p>
<div class="cover"><img src="focus-usecase-diagram.png" alt="Use case диаграм"><ul class="actors">{actors_html}</ul></div>
</section>
{''.join(pages)}
<section class="phones-page"><h3>Утсан дээр</h3><p class="sub">Сайт утасны дэлгэцэнд тохирч харагдана.</p><div class="phones">{phones}</div></section>
<section class="index-page"><h3>Use case ба дэлгэцийн харгалзаа</h3>
<table class="idx"><thead><tr><th>№</th><th>Use case</th><th>Оролцогч</th><th>Дэлгэц</th><th>Автомат тест</th></tr></thead><tbody>{toc}</tbody></table>
<p class="foot">Use case бүр хэрэгжсэн, <code>market/tests/test_diagram.py</code> дотор тесттэй. Дахин үүсгэх: <code>scripts/make_mockups.sh</code> → <code>python3 scripts/build_mockups_page.py</code> → <code>node scripts/build_mockups_pdf.mjs</code></p></section>
</main></body></html>'''
(DOCS / 'focus-mockups.html').write_text(page)
print('written', len(page), 'bytes;', len(UCS), 'use cases')
