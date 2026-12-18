"""Writes docs/figma/focus-diagrams.svg: all diagrams on one sheet, grouped by the chapters of the report outline.

One file, so the layout is fixed by us and survives the import into Figma; every chapter and diagram is a named layer.

    node scripts/draw_diagrams.mjs && python3 scripts/build_figma_outline.py
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_figma_boards import FONT, INK, MUTED, OUT, source, text  # noqa: E402

D = 'diagrams/'
CHAPTERS = [
    ('1. Юз кейс диаграм', [('Нэгдсэн', 'focus-usecase-diagram'), ('Зочин ба хэрэглэгч', 'appendix/focus-uc-1-buyer'),
                            ('Борлуулагч', 'appendix/focus-uc-2-seller'), ('Admin', 'appendix/focus-uc-3-admin')]),
    ('2. Объектын холбоосын диаграм (ERD)', [('Системийн ERD', D + 'er')]),
    ('3. Үйл ажиллагааны диаграм (Activity)', [
        ('Нэгдсэн 1', D + 'activity-overall-1'), ('Нэгдсэн 2', D + 'activity-overall-2'), ('Зочин', D + 'activity-guest'), ('Захиалах 1', D + 'activity-customer-order-1'), ('Захиалах 2', D + 'activity-customer-order-2'),
        ('Хүлээн авах', D + 'activity-customer-receive'), ('Борлуулагч', D + 'activity-seller'), ('Admin', D + 'activity-admin')]),
    ('4. Шинжилгээний шатны класс диаграм', [
        ('Entity класс', D + 'class'), ('Control класс: зочин', D + 'control-guest'),
        ('Control класс: сагс, захиалга', D + 'control-customer-order'),
        ('Control класс: цуцлах, хүлээн авах, үнэлэх', D + 'control-customer-after'),
        ('Control класс: борлуулагч', D + 'control-seller'), ('Control класс: Admin', D + 'control-admin')]),
    ('5. Шинжилгээний шатны дарааллын диаграм', [
        ('UC1', D + 'seq-uc01'),
        ('UC2', D + 'seq-uc02'),
        ('UC3', D + 'seq-uc03'),
        ('UC4', D + 'seq-uc04'), ('UC4 төлбөр', D + 'seq-uc04b'),
        ('UC5', D + 'seq-cancel'),
        ('UC6', D + 'seq-receive-rate'),
        ('UC7', D + 'seq-uc07'),
        ('UC8', D + 'seq-uc08'),
        ('UC9', D + 'seq-uc09'),
        ('UC10', D + 'seq-uc10'),
        ('UC11', D + 'seq-uc11'),
        ('UC12', D + 'seq-uc12'),
        ('UC13', D + 'seq-uc13'),
        ('UC14', D + 'seq-seller-orders'),
        ('UC15 орсон', D + 'seq-confirm-payment'), ('UC15 ороогүй', D + 'seq-uc15b')]),
    ('6. Төлөвийн диаграм', [('Order', D + 'state-order'), ('SubOrder', D + 'state-suborder'),
                             ('Store', D + 'state-store'), ('Product', D + 'state-product')]),
    ('7. Үйл ажиллагааны объект бүхий диаграм', [('Захиалга', D + 'objects-order'), ('Захиалга цуцлах', D + 'objects-cancel'),
                                                 ('Дэлгүүр ба бараа', D + 'objects-store')]),
    ('8. Backend дарааллын диаграм', [('Захиалах', D + 'seqb-order'), ('Төлбөр', D + 'seqb-payment'),
                                      ('Захиалга цуцлах', D + 'seqb-cancel'), ('Хүлээн авах, үнэлэх', D + 'seqb-receive')]),
    ('9. Архитектур ба дэлгэцийн шилжилт', [('Back end ба front end', D + 'architecture'), ('Байршуулалт', D + 'deployment'),
                                            ('Олон дэлгэц, нэг control', D + 'screens')]),
]
WIDTH, PAD, GAP, CARD = 7200, 160, 100, 40
BRAND, LINE, PAPER = '#1d4ed8', '#cbd5e1', '#f1f5f9'


def rows(items):
    """Diagrams left to right; a new row when the next card no longer fits."""
    out, row, used = [], [], 0.0
    for label, src in items:
        w, h, font, body = source(src)
        if row and used + w + 2 * CARD > WIDTH - 2 * PAD:
            out.append(row)
            row, used = [], 0.0
        row.append((label, w, h, font, body))
        used += w + 2 * CARD + GAP
    return out + [row]


def sheet():
    parts = [text(PAD, 190, 104, 'Олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем'),
             text(PAD, 270, 48, 'Шинжилгээ, зохиомжийн диаграмууд. Д. Отгон-Эрдэнэ', MUTED, 400)]
    y, number = 380, 0
    for chapter, items in CHAPTERS:
        inner = [f'<rect x="{PAD}" y="{y:g}" width="{WIDTH - 2 * PAD}" height="120" rx="12" fill="{BRAND}"/>',
                 text(PAD + 48, y + 82, 60, chapter, '#ffffff')]
        y += 120 + GAP
        for row in rows(items):
            height = max(h for _, _, h, _, _ in row) + 2 * CARD + 80
            x = (WIDTH - sum(w + 2 * CARD for _, w, _, _, _ in row) - GAP * (len(row) - 1)) / 2
            for label, w, h, font, body in row:
                number += 1
                caption = f'Зураг {number}. {label}'
                inner.append(
                    f'<g id="{html.escape(caption)}">'
                    f'<rect x="{x:g}" y="{y:g}" width="{w + 2 * CARD:g}" height="{height:g}" rx="16" fill="#ffffff" stroke="{LINE}" stroke-width="2"/>'
                    f'<g transform="translate({x + CARD:g} {y + CARD:g})" font-family="{html.escape(font)}">{body}</g>'
                    + text(x + CARD, y + height - 36, 30, caption, INK) + '</g>')
                x += w + 2 * CARD + GAP
            y += height + GAP
        parts.append(f'<g id="{html.escape(chapter)}">' + ''.join(inner) + '</g>')
        y += 80
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{y:g}" viewBox="0 0 {WIDTH} {y:g}" font-family="{FONT}">'
            f'<rect x="0" y="0" width="{WIDTH}" height="{y:g}" fill="{PAPER}"/>' + ''.join(parts) + '</svg>'), number


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    svg, count = sheet()
    (OUT / 'focus-diagrams.svg').write_text(svg, encoding='utf-8')
    print(count, 'diagrams,', len(svg.encode()) // 1024, 'KB')
