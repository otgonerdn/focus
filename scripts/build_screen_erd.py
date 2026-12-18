"""Writes docs/focus-screen-erd.html: how the ERD comes out of the display designs (the wireframe screens).

For every screen it lists the data the screen takes in and shows, mapped to an object and attribute of the
conceptual ERD (scripts/diagrams/spec-er.mjs). The script refuses to write the page unless
  * every object and attribute named for a screen is really in the ERD,
  * every attribute of the ERD (except id) comes from at least one screen, or is listed in NOT_ON_SCREEN,
  * every relationship of the ERD names a screen on which both of its objects appear.

    python3 scripts/build_screen_erd.py && node scripts/build_mockups_pdf.mjs focus-screen-erd
"""
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import build_wireframes as wf   # noqa: E402  (importing draws the screens, writes nothing)

e = html.escape
DUMP = """import('./scripts/diagrams/spec-er.mjs').then((m) => { const c = m.ER['focus-er-chen']; console.log(JSON.stringify({
  domains: m.DOMAINS, entities: c.entities, relations: c.relations.map((r) => [r.a[0], r.b[0], r.label, r.ca, r.cb]) })); })"""
ERD = json.loads(subprocess.run(['node', '-e', DUMP], cwd=ROOT, check=True, capture_output=True, text=True).stdout)

