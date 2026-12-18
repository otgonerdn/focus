"""Writes docs/figma/*.svg: every diagram and wireframe screen laid out on three titled boards, ready to drop into Figma.

Each diagram is a named group (the SVG id becomes the Figma layer name), so the boards stay editable after import:
drag the three files onto a Figma canvas. Run after changing a diagram or a wireframe:

    node scripts/draw_diagrams.mjs && python3 scripts/build_figma_boards.py
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import build_wireframes as wf   # noqa: E402

DOCS = ROOT / 'docs'
OUT = DOCS / 'figma'
D = 'diagrams/'
# a source is a path under docs/ (without .svg) or the number of a wireframe screen
BOARDS = [
    ('1-shaardlaga-delgets', '1 · Шаардлага ба дэлгэц', [
        ('Use case диаграм', [('Use case · нэгдсэн', 'focus-usecase-diagram'), ('Use case · зочин, хэрэглэгч', 'appendix/focus-uc-1-buyer'),
                              ('Use case · борлуулагч', 'appendix/focus-uc-2-seller'), ('Use case · админ', 'appendix/focus-uc-3-admin')]),
        ('Дэлгэцийн дизайн (wireframe)', [(f'Дэлгэц {s["no"]:02d} · {s["title"]}', s['no']) for s in wf.SCREENS]),
        ('Дэлгэцийн шилжилт', [('Screens · олон дэлгэц, нэг control', D + 'screens')]),
    ]),
    ('2-ugugdul-klass', '2 · Өгөгдөл ба класс', [
        ('ERD', [('ERD · концепцийн загвар (Chen)', 'focus-er-chen'), ('ERD · физик загвар (crow’s foot)', D + 'er')]),
        ('Control ба entity класс', [('Control · зочин', D + 'control-guest'), ('Control · сагс, захиалга', D + 'control-customer-order'),
                                     ('Control · цуцлах, авах, үнэлэх', D + 'control-customer-after'), ('Control · борлуулагч', D + 'control-seller'),
                                     ('Control · админ', D + 'control-admin'), ('Class диаграм', D + 'class')]),
        ('State диаграм', [('State · Order', D + 'state-order'), ('State · SubOrder', D + 'state-suborder'),
                           ('State · Store', D + 'state-store'), ('State · Product', D + 'state-product')]),
        ('Объекттой activity', [('Объект · захиалга', D + 'objects-order'), ('Объект · цуцлалт', D + 'objects-cancel'),
                                ('Объект · дэлгүүр, бараа', D + 'objects-store')]),
    ]),
    ('3-yavts-arhitektur', '3 · Явц ба архитектур', [
        ('Activity диаграм', [('Activity · нэгдсэн', D + 'activity-overall'), ('Activity · зочин', D + 'activity-guest'),
                              ('Activity · захиалах', D + 'activity-customer-order'), ('Activity · хүлээн авах', D + 'activity-customer-receive'),
                              ('Activity · борлуулагч', D + 'activity-seller'), ('Activity · админ', D + 'activity-admin')]),
        ('Sequence диаграм', [('Sequence · зочин', D + 'seq-guest'), ('Sequence · захиалах', D + 'seq-order'), ('Sequence · цуцлах', D + 'seq-cancel'),
                              ('Sequence · хүлээн авах, үнэлэх', D + 'seq-receive-rate'), ('Sequence · дэлгүүр, бараа', D + 'seq-seller-shop'),
                              ('Sequence · үнэ, орлого', D + 'seq-seller-price-stock'), ('Sequence · борлуулагчийн захиалга', D + 'seq-seller-orders'),
                              ('Sequence · админ', D + 'seq-admin'), ('Sequence · төлбөр баталгаажуулах', D + 'seq-confirm-payment')]),
        ('Backend sequence', [('Backend · захиалах', D + 'seqb-order'), ('Backend · төлбөр', D + 'seqb-payment'),
                              ('Backend · цуцлах', D + 'seqb-cancel'), ('Backend · хүлээн авах, үнэлэх', D + 'seqb-receive')]),
        ('Архитектур ба байршуулалт', [('Архитектур', D + 'architecture'), ('Байршуулалт', D + 'deployment')]),
    ]),
]
FONT = 'Inter, Helvetica, Arial, sans-serif'
INK, MUTED = '#0f172a', '#475569'
PAD, GAP, ROW = 120, 120, 7600


def source(src):
    """(width, height, font of the root element, children) of one diagram or screen."""
    svg = wf.svg(wf.SCREENS[src - 1]['svg']) if isinstance(src, int) else (DOCS / f'{src}.svg').read_text(encoding='utf-8')
    head = re.search(r'<svg[^>]*>', svg)
    w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', head.group()).groups())
    font = re.search(r'font-family="([^"]*)"', head.group())
    body = svg[head.end():svg.rindex('</svg>')]
    body = re.sub(r'<defs>.*?</defs>', '', body, flags=re.S)
    body = body.replace('width="100%" height="100%"', f'width="{w:g}" height="{h:g}"')
    return w, h, font.group(1) if font else FONT, body


def text(x, y, size, s, colour=INK, weight=700):
    return f'<text x="{x:g}" y="{y:g}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{colour}">{html.escape(s)}</text>'


def board(title, sections):
    parts, y, width = [], PAD + 90, 0.0
    parts.append(text(PAD, PAD + 30, 72, title))
    for name, items in sections:
        y += 110
        inner = [text(PAD, y, 46, name, MUTED), f'<rect x="{PAD}" y="{y + 24:g}" width="240" height="6" fill="#1d4ed8"/>']
        y += 80
        x, row_h = float(PAD), 0.0
        for label, src in items:
            w, h, font, body = source(src)
            if x > PAD and x + w > ROW:
                x, y, row_h = float(PAD), y + row_h + GAP, 0.0
            inner.append(f'<g id="{html.escape(label)}">' + text(x, y + 28, 28, label)
                         + f'<g transform="translate({x:g} {y + 52:g})" font-family="{html.escape(font)}">{body}</g></g>')
            x += w + GAP
            row_h = max(row_h, h + 52)
            width = max(width, x - GAP)
        y += row_h + 60
        parts.append(f'<g id="{html.escape(name)}">' + ''.join(inner) + '</g>')
    w, h = width + PAD, y + PAD
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}">'
            f'<rect x="0" y="0" width="{w:g}" height="{h:g}" fill="#ffffff"/>' + ''.join(parts) + '</svg>')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    used = {s for _, _, secs in BOARDS for _, items in secs for _, s in items}
    files = [*DOCS.glob('diagrams/*.svg'), *DOCS.glob('appendix/*.svg'), *DOCS.glob('*.svg')]
    missing = sorted(str(p.relative_to(DOCS))[:-4] for p in files if str(p.relative_to(DOCS))[:-4] not in used)
    if missing:
        sys.exit(f'not on any board: {missing}')
    for name, title, sections in BOARDS:
        svg = board(title, sections)
        (OUT / f'{name}.svg').write_text(svg, encoding='utf-8')
        size = re.search(r'width="([\d.]+)" height="([\d.]+)"', svg).groups()
        print(f'{name}.svg', 'x'.join(size), f'{len(svg.encode()) // 1024} KB', sum(len(i) for _, i in sections), 'items')
