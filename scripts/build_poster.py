"""Fills the course's poster template (PPTX) with the Focus content and sets it to A3.
usage: build_poster.py template.pptx out.pptx shots_dir"""
import io, json, re, sys, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image

SRC, OUT, SHOTS = sys.argv[1], sys.argv[2], Path(sys.argv[3])
W, H = 15120000, 10692000                      # A3 landscape in EMU
CM = 360000
z = zipfile.ZipFile(SRC)
pres = z.read('ppt/presentation.xml').decode()
m = re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"[^>]*/>', pres)
sx, sy = W / int(m.group(1)), H / int(m.group(2))
pres = pres.replace(m.group(0), f'<p:sldSz cx="{W}" cy="{H}"/>')

def scale(x):
    x = re.sub(r'<a:(off|chOff) x="(-?\d+)" y="(-?\d+)"', lambda g: f'<a:{g[1]} x="{round(int(g[2])*sx)}" y="{round(int(g[3])*sy)}"', x)
    x = re.sub(r'<a:(ext|chExt) cx="(\d+)" cy="(\d+)"', lambda g: f'<a:{g[1]} cx="{round(int(g[2])*sx)}" cy="{round(int(g[3])*sy)}"', x)
    return re.sub(r'<a:ln w="(\d+)"', lambda g: f'<a:ln w="{round(int(g[1])*sx)}"', x)

NAVY, BLACK, RED = '002060', '000000', 'C00000'
def run(t, sz=2400, b=False, color=BLACK):
    return (f'<a:r><a:rPr lang="mn-MN" sz="{sz}" b="{int(b)}" i="0" dirty="0"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="Times New Roman"/><a:cs typeface="Times New Roman"/></a:rPr><a:t>{escape(t)}</a:t></a:r>')

def para(t, algn='l', **kw):
    return (f'<a:p><a:pPr marL="0" indent="0" algn="{algn}"><a:lnSpc><a:spcPct val="150000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef>'
            f'<a:spcAft><a:spcPts val="0"/></a:spcAft><a:buNone/></a:pPr>{run(t, **kw)}</a:p>')

def body(paras, anchor='t', ins=0.12):
    i = round(ins * CM)
    return (f'<p:txBody><a:bodyPr wrap="square" lIns="{i}" rIns="{i}" tIns="0" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
            + ''.join(paras) + '</p:txBody>')

slide = scale(z.read('ppt/slides/slide1.xml').decode())

def place(name, box, paras=None, anchor='t'):
    """moves the template's shape `name` to `box` (cm) and, if given, puts our text into it"""
    global slide
    shapes = re.findall(r'<p:(?:sp|pic)>.*?</p:(?:sp|pic)>', slide, re.S)
    old = next(s for s in shapes if f'name="{name}"' in s)
    x, y, w, h = (round(v * CM) for v in box)
    new = re.sub(r'<a:off x="-?\d+" y="-?\d+"\s*/>', f'<a:off x="{x}" y="{y}"/>', old, 1)
    new = re.sub(r'<a:ext cx="\d+" cy="\d+"\s*/>', f'<a:ext cx="{w}" cy="{h}"/>', new, 1)
    if paras is not None:
        new = re.sub(r'<p:txBody>.*</p:txBody>', '', new, flags=re.S)
        new = new.replace('</p:sp>', body(paras, anchor) + '</p:sp>')
    slide = slide.replace(old, new)

def head(t): return [para(t, 'ctr', b=True, color=NAVY)]
def title(t): return para(t, 'l', b=True, color=NAVY)

place('Text Box 122', (7.2, 0.7, 34.5, 1.9), [para('«FOCUS» — ОЛОН ДЭЛГҮҮРИЙН НЭГДСЭН ЦАХИМ ХУДАЛДАА', 'ctr', sz=2800, b=True)])
place('Text Box 123', (7.2, 3.1, 34.5, 1.6), [para('Гүйцэтгэгч: Отгон-Эрдэнэ          Багш: Ч.Даариймаа', 'ctr')])
place('Text Box 182', (0.1, 5.15, 6.75, 1.4), head('ХУРААНГУЙ'), 'ctr')
place('Text Box 121', (0.25, 6.65, 6.5, 13.7), [para(t) for t in ('Олон дэлгүүрийн барааг нэг дороос авах веб апп: нэг сагс, нэг захиалга.', 'Figma, Django, SQL.')])
place('Text Box 183', (0.0, 20.55, 6.95, 1.4), [para('ХОЛБОО БАРИХ', 'ctr', sz=2200, b=True, color=NAVY)], 'ctr')
# the school's name under the logo is part of the template's picture: scaled with the page, not 24pt
old = next(x for x in re.findall(r'<p:sp>.*?</p:sp>', slide, re.S) if 'name="TextBox 2"' in x)
slide = slide.replace(old, re.sub(r'sz="\d+"', 'sz="1000"', old))
place('Text Box 120', (0.25, 26.2, 6.5, 3.2), [para('Утас: ...............'), para('Мэйл: ..............')])
place('Text Box 130', (7.3, 5.15, 34.4, 1.4), head('АППЛИКЕЙШНЫ ТАНИЛЦУУЛГА'), 'ctr')