# screen number -> (object, what the screen does with it, what the user enters, what the screen shows, computed values)
# an item is «wording on the screen>attribute»; without «>» the wording is the attribute itself
S = {
    1: ([('CATEGORY', 'R', '', 'Ангиллын нэр>нэр'), ('STORE', 'R', '', 'Дэлгүүрийн нэр>нэр; Товч тайлбар>тайлбар; лого; ✓ тэмдэг>төлөв'),
         ('PRODUCT', 'R', '', 'Барааны нэр>нэр; үнэ; зураг'), ('REVIEW', 'R', '', '★>үнэлгээ (1–5)'), ('CART_ITEM', 'C', '«+» товч>тоо ширхэг', '')],
        'дэлгүүрийн ★ дундаж, барааны тоо, «+19»'),
    2: ([('PRODUCT', 'R', '', 'Барааны нэр>нэр; үнэ; зураг; «Дууссан»>үлдэгдэл'), ('CATEGORY', 'R', '', 'Ангиллын нэр>нэр'),
         ('STORE', 'R', '', 'Дэлгүүрийн нэр>нэр; ✓ тэмдэг>төлөв'), ('REVIEW', 'R', '', '★>үнэлгээ (1–5)'), ('CART_ITEM', 'C', '«+» товч>тоо ширхэг', '')],
        'ангилал тус бүрийн барааны тоо, «24 бараа», ★ дундаж'),
    3: ([('PRODUCT', 'R', '', 'нэр; тайлбар; үнэ; зураг; үлдэгдэл'), ('CATEGORY', 'R', '', 'Замын мөр>нэр'),
         ('STORE', 'R', '', 'нэр; лого; Хүргэлт>хүргэлтийн үнэ; «2–3 хоногт»>хүргэх хугацаа'),
         ('REVIEW', 'R', '', 'Од>үнэлгээ (1–5); сэтгэгдэл; огноо'), ('CUSTOMER', 'R', '', 'Бичсэн хүн>нэр'), ('CART_ITEM', 'C', 'Тоо ширхэг>тоо ширхэг', '')],
        'дундаж үнэлгээ, од тус бүрийн тоо, дэлгүүрийн барааны тоо'),
    4: ([('CUSTOMER', 'CR', 'нэр; Утасны дугаар>утас; нууц үг', '')], ''),
    5: ([('CART', 'CR', '', ''), ('CART_ITEM', 'RUD', 'Тоо (− +)>тоо ширхэг', ''), ('PRODUCT', 'R', '', 'нэр; үнэ; зураг'),
         ('STORE', 'R', '', 'Дэлгүүрийн нэр>нэр; Хүргэлт>хүргэлтийн үнэ'), ('CUSTOMER', 'R', '', 'Толгой дахь «Болд»>нэр')],
        'мөрийн дүн, барааны үнэ, хүргэлтийн нийлбэр, төлөх дүн, «2 дэлгүүр»'),
    6: ([('CUSTOMER', 'U', 'утас; Аймаг, хот>хот; Дүүрэг / сум>дүүрэг; Хороо / баг>хороо; Байр, орц, тоот>байр, тоот', ''),
         ('ORDER', 'C', 'утас; Хаягийн талбарууд>хаяг; Төлбөр сонгох>төлбөрийн хэлбэр', 'Төлөх дүн>нийт дүн'),
         ('SUB_ORDER', 'C', '', 'Барааны үнэ>барааны дүн; Хүргэлт (дэлгүүр бүрээр)>хүргэлтийн төлбөр'),
         ('ORDER_ITEM', 'C', '', 'Бараа>нэр; «× 1»>тоо; Үнэ>нэгж үнэ'), ('DELIVERY', 'C', 'утас; хаяг', ''),
         ('PAYMENT', 'C', 'Төлбөр сонгох>арга', 'Төлөх дүн>дүн'), ('PRODUCT', 'U', '', ''), ('CART_ITEM', 'D', '', '')],
        'төлөх дүн = барааны үнэ + хүргэлт'),
    7: ([('ORDER', 'R', '', 'дугаар; огноо; Нийт>нийт дүн; Төлбөрийн төлөв>төлбөрийн төлөв'), ('SUB_ORDER', 'R', '', 'Картын төлөв>төлөв'),
         ('ORDER_ITEM', 'R', '', 'Бараа>нэр; тоо; Үнэ>нэгж үнэ'), ('STORE', 'R', '', 'Дэлгүүрийн нэр>нэр'), ('PRODUCT', 'R', '', 'зураг'),
         ('CUSTOMER', 'R', '', 'Толгой дахь нэр>нэр')],
        'таб бүрийн тоо, «+1 бараа»'),
    8: ([('ORDER', 'RU', '', 'дугаар; «захиалсан»>огноо; Нийт>нийт дүн; Дансаар шилжүүлэх>төлбөрийн хэлбэр; Төлөгдсөн>төлбөрийн төлөв'),
         ('SUB_ORDER', 'RU', '', 'Гарчгийн төлөв>төлөв; Барааны үнэ>барааны дүн; Хүргэлт>хүргэлтийн төлбөр'),
         ('ORDER_ITEM', 'R', '', 'Бараа>нэр; тоо; Үнэ>нэгж үнэ'), ('PAYMENT', 'R', '', 'Алхмын огноо>огноо; Төлөгдсөн>төлөв'),
         ('DELIVERY', 'RU', '', 'хаяг; утас; «Хүлээн авсан» огноо>хүргэгдсэн огноо'), ('STORE', 'R', '', 'Дэлгүүрийн нэр>нэр'), ('PRODUCT', 'U', '', '')],
        ''),
    9: ([('REVIEW', 'C', '1–5 од>үнэлгээ (1–5); сэтгэгдэл', ''), ('ORDER', 'R', '', 'дугаар'),
         ('ORDER_ITEM', 'R', '', 'Бараа>нэр; тоо; Үнэ>нэгж үнэ'), ('STORE', 'R', '', 'Дэлгүүрийн нэр>нэр'), ('PRODUCT', 'R', '', 'зураг')],
        ''),
    10: ([('STORE', 'R', '', 'нэр; Идэвхтэй>төлөв'), ('ORDER', 'R', '', 'дугаар'), ('SUB_ORDER', 'R', '', 'Дүн>барааны дүн; Дүн дэх хүргэлт>хүргэлтийн төлбөр'),
          ('CUSTOMER', 'R', '', 'Худалдан авагч>нэр'), ('DELIVERY', 'R', '', 'утас; хаяг'), ('PRODUCT', 'R', '', 'нэр; үлдэгдэл; үнэ; зураг')],
         'хүргэх захиалгын тоо, үлдэгдэл бага, нийт бараа, хүлээсэн хоног'),
    11: ([('PRODUCT', 'RUD', 'Шинэ үнэ>үнэ; Нуух>төлөв', 'нэр; үлдэгдэл; зураг'), ('CATEGORY', 'R', '', 'Ангиллын шошго>нэр'),
          ('STOCK_RECEIPT', 'CR', 'Орсон тоо>тоо ширхэг; тэмдэглэл', 'Орлогын түүх: үлдэгдэл>үлдэгдэл; Орлогын түүх: огноо>огноо'),
          ('STORE', 'R', '', 'Цэсний доорх нэр>нэр')],
         'таб бүрийн тоо'),
    12: ([('SELLER', 'C', 'нэр; Утасны дугаар>утас; нууц үг', ''),
          ('STORE', 'CRU', 'Дэлгүүрийн нэр>нэр; Холбоо барих утас>утас; тайлбар; лого; Хүргэлтийн үнэ>хүргэлтийн үнэ; хүргэх хугацаа', 'Идэвхтэй>төлөв')],
         'урьдчилан харах «8 бараа»'),
    13: ([('PRODUCT', 'CU', 'Барааны нэр>нэр; төлөв; үнэ; үлдэгдэл; зураг; тайлбар', ''), ('CATEGORY', 'R', '', 'Ангилал сонгох>нэр'),
          ('STORE', 'R', '', 'Цэсний доорх нэр>нэр')],
         ''),
    14: ([('STORE', 'RU', 'Баталгаажуулах / Хаах>төлөв', 'нэр; утас; тайлбар'), ('SELLER', 'R', '', 'Эзэмшигч>нэр'), ('ADMIN', 'R', '', 'Аватарын үсэг>нэвтрэх нэр'),
          ('ORDER', 'RU', '', 'дугаар; Дүн>нийт дүн; Төлбөрийн төлөв>төлбөрийн төлөв'),
          ('PAYMENT', 'RU', 'Баталгаажуулах>төлөв', 'дүн; Мэдэгдсэн цаг>мэдэгдсэн огноо'), ('CUSTOMER', 'R', '', 'Шилжүүлэгч>нэр'),
          ('SUB_ORDER', 'R', '', 'Дэлгүүрийн борлуулалт>барааны дүн'), ('CATEGORY', 'R', '', 'Ангиллаар>нэр'), ('PRODUCT', 'U', '', '')],
         'нийт борлуулалт, захиалга ба дэлгүүрийн тоо, 7 хоногийн график, ангиллын хувь'),
    15: ([('CATEGORY', 'CRU', 'нэр; эрэмбэ', 'Жагсаалтын нэр>нэр'), ('ADMIN', 'R', '', ''), ('PRODUCT', 'R', '', '')],
         'нийт ангилал, ангилал бүрийн барааны тоо'),
    16: ([('ORDER', 'R', '', 'дугаар; огноо; «Дансаар төлсөн»>төлбөрийн хэлбэр'),
          ('SUB_ORDER', 'R', '', 'Таб «Хүргэх»>төлөв; Нийт>барааны дүн; Хүргэлт>хүргэлтийн төлбөр'),
          ('ORDER_ITEM', 'R', '', 'Бараа>нэр; «× 1»>тоо; Үнэ>нэгж үнэ'), ('DELIVERY', 'R', '', 'утас; хаяг'), ('CUSTOMER', 'R', '', 'Худалдан авагч>нэр'),
          ('STORE', 'R', '', 'Цэсний доорх нэр>нэр')],
         'хүлээсэн хоног, таб бүрийн тоо'),
    17: ([('ORDER', 'RU', '', 'Гүйлгээний утга>дугаар; Дүн>нийт дүн; Төлбөрийн төлөв>төлбөрийн төлөв'),
          ('PAYMENT', 'RU', 'Шилжүүлсэн банк, цаг>тэмдэглэл; «Би шилжүүлсэн» дарсан цаг>мэдэгдсэн огноо', 'дүн; Шалгагдаж буй / төлөгдсөн>төлөв'),
          ('CUSTOMER', 'R', '', 'нэр'), ('PRODUCT', 'U', '', '')],
         ''),
}
NOTES = {
    11: '«Орлогын түүх» нь энэ дэлгэцийн товчоор нээгдэх жагсаалт (тусдаа wireframe-гүй).',
    17: 'Банк, дансны дугаар, эзэмшигч нь платформын тохиргооны ганц мөрт хүснэгт (market_platformsettings). Юутай ч холбоогүй тул ERD-д объект болгож зураагүй.',
}
NOT_ON_SCREEN = {
    ('ADMIN', 'нууц үг'): 'админы нэвтрэх хуудас (/manage/login/): дэлгэц 4-тэй ижил маягт, тусдаа wireframe-гүй',
    ('CART', 'үүссэн огноо'): 'систем өөрөө бүртгэнэ, дэлгэцэд гардаггүй',
}
# (object, object) -> (screen, what on it shows the relationship)
WHY = {
    ('SELLER', 'STORE'): (12, 'Дэлгүүр нээх маягтад борлуулагч ба нэг дэлгүүр хамт бүртгэгдэнэ'),
    ('STORE', 'ADMIN'): (14, 'Админ олон дэлгүүрийг «Баталгаажуулах», «Хаах»'),
    ('ADMIN', 'CATEGORY'): (15, 'Зөвхөн админ олон ангилал нэмж засна'),
    ('CATEGORY', 'CATEGORY'): (15, '«Эцэг ангилал» талбар: нэг ангилал олон дэд ангилалтай'),
    ('PRODUCT', 'CATEGORY'): (13, 'Бараанд нэг ангилал сонгоно; ангилалд олон бараа'),
    ('STORE', 'PRODUCT'): (3, 'Бараа бүр нэг дэлгүүртэй; дэлгүүр «22 бараа»-тай'),
    ('STOCK_RECEIPT', 'PRODUCT'): (11, 'Нэг бараанд олон удаа «Орлого» авна'),
    ('STOCK_RECEIPT', 'STORE'): (11, '«Орлогын түүх» нь тухайн дэлгүүрийнх'),
    ('STORE', 'SUB_ORDER'): (16, 'Дэлгүүр өөрт нь ирсэн олон захиалгыг харна'),
    ('CUSTOMER', 'CART'): (5, 'Хэрэглэгч бүр өөрийн нэг сагстай'),
    ('CART', 'CART_ITEM'): (5, 'Нэг сагсанд олон мөр'),
    ('CART_ITEM', 'PRODUCT'): (5, 'Мөр бүр нэг бараа'),
    ('PRODUCT', 'REVIEW'): (3, 'Нэг барааны дор олон үнэлгээ'),
    ('CUSTOMER', 'REVIEW'): (3, 'Үнэлгээ бүр дээр бичсэн хүний нэр'),
    ('CUSTOMER', 'ORDER'): (7, '«Миний захиалга»: нэг хэрэглэгчид олон захиалга'),
    ('REVIEW', 'ORDER'): (9, 'Үнэлгээг тодорхой захиалгын бараанд өгнө'),
    ('PRODUCT', 'ORDER_ITEM'): (7, 'Захиалгын мөр бүр нэг бараа'),
    ('SUB_ORDER', 'ORDER_ITEM'): (16, 'Дэлгүүрийн нэг хэсэгт олон барааны мөр'),
    ('PAYMENT', 'ORDER'): (17, 'Нэг захиалгад нэг төлбөр; гүйлгээний утга = дугаар'),
    ('ORDER', 'SUB_ORDER'): (6, 'Нэг захиалга дэлгүүр бүрээр хуваагдана: «Хүргэлт (дэлгүүр бүрээр)»'),
    ('SUB_ORDER', 'DELIVERY'): (16, 'Хэсэг бүр нэг хүргэлтийн утас, хаягтай'),
}


