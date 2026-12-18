"""F.CSM317 A3 постер: жишиг загварыг (дэвсгэр, лого, хэсгийн гарчиг) A3 болгож, агуулга оруулна.

    python scripts/build_mobile_poster.py "~/Desktop/жишиг ppt (2).pptx"

Times New Roman, биеийн бичвэр 24pt, мөр хоорондын зай 1.5, A3 (420 x 297 мм), хэвтээ.
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / 'docs' / 'report' / 'mobile'
OUT = ROOT / 'docs' / 'report' / 'focus-mobile-poster-A3.pptx'
NAVY, BLACK, GREY = RGBColor(0x00, 0x20, 0x60), RGBColor(0, 0, 0), RGBColor(0x55, 0x55, 0x55)

prs = Presentation(str(Path(sys.argv[1]).expanduser()))
slide = prs.slides[0]
W, H = Emu(15120000), Emu(10692000)  # A3 хэвтээ
kx, ky = W / prs.slide_width, H / prs.slide_height
prs.slide_width, prs.slide_height = W, H

shapes = {s.name: s for s in slide.shapes}
# дэвсгэрийн хүрээ master, layout дээр байгаа тул тэднийг ч мөн адил багасгана
for owner in [slide, *prs.slide_masters, *(l for m in prs.slide_masters for l in m.slide_layouts)]:
    for s in owner.shapes:
        if s.left is None or s.width is None:
            continue
        s.left, s.top = Emu(int(s.left * kx)), Emu(int(s.top * ky))
        s.width, s.height = Emu(int(s.width * kx)), Emu(int(s.height * ky))
# сургуулийн нэр логоны хэсэгт багтана


def place(shape, x, y, w, h):
    shape.left, shape.top, shape.width, shape.height = Inches(x), Inches(y), Inches(w), Inches(h)


def write(shape, blocks, *, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, margin=0.08):
    """blocks: (бичвэр, {size, bold, color, before}) мөрүүд."""
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    for i, (text, o) in enumerate(blocks):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        for child in list(pPr):  # загварын сумыг хасна
            pPr.remove(child)
        pPr.set('marL', '0')
        pPr.set('indent', '0')
        p.alignment = o.get('align', align)
        p.line_spacing = o.get('line', 1.5)
        p.space_before = Pt(o.get('before', 0))
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = text
        f = r.font
        f.name, f.size, f.bold = 'Times New Roman', Pt(o.get('size', 24)), o.get('bold', False)
        f.color.rgb = o.get('color', BLACK)


def head(shape, text, x, y, w):
    place(shape, x, y, w, 0.46)
    write(shape, [(text, {'size': 24, 'bold': True, 'color': NAVY, 'line': 1.0})], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=0)


def title_block(text):
    return (text, {'bold': True, 'color': NAVY, 'before': 6})


# ---------------------------------------------------------------- толгой
place(shapes['TextBox 2'], 0.03, 1.38, 2.7, 0.45)
write(shapes['TextBox 2'], [('МЭДЭЭЛЭЛ, ХОЛБООНЫ', {'size': 11, 'bold': True, 'line': 1.0}), ('ТЕХНОЛОГИЙН СУРГУУЛЬ', {'size': 11, 'bold': True, 'line': 1.0})], align=PP_ALIGN.CENTER, margin=0)
place(shapes['Text Box 122'], 2.9, 0.14, 13.5, 0.75)
write(shapes['Text Box 122'], [('ОЛОН ДЭЛГҮҮРИЙГ НЭГТГЭСЭН ECOMMERCE APP', {'size': 32, 'bold': True, 'line': 1.0})], align=PP_ALIGN.CENTER)
place(shapes['Text Box 123'], 2.9, 1.0, 13.5, 0.75)
write(shapes['Text Box 123'], [('Гүйцэтгэгч: Д. Отгон-Эрдэнэ', {'line': 1.0}),
                                ('Мобайл програмчлал (F.CSM317), 2026 он', {'size': 20, 'line': 1.0, 'before': 4})], align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- зүүн багана
head(shapes['Text Box 182'], 'ХУРААНГУЙ', 0.05, 2.02, 2.65)
place(shapes['Text Box 121'], 0.13, 2.52, 2.5, 5.0)
write(shapes['Text Box 121'], [('Олон дэлгүүрийг нэгтгэсэн апп. Захиалга, борлуулалтыг Flutter, SQLite дээр хэрэгжүүлэв.', {})])
head(shapes['Text Box 183'], 'ХОЛБОО БАРИХ', 0.0, 7.62, 2.76)
# цээж зураг: дөрвөлжин зургийг 4:5 харьцаагаар тайрна (эх файл өөрчлөгдөхгүй)
photo = slide.shapes.add_picture(str(SHOTS / 'photo.jpg'), Inches(0.68), Inches(8.12), Inches(1.4), Inches(1.75))
photo.crop_left, photo.crop_right = 0.05, 0.15
photo.line.color.rgb = GREY
photo.line.width = Pt(0.75)
photo._element.nvPicPr.cNvPr.set('descr', 'Гүйцэтгэгчийн зураг')
place(shapes['Text Box 120'], 0.03, 9.95, 2.7, 1.6)
write(shapes['Text Box 120'], [('99845038', {}), ('oggykn@gmail.com', {'size': 22})], align=PP_ALIGN.CENTER, margin=0.01)

# ---------------------------------------------------------------- танилцуулга
head(shapes['Text Box 130'], 'АППЛИКЕЙШНЫ ТАНИЛЦУУЛГА', 2.92, 2.02, 8.95)
place(shapes['Text Box 129'], 2.92, 2.55, 4.4, 9.0)
write(shapes['Text Box 129'], [
    title_block('ҮНДЭСЛЭЛ'),
    ('Сошиал сувагт суурилсан жижиг худалдаанд захиалга, үлдэгдлийн нэгдсэн бүртгэл дутагдаж байна.', {}),
    title_block('ЗОРИЛГО'),
    ('Олон дэлгүүрийн барааг нэг дороос захиалж, дэлгүүр захиалгаа хянах апп бүтээх.', {}),
    title_block('АЧ ХОЛБОГДОЛ'),
    ('Худалдан авагч захиалгын явцаа харж, дэлгүүр үлдэгдлээ зөв хөтөлнө.', {}),
])
place(shapes['Text Box 125'], 7.47, 2.55, 4.4, 9.0)
write(shapes['Text Box 125'], [
    title_block('ЗОРИЛТ'),
    ('1. Дэлгүүр баталгаажуулах', {}),
    ('2. Бараа сагслах, захиалах', {}),
    ('3. Үлдэгдэл, захиалга хянах', {}),
    ('4. UI/UX, SQLite, туршилт', {}),
    title_block('ОНОЛЫН СУДАЛГАА'),
    ('Апп нь B2C marketplace загварт суурилж, захиалгыг дэлгүүрээр дэд захиалгад хуваана. SQLite transaction өгөгдлийн бүрэн бүтэн байдлыг, Flutter cross-platform хөгжүүлэлтийг хангана.', {}),
])

# ---------------------------------------------------------------- үр дүн
head(shapes['Text Box 136'], 'ҮР ДҮН', 12.02, 2.02, 4.4)
for name in ('Text Box 132', 'Text Box 126'):
    el = shapes[name]._element
    el.getparent().remove(el)
pw, ph, gapx = 1.3, 1.3 * 844 / 390, 0.25
for i, shot in enumerate(['01-home', '04-product', '10-cart', '15-order-detail', '17-seller-home', '26-admin-home']):
    x = 12.02 + (i % 3) * (pw + gapx)
    y = 2.55 + (i // 3) * (ph + 0.1)
    pic = slide.shapes.add_picture(str(SHOTS / f'{shot}.png'), Inches(x), Inches(y), Inches(pw), Inches(ph))
    pic.line.color.rgb = RGBColor(0xB0, 0xB8, 0xC4)
    pic.line.width = Pt(0.75)
    pic._element.nvPicPr.cNvPr.set('descr', f'Аппликейшны дэлгэц {shot}')

head(shapes['Text Box 133'], 'ДҮГНЭЛТ', 12.02, 8.33, 4.4)
place(shapes['Text Box 128'], 12.02, 8.82, 4.4, 2.73)
write(shapes['Text Box 128'], [('Нэгдсэн апп захиалгын бүртгэлийг хялбарчилна. Цаашид төлбөр, тайлан, хурдыг сайжруулна.', {})])

prs.save(str(OUT))
print('written', OUT)