M = json.loads((SHOTS / 'numbers.json').read_text())
place('Text Box 129', (7.35, 6.7, 10.9, 22.7), [
    title('ҮНДЭСЛЭЛ'), para('Жижиг дэлгүүрүүд тарсан тул харьцуулж захиалахад төвөгтэй.'),
    title('ЗОРИЛГО'), para('Олон дэлгүүрийн нэгдсэн худалдааны апп бүтээх.'),
    title('ЗОРИЛТ'), para('• Судалгаа, шаардлага'), para('• Figma дизайн, UML'), para('• Код, баазын холбоос'),
    title('АЧ ХОЛБОГДОЛ'), para('Цаг хэмнэнэ; дэлгүүрт өөрийн сайт хэрэггүй.')])
place('Text Box 125', (18.55, 6.7, 11.2, 13.0), [
    title('ОНОЛЫН СУДАЛГАА'), para('Барааны хуудасны товч, холбоосын тоо:'),
    para('Shoppy.mn — 108'), para('AliExpress — 96'), para(f'Focus — {M["product_controls"]}', b=True, color=NAVY),
    para('Бүтэц: Django MTV, BCE.')])
place('Text Box 126', (30.05, 6.7, 11.6, 8.3), [
    para('Зочин: хайх, бүртгүүлэх'), para('Хэрэглэгч: сагс, захиалга'), para('Борлуулагч: бараа, орлого'),
    para('Админ: хянах, статистик'), para('Нийт 15 use case.', b=True, color=NAVY)])
place('Text Box 136', (18.55, 19.85, 11.2, 1.3), head('ҮР ДҮН'), 'ctr')
place('Text Box 132', (18.55, 21.2, 11.2, 8.2), [para('', sz=2400)])
place('Text Box 133', (30.05, 21.85, 11.6, 1.3), head('ДҮГНЭЛТ'), 'ctr')
place('Text Box 128', (30.05, 23.2, 11.6, 6.2), [para('15 use case хэрэгжиж, 341 тестээр батлагдав. Цаашид QPay, гар утасны апп нэмнэ.')])

# the logo keeps its own proportions
logo = next(s for s in re.findall(r'<p:pic>.*?</p:pic>', slide, re.S))
ox = re.search(r'<a:off x="(\d+)" y="(\d+)"', logo); ex = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', logo)
cx = round(int(ex[2]) * 3.44 / 6.4)
slide = slide.replace(logo, logo.replace(ex[0], f'<a:ext cx="{cx}" cy="{ex[2]}"').replace(ox[0], f'<a:off x="{int(ox[1]) + (int(ex[1]) - cx) // 2}" y="{ox[2]}"'))

# screenshots: each fills its frame to the edges (cropped from the top of the screen, never stretched)
pics, rels = [], []
def picture(n, shot, box):
    x, y, w, h = box
    im = Image.open(SHOTS / shot).convert('RGB')
    ratio = w / h
    if im.width / im.height > ratio:
        cut = round(im.height * ratio); im = im.crop(((im.width - cut) // 2, 0, (im.width - cut) // 2 + cut, im.height))
    else:
        im = im.crop((0, 0, im.width, round(im.width / ratio)))
    target = round(w / 2.54 * 250)
    if im.width > target:
        im = im.resize((target, round(target / ratio)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=90)
    pics.append((f'ppt/media/focus{n}.jpg', buf.getvalue()))
    rels.append(f'<Relationship Id="rIdF{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/focus{n}.jpg"/>')
    X, Y, CX, CY = (round(v * CM) for v in box)
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{900 + n}" name="Screen {n}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="rIdF{n}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{X}" y="{Y}"/><a:ext cx="{CX}" cy="{CY}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:ln w="9525"><a:solidFill><a:srgbClr val="8EA9DB"/></a:solidFill></a:ln></p:spPr></p:pic>')

extra = (picture(1, '00-guest-home.png', (18.55, 21.2, 7.9, 8.2)) + picture(2, 'mobile/m2-product.png', (26.5, 21.2, 3.25, 8.2))
         + picture(3, '03-guest-product.png', (30.05, 15.1, 11.6, 6.65)))
X, Y, CX, CY = (round(v * CM) for v in (2.0, 22.05, 3.0, 3.9))
extra += (f'<p:sp><p:nvSpPr><p:cNvPr id="950" name="Photo"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{X}" y="{Y}"/><a:ext cx="{CX}" cy="{CY}"/></a:xfrm>'
          f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln w="12700"><a:solidFill><a:srgbClr val="7F7F7F"/></a:solidFill><a:prstDash val="dash"/></a:ln></p:spPr>'
          + body([para('Цээж', 'ctr', color='7F7F7F'), para('зураг', 'ctr', color='7F7F7F')], 'ctr') + '</p:sp>')
slide = slide.replace('</p:spTree>', extra + '</p:spTree>')
srels = z.read('ppt/slides/_rels/slide1.xml.rels').decode().replace('</Relationships>', ''.join(rels) + '</Relationships>')
types = z.read('[Content_Types].xml').decode()
if 'Extension="jpg"' not in types:
    types = types.replace('<Default ', '<Default Extension="jpg" ContentType="image/jpeg"/><Default ', 1)

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as out:
    for info in z.infolist():
        name = info.filename
        data = z.read(name)
        if name == 'ppt/presentation.xml': data = pres.encode()
        elif name == 'ppt/slides/slide1.xml': data = slide.encode()
        elif name == 'ppt/slides/_rels/slide1.xml.rels': data = srels.encode()
        elif name == '[Content_Types].xml': data = types.encode()
        elif re.match(r'ppt/(slideLayouts|slideMasters)/[^/]+\.xml$', name): data = scale(data.decode()).encode()
        out.writestr(info, data)
    for name, data in pics:
        out.writestr(name, data)
print('written', OUT)