def items(text):
    """'wording>attribute; attribute' -> [(wording, attribute)]."""
    return [tuple(x.strip().rsplit('>', 1)) if '>' in x else (x.strip(), x.strip()) for x in text.split(';') if x.strip()]


def check():
    bad = []
    screens = {sc['no'] for sc in wf.SCREENS}
    if screens != set(S):
        bad.append(f'screens differ: {sorted(screens ^ set(S))}')
    seen = {}
    for no, (rows, _) in S.items():
        for ent, _ops, i, o in rows:
            if ent not in ERD['entities']:
                bad.append(f'{no}: no object {ent}')
                continue
            for kind, group in (('in', items(i)), ('out', items(o))):
                for _, attr in group:
                    if attr not in ERD['entities'][ent]['attrs']:
                        bad.append(f'{no}: {ent} has no attribute «{attr}»')
                    seen.setdefault((ent, attr), {'in': [], 'out': []})[kind].append(no)
    for ent, v in ERD['entities'].items():
        for attr in v['attrs']:
            if attr != 'id' and (ent, attr) not in seen and (ent, attr) not in NOT_ON_SCREEN:
                bad.append(f'no screen for {ent}.{attr}')
    pairs = {(a, b) for a, b, *_ in ERD['relations']}
    bad += [f'no reason for relationship {p}' for p in pairs - set(WHY)]
    bad += [f'reason for a relationship the ERD has not: {p}' for p in set(WHY) - pairs]
    for (a, b), (no, _) in WHY.items():
        here = {r[0] for r in S[no][0]}
        if a not in here or b not in here:
            bad.append(f'screen {no} does not carry both {a} and {b}')
    if bad:
        sys.exit('\n'.join(bad))
    return seen


def colour(ent):
    return ERD['domains'][ERD['entities'][ent]['domain']]['color']


def tag(ent):
    return f'<span class="tag" style="background:{colour(ent)}">{ent}</span>'


def chips(group):
    return ''.join(f'<span class="it">{e(w)} → <b>{e(a)}</b></span>' if w.lower() != a.lower() else f'<span class="it"><b>{e(a)}</b></span>' for w, a in group)


def nums(ns):
    return ', '.join(str(n) for n in sorted(set(ns))) or '—'


def build(seen):
    order = list(ERD['entities'])
    screens = {sc['no']: sc for sc in wf.SCREENS}
    head = ''.join(f'<th class="v"><span style="color:{colour(n)}">{n}</span></th>' for n in order)
    body = ''
    for no in sorted(S):
        ops = {}
        for ent, op, *_ in S[no][0]:
            ops[ent] = ''.join(c for c in 'CRUD' if c in ops.get(ent, '') + op)
        cells = ''.join(f'<td class="c" style="background:{colour(n)}1f">{ops[n]}</td>' if n in ops else '<td></td>' for n in order)
        body += f'<tr><th><i>{no}</i>{e(screens[no]["title"])}</th>{cells}</tr>'
    total = ''.join(f'<td class="c">{sum(1 for v in S.values() if any(r[0] == n for r in v[0]))}</td>' for n in order)
    matrix = f'<table class="matrix"><thead><tr><th class="corner">Дэлгэц ↓ · Объект →</th>{head}</tr></thead><tbody>{body}<tr class="sum"><th>Хэдэн дэлгэцэд гарсан</th>{total}</tr></tbody></table>'

    sheets = ''
    for no in sorted(S):
        rows, computed = S[no]
        sc = screens[no]
        trs = ''
        for ent, op, i, o in rows:
            data = ''
            if i:
                data += f'<div><em class="in">оруулна</em>{chips(items(i))}</div>'
            if o:
                data += f'<div><em>харуулна</em>{chips(items(o))}</div>'
            trs += f'<tr><td>{tag(ent)}<small>{op}</small></td><td>{data or "<span class=mute>зөвхөн холбоос, эсвэл мөр өөрчлөгдөнө</span>"}</td></tr>'
        extra = f'<p class="calc"><b>Тооцоолдог (хадгалахгүй):</b> {e(computed)}</p>' if computed else ''
        note = f'<p class="calc"><b>Тэмдэглэл:</b> {e(NOTES[no])}</p>' if no in NOTES else ''
        sheets += f'''<section class="sheet"><h3><i>{no}</i>{e(sc["title"])}<span>{e(sc["uc"])}</span></h3>
<div class="two"><div class="pic">{wf.svg(sc["svg"])}</div>
<div><table class="data"><thead><tr><th>Объект</th><th>Дэлгэц дээрх өгөгдөл → атрибут</th></tr></thead><tbody>{trs}</tbody></table>{extra}{note}</div></div></section>'''

    cover = ''
    for ent in order:
        attrs = [a for a in ERD['entities'][ent]['attrs'] if a != 'id']
        for k, attr in enumerate(attrs):
            first = f'<td rowspan="{len(attrs)}">{tag(ent)}</td>' if k == 0 else ''
            if (ent, attr) in seen:
                where = f'<td>{nums(seen[(ent, attr)]["in"])}</td><td>{nums(seen[(ent, attr)]["out"])}</td>'
            else:
                where = f'<td colspan="2" class="mute">{e(NOT_ON_SCREEN[(ent, attr)])}</td>'
            cover += f'<tr>{first}<td>{e(attr)}</td>{where}</tr>'
    rels = ''.join(f'<tr><td>{tag(a)}</td><td class="c">{ca} : {cb}</td><td>{tag(b)}</td><td>{e(label)}</td><td class="c">{WHY[(a, b)][0]}</td><td>{e(WHY[(a, b)][1])}</td></tr>'
                   for a, b, label, ca, cb in ERD['relations'])
    n_attr = sum(len([a for a in v['attrs'] if a != 'id']) for v in ERD['entities'].values())
    found = n_attr - len(NOT_ON_SCREEN)

    return f'''<!doctype html>
<html lang="mn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Focus · Дэлгэцийн дизайнаас ERD</title>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:#eef0f3; color:{wf.INK}; font:13px/1.45 Inter,-apple-system,"Segoe UI",Roboto,sans-serif; }}
  main {{ max-width:1180px; margin:0 auto; padding:24px 18px 60px; }}
  h1 {{ font-size:24px; margin:0 0 8px; }} h2 {{ font-size:17px; margin:0 0 10px; }}
  section {{ background:#fff; border-radius:14px; padding:20px 22px; margin-bottom:16px; overflow-x:auto; }}
  ol.steps {{ margin:8px 0; padding-left:20px; }} ol.steps li {{ margin:3px 0; }}
  .result {{ display:flex; gap:10px; margin-top:12px; flex-wrap:wrap; }}
  .result div {{ border:1px solid #e5e7eb; border-radius:10px; padding:8px 14px; }} .result b {{ display:block; font-size:22px; }}
  table {{ border-collapse:collapse; width:100%; }}
  th, td {{ border:1px solid #e5e7eb; padding:4px 7px; text-align:left; vertical-align:top; }}
  thead th {{ background:#f8fafc; font-size:11px; color:#475569; }}
  .c {{ text-align:center; font-weight:700; white-space:nowrap; }}
  .matrix th, .matrix td {{ font-size:11px; padding:3px 5px; vertical-align:middle; }}
  .matrix th.v {{ height:118px; vertical-align:bottom; text-align:center; }} .matrix th.v span {{ writing-mode:vertical-rl; transform:rotate(180deg); font-weight:800; }}
  .matrix tbody th {{ font-weight:500; white-space:nowrap; }} .matrix th.corner {{ vertical-align:bottom; }}
  .matrix .sum th, .matrix .sum td {{ background:#f8fafc; font-weight:800; }}
  i {{ display:inline-grid; place-items:center; width:19px; height:19px; margin-right:6px; border-radius:50%; background:{wf.INK}; color:#fff; font:800 10px/1 Inter,sans-serif; }}
  h3 {{ margin:0 0 10px; font-size:15px; display:flex; align-items:center; }} h3 i {{ width:26px; height:26px; font-size:12px; }}
  h3 span {{ margin-left:auto; font-size:11px; font-weight:500; color:#64748b; }}
  .two {{ display:grid; grid-template-columns:minmax(0,1.15fr) minmax(0,1fr); gap:14px; align-items:start; }}
  .pic svg {{ width:100%; height:auto; display:block; }}
  .data td {{ font-size:11px; }} .data td:first-child {{ white-space:nowrap; width:1%; }}
  .tag {{ display:inline-block; color:#fff; font-weight:800; font-size:10px; border-radius:5px; padding:2px 6px; }}
  td small {{ display:block; margin-top:3px; font-weight:800; color:#64748b; letter-spacing:1px; }}
  em {{ font-style:normal; font-weight:800; font-size:9.5px; text-transform:uppercase; color:#64748b; margin-right:6px; }} em.in {{ color:#1d4ed8; }}
  .it {{ display:inline-block; margin-right:9px; }} .mute {{ color:#64748b; }}
  .calc {{ margin:7px 0 0; font-size:11px; color:#475569; }}
  .erd img {{ width:100%; height:auto; display:block; }}
  @media print {{
    @page {{ size:A4 landscape; margin:9mm; }}
    body {{ background:#fff; font-size:11.5px; }} main {{ max-width:none; padding:0; }}
    section {{ border-radius:0; padding:0; margin:0; break-after:page; overflow:visible; }}
    .matrix th, .matrix td {{ font-size:9.5px; padding:2px 4px; }}
    tr {{ break-inside:avoid; }}
    .data td, .calc {{ font-size:9.5px; }}
  }}
</style></head><body><main>
<section>
  <h1>Focus · Дэлгэцийн дизайнаас ERD гаргасан нь</h1>
  <p>Аргачлалын «display design → ERD» алхам. Эх сурвалж нь <a href="focus-wireframes.html">{len(S)} дэлгэцийн wireframe</a>, гарсан үр дүн нь концепцийн ERD (доор).</p>
  <ol class="steps">
    <li>Дэлгэц бүрээс хэрэглэгчийн <b>оруулдаг</b> ба дэлгэцэд <b>харагддаг</b> өгөгдлийг жагсаана.</li>
    <li>Өгөгдөл аль зүйлийнх болохоор нь бүлэглэнэ: зүйл нь <b>объект</b>, өгөгдөл нь <b>атрибут</b>.</li>
    <li>Дэлгэцэд хоёр объект хамт гарч, нэг нь нөгөөгийнхөө нэг эсвэл олон мөртэй бол <b>холбоос</b> (1:1, 1:N).</li>
    <li>Тооцоолж гардаг утгыг (нийлбэр, дундаж, тоо) хадгалахгүй.</li>
    <li>Бүх дэлгэцийнхийг нэгтгэж, объект бүрт <b>id</b> нэмнэ. Гадаад түлхүүрүүд нь физик загварт (<a href="diagrams/er.png">crow's foot</a>) орно.</li>
  </ol>
  <div class="result">
    <div><b>{len(S)}</b>дэлгэц</div><div><b>{len(order)}</b>объект</div><div><b>{found} / {n_attr}</b>атрибут дэлгэцээс (id-гүй)</div><div><b>{len(rels and ERD["relations"])}</b>холбоос</div>
  </div>
</section>
<section id="matrix"><h2>1. Дэлгэц × объект (CRUD): C үүсгэнэ · R уншина · U шинэчилнэ · D устгана</h2>{matrix}</section>
{sheets}
<section><h2>2. ERD-ийн атрибут бүр аль дэлгэцээс гарсан</h2>
<table class="data"><thead><tr><th>Объект</th><th>Атрибут</th><th>Оруулдаг дэлгэц №</th><th>Харуулдаг дэлгэц №</th></tr></thead><tbody>{cover}</tbody></table></section>
<section><h2>3. Холбоос аль дэлгэцээс гарсан</h2>
<table class="data"><thead><tr><th>Объект</th><th>Чанар</th><th>Объект</th><th>Холбоос</th><th>Дэлгэц №</th><th>Дэлгэц дээрх үндэслэл</th></tr></thead><tbody>{rels}</tbody></table></section>
<section class="erd"><h2>4. Нэгтгэсэн үр дүн: концепцийн ERD</h2><img src="focus-er-chen.png" alt="Focus-ийн концепцийн ERD"></section>
</main></body></html>'''


PNG = """const { chromium } = require('/Users/user/Desktop/Start up/ifocus/node_modules/playwright');
(async () => { const b = await chromium.launch({ channel: 'chrome' }); const p = await b.newPage({ viewport: { width: 1180, height: 900 }, deviceScaleFactor: 2 });
await p.goto('file://' + encodeURI(process.argv[1])); await p.locator('#matrix').screenshot({ path: process.argv[2] }); await b.close(); })();"""

if __name__ == '__main__':
    seen = check()
    out = ROOT / 'docs' / 'focus-screen-erd.html'
    out.write_text(build(seen), encoding='utf-8')
    subprocess.run(['node', '-e', PNG, str(out), str(ROOT / 'docs' / 'diagrams' / 'screen-erd-matrix.png')], check=True)
    print('written', out.relative_to(ROOT), 'and docs/diagrams/screen-erd-matrix.png:', len(S), 'screens,', len(ERD['entities']), 'objects,', len(ERD['relations']), 'relationships')
