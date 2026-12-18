// 16 слайдын илтгэл (docs/report/focus-iltgel.pptx). Диаграмууд PowerPoint-ын дүрсээр зурагдсан тул засах боломжтой.
//   PPTX_SKILL=<pptx skill хавтас> NODE_PATH=<node_modules> node scripts/build_slides.js
// PPTX_SKILL байвал өнгөний сэдвийг (theme) файлд бичнэ.
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const sharp = require('sharp');

const DOCS = path.join(__dirname, '..', 'docs');
// COURSE=csa350 гэвэл Програм хангамжийн инженерчлэлийн төслийн нүүртэй, тусдаа файл гарна.
const COURSE = process.env.COURSE === 'csa350'
  ? { code: 'F.CSA350', name: 'Програм хангамжийн инженерчлэлийн төсөл', file: 'focus-iltgel-F.CSA350.pptx' }
  : { code: 'F.CSM317', name: 'Мобайл програмчлал', file: 'focus-iltgel.pptx' };
// VARIANT=canva: Canva-д оруулах, илүү дэлгэрэнгүй, энгийн тайлбартай хувилбар.
const WIDE = process.env.VARIANT === 'canva';
const OUT = path.join(DOCS, 'report', WIDE ? COURSE.file.replace('.pptx', '-canva.pptx') : COURSE.file);

const THEME = {
  name: 'Focus', headFontFace: 'Arial', bodyFontFace: 'Arial',
  colors: {
    dk1: '0F172A', lt1: 'FFFFFF', dk2: '1E2761', lt2: 'F1F5F9', accent1: '1D4ED8', accent2: '0E6978',
    accent3: '475569', accent4: '1E3A5F', accent5: '38BDF8', accent6: '64748B', hlink: '1D4ED8', folHlink: '475569',
  },
};

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = 'Focus: олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем';
pres.author = 'Д. Отгон-Эрдэнэ';
const C = pres.SchemeColor;
const INK = C.text1, WHITE = C.background1, SOFT = C.background2, NAVY = C.text2;
const BLUE = C.accent1, TEAL = C.accent2, SLATE = C.accent3, DEEP = C.accent4, SKY = C.accent5, MUTED = C.accent6;

// ---------------------------------------------------------------- layouts
const darkTitle = { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.62, w: 12.33, h: 0.66, fontSize: 28, bold: true, color: WHITE, margin: 0, align: 'left', valign: 'middle' }, text: '' } };
pres.defineSlideMaster({ title: 'TITLE_DARK', background: { color: THEME.colors.dk2 }, objects: [darkTitle] });
pres.defineSlideMaster({
  title: 'CONTENT', background: { color: THEME.colors.lt1 },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.26, w: 12.33, h: 0.56, fontSize: 28, bold: true, color: NAVY, margin: 0, align: 'left', valign: 'middle' }, text: '' } },
    { placeholder: { options: { name: 'sub', type: 'body', x: 0.5, y: 0.86, w: 12.33, h: 0.32, fontSize: 14, color: MUTED, margin: 0, align: 'left', valign: 'middle' }, text: '' } },
    { text: { text: `Focus - ${COURSE.code} ${COURSE.name}`, options: { x: 0.5, y: 7.12, w: 6, h: 0.24, fontSize: 10, color: MUTED, margin: 0 } } },
  ],
  slideNumber: { x: 12.33, y: 7.12, w: 0.5, h: 0.24, fontSize: 10, color: MUTED, align: 'right', margin: 0 },
});

// ---------------------------------------------------------------- helpers
const PLAIN = {
  'Хэрэгцээ шаардлага - Юз кейс диаграм': ['Хэн юу хийж чадахыг харуулна: 4 оролцогч, 15 use case'],
  'Объектын холбоосын диаграм - ERD': ['Системд ямар мэдээлэл хадгалагдаж, хоорондоо хэрхэн холбогдохыг харуулна'],
  'Үйл ажиллагааны диаграм - Activity': ['Бараа захиалахад ямар алхам явагдахыг харуулна', 'Дэлгүүр нээхээс бараа үнэлэх хүртэлх бүтэн урсгал'],
  'Шинжилгээний шатны класс диаграм': ['Control класс бүр нэг use case-ийн логикийг гүйцэтгэнэ'],
  'Шинжилгээний шатны дарааллын диаграм': ['Бараа захиалахад дэлгэц, контроллер, өгөгдөл ямар дарааллаар ажиллах вэ', 'Admin шилжүүлсэн төлбөрийг хэрхэн баталгаажуулах вэ', 'Борлуулагч үнэ солих, бараа орлого авах үед юу болох вэ'],
  'Төлөвийн диаграм': ['Захиалга, дэлгүүр, барааны төлөв юунаас юу болж өөрчлөгдөхийг харуулна'],
  'Үйл ажиллагааны объект бүхий диаграм': ['Алхам бүрд ямар объект үүсэж, ямар төлөвт шилжихийг харуулна'],
};
// 16 слайд, 8 минут: слайд бүрийн дуусах ёстой хугацаа
const CLOCK = ['0:45', '1:15', '1:50', '2:10', '2:30', '2:50', '3:25', '3:55', '4:20', '4:55', '5:30', '5:55', '6:20', '6:50', '7:20', '8:00'];
let slideNo = 0;
const timed = (notes) => (WIDE ? notes : `[${CLOCK[slideNo++]} гэхэд дуусгана] ${notes}`);
const used = {};
const slideOf = (section, title, sub, notes) => {
  if (WIDE && PLAIN[title]) { const i = used[title] || 0; used[title] = i + 1; sub = PLAIN[title][i] || sub; }
  const s = pres.addSlide({ masterName: 'CONTENT', sectionTitle: section });
  s.addText(title, { placeholder: 'title' });
  s.addText(sub, { placeholder: 'sub' });
  s.addNotes(timed(notes));
  return s;
};
const T = (s, text, x, y, w, h, o = {}) => s.addText(text, { x, y, w, h, isTextBox: true, margin: 0, fontSize: 14, color: INK, valign: 'top', align: 'left', ...o });
const rect = (s, x, y, w, h, o = {}) => s.addShape(o.round ? pres.ShapeType.roundRect : pres.ShapeType.rect, {
  x, y, w, h, ...(o.round ? { rectRadius: o.round } : {}),
  fill: o.fill === null ? { type: 'none' } : { color: o.fill || WHITE, transparency: o.alpha || 0 },
  line: o.line === null ? { type: 'none' } : { color: o.line || SLATE, width: o.lw || 0.75, dashType: o.dash || 'solid' },
});
const node = (s, text, x, y, w, h, o = {}) => s.addText(text, {
  shape: o.shape || pres.ShapeType.roundRect, x, y, w, h, ...(o.shape ? {} : { rectRadius: 0.06 }),
  fill: { color: o.fill || WHITE, transparency: o.alpha || 0 }, line: { color: o.line || SLATE, width: o.lw || 1 },
  fontSize: o.size || 12, color: o.color || INK, bold: !!o.bold, align: 'center', valign: 'middle', margin: 2,
});
const line = (s, x1, y1, x2, y2, o = {}) => s.addShape(pres.ShapeType.line, {
  x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1,
  line: { color: o.color || SLATE, width: o.width || 1, dashType: o.dash || 'solid', ...(o.end ? { endArrowType: o.end } : {}) },
});
const poly = (s, pts, o = {}) => pts.slice(1).forEach((q, i) => line(s, pts[i][0], pts[i][1], q[0], q[1], { ...o, end: i === pts.length - 2 ? o.end : undefined }));
const dot = (s, cx, cy, d = 0.2) => s.addShape(pres.ShapeType.ellipse, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color: INK }, line: { color: INK, width: 0.5 } });
const finalNode = (s, cx, cy, d = 0.22) => {
  s.addShape(pres.ShapeType.ellipse, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color: WHITE }, line: { color: INK, width: 1.25 } });
  dot(s, cx, cy, d * 0.55);
};
const diamond = (s, cx, cy) => s.addShape(pres.ShapeType.diamond, { x: cx - 0.19, y: cy - 0.17, w: 0.38, h: 0.34, fill: { color: SOFT }, line: { color: SLATE, width: 1 } });
const badge = (s, n, x, y, o = {}) => s.addText(String(n), { shape: pres.ShapeType.ellipse, x, y, w: 0.42, h: 0.42, fill: { color: o.fill || BLUE }, line: { type: 'none' }, color: WHITE, fontSize: 14, bold: true, align: 'center', valign: 'middle', margin: 0 });
const bulletRuns = (items, o = {}) => items.map((t, i) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: i < items.length - 1, paraSpaceAfter: o.gap ?? 6 } }));

// ================================================================ VARIANT=canva: нэмэлт слайдууд
const M = require(path.join(DOCS, 'report/thesis/metrics.json'));
const sizeOf = (b) => {
  if (b[0] === 0x89) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  for (let i = 2; i < b.length;) {
    const m = b[i + 1], len = b.readUInt16BE(i + 2);
    if (m >= 0xc0 && m <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    i += 2 + len;
  }
  throw new Error('unknown image');
};
const full = (s, file, o = {}) => {
  const abs = path.join(DOCS, file);
  const [width, height] = sizeOf(fs.readFileSync(abs));
  const box = { x: 0.5, y: 1.4, w: 12.33, h: 5.55, ...o };
  const k = Math.min(box.w / width, box.h / height);
  s.addImage({ path: abs, x: box.x + (box.w - width * k) / 2, y: box.y + (box.h - height * k) / 2, w: width * k, h: height * k, altText: path.basename(file) });
};
const points = (s, items, x, y, w, h, size = 22) => T(s, bulletRuns(items, { gap: 16 }), x, y, w, h, { fontSize: size });
const grid = (s, head, rows, o) => s.addTable([
  head.map((t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } })),
  ...rows.map((r, i) => r.map((t, k) => ({ text: t, options: { bold: k === 0, fill: { color: i % 2 ? SOFT : WHITE } } }))),
], { x: 0.5, y: 1.45, w: 12.33, fontSize: 15, color: INK, valign: 'middle', margin: 0.08, border: { pt: 0.75, color: 'CBD5E1' }, ...o });

function intro() {
  pres.defineSlideMaster({ title: 'COVER', background: { color: THEME.colors.dk2 }, objects: [{ placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 2.25, w: 12.33, h: 1.5, fontSize: 36, bold: true, color: WHITE, margin: 0, align: 'left', valign: 'middle' }, text: '' } }] });
  let s = pres.addSlide({ masterName: 'COVER', sectionTitle: 'Танилцуулга' });
  T(s, `${COURSE.code} ${COURSE.name}`, 0.5, 1.7, 12.3, 0.4, { color: SKY, fontSize: 18 });
  s.addText('Focus: олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем', { placeholder: 'title' });
  T(s, 'Бие даалтын ажил\nГүйцэтгэсэн: Д. Отгон-Эрдэнэ\nШалгасан багш: Б.Батзолбоо\nЛабораторийн цаг: 1-7 пар', 0.5, 4.3, 8, 1.7, { color: SOFT, fontSize: 18, lineSpacingMultiple: 1.25 });
  s.addNotes('Сайн байна уу. «Focus» олон дэлгүүрийг нэгтгэсэн цахим худалдааны системийг танилцуулъя.');

  s = slideOf('Танилцуулга', 'Агуулга', 'Илтгэл дараах дарааллаар явна', 'Эхлээд сэдэв, дараа нь шинжилгээ, зохиомж, диаграмууд, эцэст нь дүгнэлт.');
  const toc = ['Удиртгал', 'Сэдвийн үндэслэл', 'Зорилго, зорилтууд', 'Онцлог, давуу тал', 'Судалсан системүүд', 'Юз кейс диаграм, тодорхойлолт', 'Дэлгэцийн зохиомж',
    'Объектын холбоосын диаграм - ERD', 'Үйл ажиллагааны диаграм - Activity', 'Шинжилгээний шатны класс диаграм', 'Шинжилгээний шатны дарааллын диаграм', 'Төлөвийн диаграм', 'Үйл ажиллагааны объект бүхий диаграм', 'Дүгнэлт'];
  [0, 1].forEach((c) => T(s, toc.slice(c * 7, c * 7 + 7).map((t, i) => ({ text: `${c * 7 + i + 1}. ${t}`, options: { breakLine: i < 6, paraSpaceAfter: 14 } })), 0.7 + c * 6.2, 1.7, 6, 5, { fontSize: 20 }));
}

function about() {
  let s = slideOf('Танилцуулга', 'Удиртгал', 'Focus гэж юу вэ', 'Focus бол олон дэлгүүрийн барааг нэг дороос захиалах веб систем.');
  points(s, ['Олон дэлгүүрийн барааг нэг дороос хайж, захиалдаг веб систем', 'Дөрвөн төрлийн хэрэглэгчтэй: Зочин, Хэрэглэгч, Борлуулагч, Admin', '15 use case, 17 дэлгэц, 15 өгөгдлийн хүснэгт'], 0.6, 1.8, 5.3, 4.8);
  full(s, 'report/img/screens/m-home.jpg', { x: 10.2, y: 1.35, w: 2.6, h: 5.6 });
  full(s, 'report/img/screens/m-product.jpg', { x: 6.9, y: 1.35, w: 2.6, h: 5.6 });

  s = slideOf('Танилцуулга', 'Сэдвийн үндэслэл', 'Жижиг дэлгүүр, худалдан авагчид ямар асуудал тулгардаг вэ', 'Жижиг дэлгүүрүүд барааг сошиал хуудсаар танилцуулж, захиалгыг чатаар авдгаас үүсэх асуудлууд.');
  [['Бараа олдохгүй', 'Сошиал постын дунд алга болдог тул хайж, шүүхэд хэцүү'],
    ['Захиалга тодорхойгүй', 'Захиалгаа хаана явааг худалдан авагч мэдэхгүй'],
    ['Итгэл муу', 'Урьдчилж төлөхөөс эмээдэг, үнэлгээ нь бодит худалдан авалттай холбоогүй'],
    ['Гар ажиллагаа их', 'Борлуулагч захиалга, үлдэгдлээ гараар тооцдог'],
    ['Өөрийн сайт үнэтэй', 'Хийхэд мэдлэг, зардал их шаардагдана']]
    .forEach(([head, body], i) => {
      const y = 1.6 + i * 1.02;
      rect(s, 0.5, y, 12.33, 0.86, { round: 0.08, line: null, fill: SOFT });
      badge(s, i + 1, 0.75, y + 0.22);
      T(s, head, 1.4, y, 3.3, 0.86, { fontSize: 20, bold: true, color: NAVY, valign: 'middle' });
      T(s, body, 4.8, y, 7.8, 0.86, { fontSize: 18, valign: 'middle' });
    });

  s = slideOf('Танилцуулга', 'Зорилго, зорилтууд', 'Юу хийхийг зорьсон бэ', 'Нэг зорилго, системийн зургаан зорилт.');
  rect(s, 0.5, 1.5, 12.33, 1.2, { round: 0.1, line: null, fill: SOFT });
  T(s, 'Зорилго: олон дэлгүүрээс нэг сагсаар захиалж, борлуулагч дэлгүүрээ өөрөө хөтлөх веб системийг бүтээх', 0.8, 1.5, 11.8, 1.2, { fontSize: 20, bold: true, color: NAVY, valign: 'middle' });
  ['Бараа хайж, ангиллаар шүүж үзэх', 'Олон дэлгүүрийн барааг нэг сагсаар захиалах', 'Захиалгаа хянаж, хүлээн авч, үнэлэх', 'Борлуулагч дэлгүүр, барааг бие даан хөтлөх', 'Admin дэлгүүр, төлбөрийг шалгах', 'Дэлгүүр бүрээр үлдэгдэл, төлбөрийг тооцох']
    .forEach((t, i) => { badge(s, i + 1, 0.7, 2.98 + i * 0.66); T(s, t, 1.35, 2.98 + i * 0.66, 11, 0.42, { fontSize: 19, valign: 'middle' }); });

  s = slideOf('Танилцуулга', 'Онцлог, давуу тал', 'Focus юугаараа давуу вэ', 'Олон дэлгүүр, нэг сагс гэдэг нь гол онцлог.');
  [['Нэг сагс', 'Олон дэлгүүрийн барааг нэг удаа захиална'],
    ['Бүртгэлгүй үзнэ', 'Зочин бараа хайж, үзэж болно'],
    ['Шалгагдсан дэлгүүр', 'Admin баталгаажуулсан дэлгүүрийн бараа л харагдана'],
    ['Бодит үнэлгээ', 'Зөвхөн барааг авсан хэрэглэгч үнэлнэ'],
    ['Үлдэгдэл автоматаар', 'Захиалахад хасагдаж, цуцлахад буцна'],
    ['Монгол хэрэглээнд', 'Аймаг, дүүрэг, хороотой хаяг, утасны дугаараар нэвтрэх']]
    .forEach(([head, body], i) => {
      const x = 0.5 + (i % 3) * 4.19, y = 1.55 + Math.floor(i / 3) * 2.62;
      rect(s, x, y, 3.95, 2.4, { round: 0.1, line: null, fill: SOFT });
      badge(s, i + 1, x + 0.25, y + 0.22);
      T(s, head, x + 0.25, y + 0.82, 3.5, 0.45, { fontSize: 20, bold: true, color: NAVY });
      T(s, body, x + 0.25, y + 1.36, 3.5, 0.9, { fontSize: 16 });
    });

  s = slideOf('Танилцуулга', 'Онцлог, давуу тал', 'Сошиал хуудсаар худалдахтай харьцуулбал', 'Өдөр тутмын үйлдэл бүр дээр ямар ялгаа гарахыг харуулав.');
  grid(s, ['Үйлдэл', 'Сошиал хуудас, чатаар', 'Focus системд'], [
    ['Бараа хайх', 'Пост гүйлгэж хайна', 'Ангилал, шүүлтүүр, хайлт'],
    ['Захиалах', 'Чат, утсаар тохирно', 'Сагс, хаяг, төлбөр, захиалгын дугаар'],
    ['Олон дэлгүүр', 'Дэлгүүр бүртэй тусад нь харилцана', 'Нэг сагс, нэг захиалга'],
    ['Үлдэгдэл', 'Гараар тооцно', 'Автоматаар хасагдана'],
    ['Захиалгын төлөв', 'Асууж мэднэ', '«Миний захиалга»-аас харна'],
    ['Үнэлгээ', 'Хэн ч бичиж болно', 'Зөвхөн хүлээн авсан хүн бичнэ'],
  ], { colW: [3, 4.3, 5.03], rowH: 0.68, fontSize: 17 });
}

function measure() {
  const s = slideOf('Шинжилгээ', 'Судалсан олон улсын болон монгол системүүд', 'Дэлгэц хэр энгийн болохыг товч, холбоос (control) тоолж харьцуулав', 'Control гэдэг нь дарах, бөглөх боломжтой элемент. Цөөн байх тусам хэрэглэгчид сонгоход хялбар.');
  grid(s, ['Хуудас', 'Focus', 'Shoppy.mn', 'AliExpress'], [
    ['Нүүр: control', String(M.home.controls), '89', '224'], ['Нүүр: үг', String(M.home.words), '337', '4068'],
    ['Жагсаалт: control', String(M.list.controls), '436', '253'], ['Жагсаалт: үг', String(M.list.words), '1311', '1486'],
    ['Барааны хуудас: control', String(M.product.controls), '108', '96'], ['Барааны хуудас: үг', String(M.product.words), '806', '571'],
  ], { colW: [4.33, 2.6, 2.7, 2.7], rowH: 0.62, fontSize: 18 });
  T(s, '1440 × 900 дэлгэц. Shoppy.mn, AliExpress 2026.11.29, Focus 2026.12.14-нд хэмжсэн.', 0.5, 6.4, 12.3, 0.3, { fontSize: 12, color: MUTED });
}

function useCases() {
  for (const [file, sub, note, groups] of [
    ['appendix/focus-uc-1-buyer.png', 'Зочин үзэж бүртгүүлнэ, Хэрэглэгч захиалж, хүлээн авч, үнэлнэ', 'Хэрэглэгч Зочны боломжуудыг бүгдийг нь авна.',
      [['Зочин', ['1. Бараа хайж үзэх', '2. Бүртгүүлэх']], ['Хэрэглэгч', ['3. Сагсанд бараа нэмэх, хасах', '4. Бараа захиалах (4a хаяг, 4b төлбөр)', '5. Захиалга цуцлах', '6. Хүлээн авсныг батлах (6a үнэлэх)']]]],
    ['appendix/focus-uc-2-seller.png', 'Борлуулагч дэлгүүр нээж, бараа, үнэ, орлого, захиалгаа хөтөлнө', 'Борлуулагчийн таван use case.',
      [['Борлуулагч', ['7. Дэлгүүр нээж тохируулах', '8. Бараа нэмэх, хасах, засах', '9. Үнэ шинэчлэх', '10. Бараа орлого авах', '14. Захиалга харах']]]],
    ['appendix/focus-uc-3-admin.png', 'Admin дэлгүүр, ангилал, төлбөр, статистикийг хариуцна', 'Admin-ы дөрвөн use case.',
      [['Admin', ['11. Дэлгүүр баталгаажуулж, хаах', '12. Ангилал нэмэх, засах', '13. Борлуулалтын статистик харах', '15. Төлбөр баталгаажуулах']]]]]) {
    const s = slideOf('Шинжилгээ', 'Хэрэгцээ шаардлага - Юз кейс диаграм', sub, note);
    full(s, file, { w: 8.1 });
    T(s, groups.flatMap(([who, list]) => [
      { text: who, options: { bold: true, color: NAVY, fontSize: 20, breakLine: true, paraSpaceAfter: 8, paraSpaceBefore: 14 } },
      ...list.map((t) => ({ text: t, options: { breakLine: true, paraSpaceAfter: 8 } })),
    ]), 8.9, 1.4, 3.95, 5.5, { fontSize: 16 });
  }
  const s = slideOf('Шинжилгээ', 'Юз кейсийн тодорхойлолт', 'Жишээ: UC4 Бараа захиалах', 'Хамгийн гол use case. Хаяг оруулах, төлбөр сонгох хоёр нь заавал орно.');
  grid(s, ['Үзүүлэлт', 'Тайлбар'], [
    ['Оролцогч', 'Хэрэглэгч'],
    ['Урьдчилсан нөхцөл', 'Нэвтэрсэн, сагсанд бараа байгаа'],
    ['Үндсэн урсгал', '1. Сагснаас «Захиалах» дарна\n2. Утас, хаягаа оруулна (4a)\n3. Төлбөрийн хэлбэр сонгоно: дансаар эсвэл бэлнээр (4b)\n4. Систем үлдэгдлийг хасаж, захиалгыг дэлгүүр бүрээр хуваана\n5. Дансаар бол шилжүүлээд «Би шилжүүлсэн» дарна'],
    ['Өөр урсгал', 'Үлдэгдэл хүрэлцэхгүй бол захиалга үүсэхгүй. Хаяг буруу бол алдааг харуулна'],
    ['Үр дүн', 'Захиалга үүсэж, сагс хоосорно'],
  ], { colW: [2.9, 9.43], rowH: [0.45, 0.5, 0.5, 1.9, 0.75, 0.5], fontSize: 17 });
}

function relations() {
  const s = slideOf('Дэлгэцийн зохиомж', 'Объектын холбоосын диаграм - ERD', 'Гол холбоог энгийн үгээр тайлбарлавал', 'ERD дээрх хамгийн чухал холбоонууд.');
  grid(s, ['Холбоо', 'Харьцаа', 'Тайлбар'], [
    ['SELLER - STORE', '1 : 1', 'Борлуулагч нэг дэлгүүртэй'],
    ['STORE - PRODUCT', '1 : олон', 'Дэлгүүр олон бараатай'],
    ['CATEGORY - PRODUCT', '1 : олон', 'Бараа нэг ангилалд орно'],
    ['CUSTOMER - CART', '1 : 1', 'Хэрэглэгч нэг сагстай'],
    ['CUSTOMER - ORDER', '1 : олон', 'Хэрэглэгч олон захиалга өгнө'],
    ['ORDER - SUB_ORDER', '1 : олон', 'Захиалга дэлгүүр бүрээр хуваагдана'],
    ['SUB_ORDER - DELIVERY', '1 : 1', 'Дэлгүүр бүр тусдаа хүргэнэ'],
    ['PRODUCT - REVIEW', '1 : олон', 'Бараанд олон үнэлгээ өгнө'],
  ], { colW: [3.6, 1.8, 6.93], rowH: 0.55, fontSize: 17 });
}

function bce() {
  for (const [file, sub, note] of [
    ['diagrams/control-guest.png', 'Дэлгэц (Boundary), логик (Control), өгөгдөл (Entity): Зочин', 'Дэлгэц шууд өгөгдөлтэй холбогдохгүй, Control классаар дамжина.'],
    ['diagrams/control-customer-order.png', 'Дэлгэц, логик, өгөгдөл: сагс ба захиалга', 'CartController сагсыг, CheckoutController захиалгыг хариуцна.']]) {
    const s = slideOf('Загварчлал', 'Шинжилгээний шатны класс диаграм', sub, note);
    full(s, file);
  }
}

function receiveSequence() {
  const s = slideOf('Загварчлал', 'Шинжилгээний шатны дарааллын диаграм', 'Хэрэглэгч бараагаа авснаа баталгаажуулж, үнэлгээ өгөх', 'Хүлээн авсныг баталгаажуулсны дараа үнэлгээний хэсэг гарна.');
  full(s, 'diagrams/seq-receive-rate.png');
}

async function wideMockups() {
  pres.addSection({ title: 'Дэлгэцийн зохиомж' });
  const pairs = [
    [['01', 0, 'MOCK01: Нүүр хуудас'], ['02', 0, 'MOCK02: Барааны жагсаалт'], 'Зочин ангиллаар үзэж, нэрээр хайж, шүүнэ'],
    [['03', 0, 'MOCK03: Барааны дэлгэрэнгүй'], ['04', 0, 'MOCK04: Бүртгүүлэх'], 'Барааг үзээд, худалдан авахаар бол бүртгүүлнэ'],
    [['05', 0, 'MOCK05: Сагс'], ['06', 0, 'MOCK06: Хаяг, төлбөр'], 'Олон дэлгүүрийн бараа нэг сагсанд орж, нэг удаа захиалагдана'],
    [['16', 0, 'MOCK17: Дансаар шилжүүлэх'], ['07', 0, 'MOCK07: Миний захиалга'], 'Төлбөрөө шилжүүлээд, захиалгынхаа явцыг харна'],
    [['08', 0, 'MOCK08: Захиалгын дэлгэрэнгүй'], ['09', 510, 'MOCK09: Бараа үнэлэх'], 'Бараагаа авсны дараа баталгаажуулж, үнэлгээ өгнө'],
    [['12a', 0, 'MOCK12: Дэлгүүр нээх'], ['12', 0, 'MOCK12: Дэлгүүрийн тохиргоо'], 'Борлуулагч дэлгүүрээ өөрөө нээж тохируулна'],
    [['10', 0, 'MOCK10: Борлуулагчийн самбар'], ['11', 0, 'MOCK11: Барааны жагсаалт'], 'Бараа, үнэ, орлогоо нэг дороос хөтөлнө'],
    [['13', 0, 'MOCK13: Бараа нэмэх'], ['17', 0, 'MOCK16: Ирсэн захиалга'], 'Шинэ бараа нэмж, ирсэн захиалгаа харна'],
    [['14', 0, 'MOCK14: Admin-ы самбар'], ['15', 0, 'MOCK15: Ангилал'], 'Admin дэлгүүр, төлбөрийг баталгаажуулж, ангиллыг засна'],
  ];
  for (const [a, b, text] of pairs) {
    const s = slideOf('Дэлгэцийн зохиомж', 'Дэлгэцийн зохиомж', text, text);
    picture(s, await shot(a[0], a[1]), 0.5, 1.65, 6.05, 3.78, a[2]);
    picture(s, await shot(b[0], b[1]), 6.78, 1.65, 6.05, 3.78, b[2]);
  }
  const s = slideOf('Дэлгэцийн зохиомж', 'Дэлгэцийн зохиомж', 'Бүх дэлгэц утсанд тохирч харагдана', 'Эхлээд утсанд зориулж зохиосон.');
  for (const [i, [file, cap]] of [['m-home', 'Нүүр'], ['m-list', 'Жагсаалт'], ['m-product', 'Барааны хуудас'], ['m-orders', 'Миний захиалга']].entries()) {
    picture(s, await phone(file), 1.0 + i * 3.0, 1.45, 2.42, 4.84, cap);
  }
}

// ================================================================ 1. title + rationale, goals, advantages
pres.addSection({ title: 'Танилцуулга' });
if (WIDE) { intro(); about(); }
else {
  const s = pres.addSlide({ masterName: 'TITLE_DARK', sectionTitle: 'Танилцуулга' });
  T(s, `${COURSE.code} ${COURSE.name}, бие даалтын ажил`, 0.5, 0.26, 12.3, 0.3, { color: SKY, fontSize: 14 });
  s.addText('Focus: олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем', { placeholder: 'title' });
  T(s, 'Гүйцэтгэсэн: Д. Отгон-Эрдэнэ      Шалгасан багш: Б.Батзолбоо      Лабораторийн цаг: 1-7 пар', 0.5, 1.4, 12.3, 0.3, { color: SOFT, fontSize: 14 });
  const cards = [
    ['Сэдвийн үндэслэл', bulletRuns(['Жижиг дэлгүүр барааг сошиал хуудсаар танилцуулж, захиалгыг чатаар авдаг', 'Бараа хайх, захиалгаа хянахад төвөгтэй', 'Урьдчилгаа төлбөр, үнэлгээнд хяналт дутмаг', 'Борлуулагч үлдэгдлээ гараар тооцдог', 'Өөрийн сайт бүтээхэд зардал, мэдлэг их шаардана'])],
    ['Зорилго, зорилтууд', [
      { text: 'Олон дэлгүүрээс нэг сагсаар захиалж, борлуулагч дэлгүүрээ өөрөө хөтлөх веб системийг бүтээх.', options: { breakLine: true, paraSpaceAfter: 10 } },
      ...['Бараа хайж, ангиллаар шүүж үзэх', 'Олон дэлгүүрийн барааг нэг сагсаар захиалах', 'Захиалгаа хянаж, хүлээн авч, үнэлэх', 'Борлуулагч дэлгүүр, барааг бие даан хөтлөх', 'Admin дэлгүүр, төлбөрийг шалгах', 'Дэлгүүр бүрээр үлдэгдэл, төлбөрийг тооцох'].map((t, i, a) => ({ text: t, options: { bullet: { type: 'number', indent: 16, numberStartAt: i + 1 }, breakLine: i < a.length - 1, paraSpaceAfter: 3 } })),
    ]],
    ['Онцлог, давуу тал', bulletRuns(['Олон дэлгүүр, нэг сагс, нэг захиалга', 'Бүртгэлгүй зочин бараа үзнэ', 'Admin-ы баталгаажуулсан дэлгүүр л харагдана', 'Зөвхөн хүлээн авсан хэрэглэгч үнэлнэ', 'Үлдэгдэл захиалахад хасагдаж, цуцлахад буцна', 'Монгол хаяг; 8 оронтой дугаараар нэвтэрнэ'])],
  ];
  cards.forEach(([head, body], i) => {
    const x = 0.5 + i * 4.19;
    rect(s, x, 2.05, 3.95, 4.95, { round: 0.12, line: null });
    badge(s, i + 1, x + 0.25, 2.27);
    T(s, head, x + 0.8, 2.27, 3.0, 0.42, { fontSize: 18, bold: true, color: NAVY, valign: 'middle' });
    T(s, body, x + 0.25, 2.9, 3.48, 3.95, { fontSize: 14 });
  });
  s.addNotes(timed('Сайн байна уу. Сэдэв: «Focus» олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем. Сэдвийг жижиг дэлгүүрүүд захиалгаа чат, утсаар авдаг асуудалд үндэслэн сонгосон. Зорилго нь олон дэлгүүрийн барааг нэг дороос захиалдаг, дэлгүүр бүр өөрийгөө хөтөлдөг системийг бүтээх.'));
}

// ================================================================ 2. existing systems
pres.addSection({ title: 'Шинжилгээ' });
{
  const s = slideOf('Шинжилгээ', 'Судалсан олон улсын болон монгол системүүд', 'Таван системээс авах санааг сонгож, дэлгэцийг цөөн сонголттой болгов',
    'Монголын гурван (Shoppy.mn, Zary.mn, Unegui.mn), олон улсын хоёр (AliExpress, Amazon) системийг судалсан. Zary болон AliExpress-ийн «хүлээн авснаа баталгаажуулах» санаа, Amazon-ы олон борлуулагчийг нэгтгэх загварыг авсан.');
  const head = ['Систем', 'Төрөл', 'Онцлох шийдэл', 'Focus-д авсан санаа'].map((t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } }));
  const rows = [
    ['Shoppy.mn', 'Дотоодын худалдааны платформ', 'Нэг товчтой ангилал, шүүлтүүр, борлуулагчийн холбоос', 'Ангиллын нэг товч, шүүлтүүр, «Дэлгүүр нээх» ил зам'],
    ['Zary.mn', 'Дэлгүүр, зарын платформ', 'Үнэгүй дэлгүүр; хүлээн авахад кодоор баталгаажуулах (2022)', 'Дэлгүүрээ өөрөө нээх, хүлээн авснаа баталгаажуулах'],
    ['Unegui.mn', 'Зарын сайт', 'Ангиллаар зар хайх; захиалгын урсгалгүй', 'Энгийн ангилал; захиалгыг эхнээс нь дуустал бүртгэх'],
    ['AliExpress', 'Хил дамнасан marketplace', 'Төлбөрийг түр барих, «Confirm received», хамгаалалтын хугацаа', 'Хүлээн авсны дараа үнэлэх («include»)'],
    ['Amazon', 'Олон улсын marketplace', 'Бие даасан борлуулагчид нэг платформд', 'Олон дэлгүүрийг нэг сагс, нэг захиалгад нэгтгэх'],
  ].map((r, i) => r.map((t, k) => ({ text: t, options: { bold: k === 0, fill: { color: i % 2 ? SOFT : WHITE } } })));
  s.addTable([head, ...rows], { x: 0.5, y: 1.42, w: 12.3, colW: [1.8, 2.7, 4.0, 3.8], rowH: [0.5, 0.88, 0.88, 0.88, 0.88, 0.88], fontSize: 15, color: INK, valign: 'middle', margin: 0.08, border: { type: 'solid', color: 'CBD5E1', pt: 0.75 } });
  T(s, 'Эх сурвалж: shoppy.mn, zary.mn, unegui.mn, ikon.mn/n/2k7b, shopify.com, aboutamazon.com', 0.5, 6.45, 12.3, 0.5, { fontSize: 10, color: MUTED });
}

if (WIDE) measure();

// ================================================================ 3. use case diagram
{
  const s = slideOf('Шинжилгээ', 'Хэрэгцээ шаардлага - Юз кейс диаграм', '4 оролцогч, 15 use case, 3 «include» хамаарал',
    'Дөрвөн оролцогч: Зочин, Хэрэглэгч, Борлуулагч, Admin. Хэрэглэгч нь Зочны бүх боломжийг удамшин авна. Бараа захиалахад хаяг оруулах, төлбөр сонгох заавал багтана; хүлээн авсныг баталгаажуулахад бараа үнэлэх «include» холбогдоно.');
  rect(s, 2.1, 1.36, 9.1, 5.66, { fill: SOFT, line: MUTED, round: 0.1 });
  T(s, 'Focus систем', 2.28, 1.43, 2.5, 0.24, { fontSize: 12, bold: true, color: NAVY });
  const actor = (cx, y, name, color) => {
    s.addShape(pres.ShapeType.ellipse, { x: cx - 0.14, y, w: 0.28, h: 0.28, fill: { color: WHITE }, line: { color, width: 1.5 } });
    const o = { color, width: 1.5 };
    line(s, cx, y + 0.28, cx, y + 0.64, o); line(s, cx - 0.24, y + 0.41, cx + 0.24, y + 0.41, o);
    line(s, cx, y + 0.64, cx - 0.2, y + 0.94, o); line(s, cx, y + 0.64, cx + 0.2, y + 0.94, o);
    T(s, name, cx - 0.75, y + 0.99, 1.5, 0.26, { fontSize: 13, bold: true, align: 'center', color });
  };
  actor(1.05, 1.85, 'Зочин', BLUE); actor(1.05, 4.4, 'Хэрэглэгч', BLUE);
  actor(12.2, 2.3, 'Борлуулагч', TEAL); actor(12.2, 5.2, 'Admin', SLATE);
  const uc = (no, text, x, y, w, color) => s.addText(`UC${no} · ${text}`, { shape: pres.ShapeType.ellipse, x, y, w, h: 0.47, fill: { color: WHITE }, line: { color, width: 1.25 }, fontSize: 11, color: INK, align: 'center', valign: 'middle', margin: 0 });
  const A = [['1', 'Бараа хайж үзэх', 1.95], ['2', 'Бүртгүүлэх', 2.62], ['3', 'Сагсанд бараа нэмж, хасах', 3.55], ['4', 'Бараа захиалах', 4.32], ['5', 'Захиалга цуцлах', 5.45], ['6', 'Хүлээн авсныг баталгаажуулах', 6.32]];
  A.forEach(([n, t, y], i) => { uc(n, t, 2.28, y, 2.65, BLUE); line(s, 1.32, i < 2 ? 2.3 : 4.85, 2.28, y + 0.235, { color: MUTED }); });
  [['4a', 'Хаяг оруулах', 4.0], ['4b', 'Төлбөр сонгох', 4.68], ['6a', 'Бараа үнэлэх', 6.32]].forEach(([n, t, y]) => uc(n, t, 5.55, y, 1.95, BLUE));
  [[4.93, 4.555, 5.55, 4.235], [4.93, 4.555, 5.55, 4.915], [4.93, 6.555, 5.55, 6.555]].forEach(([x1, y1, x2, y2]) => line(s, x1, y1, x2, y2, { dash: 'dash', end: 'arrow' }));
  [[4.88, 4.1], [4.88, 4.86], [4.9, 6.3]].forEach(([x, y]) => T(s, '«include»', x, y, 0.65, 0.2, { fontSize: 10, color: MUTED }));
  const B = [['7', 'Дэлгүүр нээж тохируулах', 1.45], ['8', 'Бараа нэмж, хасах, засах', 2.02], ['9', 'Үнэ шинэчлэх', 2.59], ['10', 'Бараа орлого авах', 3.16], ['14', 'Захиалга харах', 3.73]];
  B.forEach(([n, t, y]) => { uc(n, t, 7.72, y, 3.38, TEAL); line(s, 11.96, 2.75, 11.1, y + 0.235, { color: MUTED }); });
  const D = [['11', 'Дэлгүүр баталгаажуулж, хаах', 4.62], ['12', 'Ангилал нэмж, засах', 5.19], ['13', 'Борлуулалтын статистик харах', 5.76], ['15', 'Төлбөр баталгаажуулах', 6.33]];
  D.forEach(([n, t, y]) => { uc(n, t, 7.72, y, 3.38, SLATE); line(s, 11.96, 5.65, 11.1, y + 0.235, { color: MUTED }); });
  line(s, 1.05, 4.36, 1.05, 3.34, { color: INK });
  s.addShape(pres.ShapeType.triangle, { x: 0.94, y: 3.14, w: 0.22, h: 0.2, fill: { color: WHITE }, line: { color: INK, width: 1 } });
}

if (WIDE) useCases();

// ================================================================ 4-6. mock-ups
const shot = async (name, top = 0) => {
  const buf = await sharp(path.join(DOCS, 'report/img/screens', `${name}.jpg`)).extract({ left: 0, top, width: 1280, height: 800 }).jpeg({ quality: 86 }).toBuffer();
  return `image/jpeg;base64,${buf.toString('base64')}`;
};
const phone = async (name) => {
  const buf = await sharp(path.join(DOCS, 'report/img/screens', `${name}.jpg`)).resize(520, 1040).jpeg({ quality: 86 }).toBuffer();
  return `image/jpeg;base64,${buf.toString('base64')}`;
};
const picture = (s, data, x, y, w, h, caption, alt) => {
  s.addImage({ data, x, y, w, h, altText: alt || caption });
  rect(s, x, y, w, h, { fill: null, line: MUTED });
  T(s, caption, x, y + h + 0.05, w, 0.24, { fontSize: 11, color: SLATE, align: 'center' });
};
const chips = (s, items) => items.forEach((t, i) => node(s, t, 0.65 + i * 4.06, 6.35, 3.9, 0.52, { fill: SOFT, line: SOFT, size: 13, color: NAVY, bold: true }));

async function mockups() {
  pres.addSection({ title: 'Дэлгэцийн зохиомж' });
  const pages = [
    ['Дэлгэцийн зохиомж', 'Бараа хайж үзэх: зочин бүртгэлгүйгээр нүүр, жагсаалт, дэлгэрэнгүй хуудсыг үзнэ',
      [['01', 0, 'MOCK01: Нүүр хуудас (UC1)'], ['02', 0, 'MOCK02: Жагсаалт, шүүлтүүр (UC1)'], ['03', 0, 'MOCK03: Барааны дэлгэрэнгүй'], ['m-home', 'Утасны нүүр']],
      ['Нэг дэлгэц, нэг гол үйлдэл', 'Эхлээд утсанд зохиосон', 'Диаграмд байхгүй зүйлийг нуусан'],
      'Дэлгэцийн зохиомжийг UI дизайнаар гаргасан. Дэлгэц бүр нэг гол үйлдэлтэй.'],
    ['Дэлгэцийн зохиомж', 'Хаяг, төлбөрөө оруулж захиалах, хүлээн авах, үнэлэх',
      [['06', 0, 'MOCK06: Хаяг, төлбөр (UC4, 4a, 4b)'], ['07', 0, 'MOCK07: Миний захиалга (UC5, UC6)'], ['09', 510, 'MOCK09: Бараа үнэлэх (UC6a)'], ['m-order', 'Утасны захиалга']],
      ['Алдааг талбарын доор харуулна', 'Захиалгын төлөв шатлалаар', 'Үнэлгээ хүлээн авсны дараа'],
      'Захиалахад хаяг оруулах, төлбөрийн хэлбэр сонгох алхам заавал багтана («include»). Захиалга дэлгүүр бүрээр хуваагдаж, хүлээн авсныг баталгаажуулахад үнэлгээний хэсэг гарна.'],
    ['Дэлгэцийн зохиомж', 'Борлуулагч ба Admin: дэлгүүрийн самбар, барааны жагсаалт, платформын самбар',
      [['10', 0, 'MOCK10: Борлуулагчийн самбар'], ['11', 0, 'MOCK11: Барааны жагсаалт (UC8–10)'], ['14', 0, 'MOCK14: Admin-ы самбар (UC11, 13, 15)'], ['m-seller', 'Утасны самбар']],
      ['Зөвхөн өөрийн дэлгүүр', 'Үнэ, бараа орлого нэг дороос', 'Төлбөрийг нэг товчоор баталгаажуулна'],
      'Борлуулагч зөвхөн өөрийн дэлгүүрийн мэдээллийг харна. Admin дэлгүүр баталгаажуулах, төлбөр тулгах, статистик харах ажлыг нэг самбараас хийнэ.'],
  ];
  for (const [title, sub, shots, tags, notes] of pages) {
    const s = slideOf('Дэлгэцийн зохиомж', title, sub, notes);
    const [a, b, c, m] = shots;
    picture(s, await shot(a[0], a[1]), 0.65, 1.65, 6.6, 4.125, a[2]);
    picture(s, await shot(b[0], b[1]), 7.45, 1.65, 2.98, 1.8625, b[2]);
    picture(s, await shot(c[0], c[1]), 7.45, 3.9125, 2.98, 1.8625, c[2]);
    picture(s, await phone(m[0]), 10.63, 1.65, 2.06, 4.125, m[1]);
    chips(s, tags);
  }
}

// ================================================================ 7. ERD
async function erd() {
  const { ER } = await import('./diagrams/spec-er.mjs');
  const s = slideOf('Дэлгэцийн зохиомж', 'Объектын холбоосын диаграм - ERD', '15 хүснэгт, 21 гадаад түлхүүр, гол багануудыг үзүүлэв',
    'ERD-г дэлгэцийн зохиомжоос гаргасан: дэлгэц бүр дээр харуулж, бөглүүлж буй талбарыг объект, атрибут болгосон. Гол нь захиалга дэлгүүр бүрээр SubOrder болж хуваагддаг, барааны нэр, үнийг захиалгын мөрөнд хуулж хадгалдаг.');
  const INFO = {
    CUSTOMER: ['Хэрэглэгч', 'user_id FK\nутас, нэр, хаяг'], AUTH_USER: ['Нэвтрэлт', 'username, password\nis_staff (Admin)'],
    SELLER: ['Борлуулагч', 'user_id FK\nутас, нэр'], STORE: ['Дэлгүүр', 'seller_id FK\nнэр, төлөв, хүргэлт'],
    CART: ['Сагс', 'customer_id FK\nогноо'], CART_ITEM: ['Сагсны мөр', 'cart_id, product_id FK\nтоо'],
    PRODUCT: ['Бараа', 'store_id, category_id FK\nнэр, үнэ, үлдэгдэл, төлөв'], STOCK_RECEIPT: ['Орлого', 'product_id, store_id FK\nтоо, үлдэгдэл, огноо'],
    REVIEW: ['Үнэлгээ', 'product, customer, order FK\nод, сэтгэгдэл'], ORDER_ITEM: ['Захиалгын мөр', 'sub_order, product FK\nнэр, тоо, нэгж үнэ'],
    CATEGORY: ['Ангилал', 'parent_id FK\nнэр, эрэмбэ'], PAYMENT: ['Төлбөр', 'order_id FK\nхэлбэр, дүн, төлөв'],
    ORDER: ['Захиалга', 'customer_id FK\nдугаар, нийт дүн, төлөв'], SUB_ORDER: ['Дэд захиалга', 'order_id, store_id FK\nдүн, хүргэлт, төлөв'],
    DELIVERY: ['Хүргэлт', 'sub_order_id FK\nутас, хаяг, огноо'],
  };
  const COLOR = { account: DEEP, catalog: TEAL, order: BLUE, pay: SLATE };
  const tops = [170, 310, 450, 590], TW = 245, TH = 88, GAP = 55, X0 = 95;
  const g = { x: (c) => X0 + c * (TW + GAP), gap: (c) => X0 + c * (TW + GAP) + TW + GAP / 2, above: (r) => tops[r] - 22, L0: 42, L1: 68 };
  g.R = g.x(3) + TW + 28;
  const at = { 'PRODUCT.r.category_id': 0.75, 'PRODUCT.r.id': 0.26, 'STOCK_RECEIPT.l.product_id': 0.26, 'CUSTOMER.l.head': 0.2, 'CUSTOMER.l.id': 0.72 };
  const anchor = ([name, side, where]) => {
    const t = ER.er.tables[name], x = g.x(t.col), y = tops[t.row];
    if (side === 't' || side === 'b') return [x + TW * where, side === 't' ? y : y + TH];
    return [side === 'l' ? x : x + TW, y + TH * (at[`${name}.${side}.${where}`] ?? 0.5)];
  };
  const CARD = { one: '1', zone: '0..1', zmany: 'N', omany: '1..N' };
  const mark = (p, q, text) => {
    const [x, y] = [p[0] / 100, p[1] / 100], dx = q[0] - p[0], dy = q[1] - p[1];
    const w = 0.4;
    if (Math.abs(dx) > Math.abs(dy)) T(s, text, dx > 0 ? x + 0.03 : x - w - 0.02, y - 0.19, w, 0.17, { fontSize: 11, bold: true, color: NAVY, align: dx > 0 ? 'left' : 'right' });
    else T(s, text, x + 0.04, dy > 0 ? y + 0.01 : y - 0.18, w, 0.17, { fontSize: 11, bold: true, color: NAVY });
  };
  for (const e of ER.er.links) {
    const p = anchor(e.a), q = anchor(e.b);
    let pts;
    if (e.a[0] === 'CATEGORY' && e.b[0] === 'CATEGORY') pts = [p, [p[0], p[1] + 14], [q[0], p[1] + 14], q];
    else if (e.via) pts = [p, ...e.via(g, p, q), q];
    else if ('lr'.includes(e.a[1]) && Math.abs(p[1] - q[1]) >= 1) { const mx = e.mid ? e.mid(g) : (p[0] + q[0]) / 2; pts = [p, [mx, p[1]], [mx, q[1]], q]; } else pts = [p, q];
    poly(s, pts.map(([x, y]) => [x / 100, y / 100]), { color: MUTED, width: 1.25 });
    mark(pts[0], pts[1], CARD[e.ea]);
    mark(pts[pts.length - 1], pts[pts.length - 2], CARD[e.eb]);
  }
  for (const [name, t] of Object.entries(ER.er.tables)) {
    const x = g.x(t.col) / 100, y = tops[t.row] / 100, [mn, cols] = INFO[name], color = COLOR[t.domain];
    node(s, `${name} · ${mn}`, x, y, TW / 100, 0.32, { shape: pres.ShapeType.rect, fill: color, line: color, color: WHITE, bold: true, size: 11 });
    node(s, cols, x, y + 0.32, TW / 100, TH / 100 - 0.32, { shape: pres.ShapeType.rect, line: color, size: 11 });
  }
  [['Бүртгэл', DEEP], ['Дэлгүүр, бараа, үнэлгээ', TEAL], ['Сагс, захиалга', BLUE], ['Төлбөр, хүргэлт', SLATE]].forEach(([t, color], i) => {
    const x = [5.7, 6.85, 9.05, 10.55][i];
    rect(s, x, 7.16, 0.14, 0.14, { fill: color, line: color });
    T(s, t, x + 0.2, 7.12, 2, 0.24, { fontSize: 10, color: SLATE });
  });
}

// ================================================================ 8-9. activity
const lanes = (s, list) => list.forEach(([name, x, w], i) => {
  rect(s, x, 1.34, w, 5.72, { fill: i % 2 ? SOFT : WHITE, line: 'CBD5E1' });
  node(s, name, x, 1.34, w, 0.34, { shape: pres.ShapeType.rect, fill: NAVY, line: NAVY, color: WHITE, bold: true, size: 14 });
});
const act = (s, text, cx, cy, w, color = BLUE) => node(s, text, cx - w / 2, cy - 0.17, w, 0.34, { line: color, size: 13 });
const guard = (s, text, x, y, o = {}) => T(s, text, x, y, o.w || 1.3, 0.2, { fontSize: 12, color: NAVY, bold: true, align: o.align || 'left' });

function activityOrder() {
  pres.addSection({ title: 'Загварчлал' });
  const s = slideOf('Загварчлал', 'Үйл ажиллагааны диаграм - Activity', 'Бараа захиалах урсгал: UC3, UC4 (4a, 4b), UC15',
    'Хэрэглэгч сагслаж, хаягаа оруулаад, төлбөрийн хэлбэрээ сонгоно. Систем үлдэгдлийг шалгаад дэлгүүр бүрээр дэд захиалга үүсгэнэ. Дансаар бол хэрэглэгч шилжүүлснээ мэдэгдэж, Admin банкны хуулгатай тулгаж баталгаажуулна; мөнгө ороогүй бол цуцалж үлдэгдлийг буцаана.');
  lanes(s, [['Хэрэглэгч', 0.5, 4.0], ['Систем', 4.5, 4.55], ['Admin', 9.05, 3.78]]);
  const r = (i) => 1.93 + i * 0.488;
  const U = 2.5, S = 6.75, A = 10.94, end = { end: 'triangle' };
  dot(s, U, r(0));
  act(s, 'Сагсанд бараа нэмэх (UC3)', U, r(1), 3.4);
  act(s, 'Хаяг оруулах, төлбөр сонгох (4a, 4b)', U, r(2), 3.4);
  diamond(s, S, r(3)); guard(s, 'үлдэгдэл хүрэлцэх үү?', S + 0.25, r(3) - 0.09, { w: 2.4 });
  act(s, 'SubOrder үүсгэж, үлдэгдлийг хасах', S, r(4), 3.5);
  diamond(s, S, r(5));
  finalNode(s, 8.6, r(5)); guard(s, 'бэлнээр (COD)', S + 0.3, r(5) - 0.2);
  act(s, 'Мөнгө шилжүүлж, «Би шилжүүлсэн» дарах', U, r(6), 3.9);
  act(s, 'Банкны хуулгатай тулгах (UC15)', A, r(7), 3.3, SLATE);
  diamond(s, A, r(8));
  act(s, 'Захиалгыг PAID болгох', 5.6, r(9), 2.15);
  act(s, 'Цуцалж, үлдэгдэл буцаах', 7.9, r(9), 2.25);
  finalNode(s, 5.6, r(10)); finalNode(s, 7.9, r(10));
  line(s, U, r(0) + 0.1, U, r(1) - 0.17, end);
  line(s, U, r(1) + 0.17, U, r(2) - 0.17, end);
  poly(s, [[U + 1.7, r(2)], [S, r(2)], [S, r(3) - 0.17]], end);
  poly(s, [[S - 0.19, r(3)], [U, r(3)], [U, r(2) + 0.17]], end); guard(s, 'үгүй', S - 0.75, r(3) - 0.2);
  line(s, S, r(3) + 0.17, S, r(4) - 0.17, end); guard(s, 'тийм', S + 0.08, r(3) + 0.14, { w: 0.5 });
  line(s, S, r(4) + 0.17, S, r(5) - 0.17, end);
  line(s, S + 0.19, r(5), 8.49, r(5), end);
  poly(s, [[S - 0.19, r(5)], [U, r(5)], [U, r(6) - 0.17]], end); guard(s, 'дансаар', S - 1.05, r(5) - 0.2, { w: 0.8 });
  poly(s, [[U + 1.95, r(6)], [A, r(6)], [A, r(7) - 0.17]], end);
  line(s, A, r(7) + 0.17, A, r(8) - 0.17, end);
  poly(s, [[A - 0.19, r(8)], [5.6, r(8)], [5.6, r(9) - 0.17]], end); guard(s, 'мөнгө орсон', A - 1.45, r(8) - 0.2, { w: 1.2, align: 'right' });
  poly(s, [[A, r(8) + 0.17], [A, r(9)], [9.025, r(9)]], end); guard(s, 'ороогүй', A + 0.08, r(8) + 0.18, { w: 0.8 });
  line(s, 5.6, r(9) + 0.17, 5.6, r(10) - 0.11, end); line(s, 7.9, r(9) + 0.17, 7.9, r(10) - 0.11, end);
}

function activityShop() {
  const s = slideOf('Загварчлал', 'Үйл ажиллагааны диаграм - Activity', 'Дэлгүүрээс үнэлгээ хүртэл: UC7, UC11, UC8–UC10, UC4, UC14, UC6, UC6a',
    'Борлуулагч дэлгүүрээ нээхэд PENDING төлөвтэй байна. Admin баталгаажуулсны дараа бараа нь харагдана. Захиалга ирэхэд борлуулагч харж хүргэнэ, хэрэглэгч хүлээн авснаа баталгаажуулаад үнэлнэ.');
  lanes(s, [['Борлуулагч', 0.5, 3.08], ['Систем', 3.58, 3.08], ['Admin', 6.66, 3.08], ['Хэрэглэгч', 9.74, 3.09]]);
  const X = { s: 2.04, y: 5.12, a: 8.2, u: 11.28 }, COL = { s: TEAL, y: BLUE, a: SLATE, u: BLUE };
  const r = (i) => 1.93 + i * 0.458, W = 2.85;
  const steps = [
    ['s', 'Дэлгүүр нээх (UC7)'], ['a', 'Дэлгүүр баталгаажуулах (UC11)'], ['y', 'Дэлгүүр идэвхжинэ'],
    ['s', 'Бараа, үнэ, орлого (UC8–10)'], ['u', 'Бараа захиалах (UC4)'], ['y', 'Дэд захиалгыг дэлгүүрт илгээх'],
    ['s', 'Захиалга харж хүргэх (UC14)'], ['u', 'Бараагаа хүлээн авах (UC6)'], ['y', 'Дэд захиалга дуусна'], ['u', 'Бараа үнэлэх (UC6a)'],
  ];
  dot(s, X.s, r(0));
  steps.forEach(([lane, text], i) => act(s, text, X[lane], r(i + 1), W, COL[lane]));
  finalNode(s, X.u, r(11));
  const end = { end: 'triangle' };
  line(s, X.s, r(0) + 0.1, X.s, r(1) - 0.17, end);
  for (let i = 1; i < steps.length; i++) {
    const [from] = steps[i - 1], [to] = steps[i];
    const x1 = X[from], x2 = X[to], side = x2 > x1 ? W / 2 : -W / 2;
    if (from === to) line(s, x1, r(i) + 0.17, x2, r(i + 1) - 0.17, end);
    else poly(s, [[x1 + side, r(i)], [x2, r(i)], [x2, r(i + 1) - 0.17]], end);
  }
  line(s, X.u, r(10) + 0.17, X.u, r(11) - 0.11, end);
}

// ================================================================ 10. analysis classes
function classes() {
  const s = slideOf('Загварчлал', 'Шинжилгээний шатны класс диаграм', 'Boundary, Control, Entity классууд. 4a, 4b нь UC4-т багтана. Цэнхэр: Хэрэглэгч, ногоон: Борлуулагч, саарал: Admin',
    'Шинжилгээний шатанд Boundary (дэлгэц MOCK01–17), Control, Entity гэж ангилсан. 16 Control класс нь use case-үүдийн урсгалыг зохицуулна. Entity классууд нь ERD-ийн объектууд. Жишээлбэл CheckoutController хаяг авах, төлбөр сонгуулах, захиалга үүсгэхийг хариуцна.');
  const list = [
    ['CatalogController', 'UC1', ['showHome', 'listCategories', 'browseProducts', 'searchProducts', 'showProduct'], BLUE],
    ['RegisterController', 'UC2', ['showForm', 'register'], BLUE],
    ['CartController', 'UC3', ['showCart', 'addToCart', 'updateQuantity', 'removeFromCart'], BLUE],
    ['CheckoutController', 'UC4', ['showCheckout', 'enterAddress', 'choosePayment', 'placeOrder', 'showPayment', 'reportTransfer'], BLUE],
    ['CancelOrderController', 'UC5', ['showOrder', 'cancelOrder'], BLUE],
    ['ReceiptController', 'UC6', ['confirmReceived'], BLUE],
    ['ReviewController', 'UC6a', ['showReviewForm', 'rateProduct'], BLUE],
    ['ShopController', 'UC7', ['registerSeller', 'openStore', 'updateSettings', 'showDashboard'], TEAL],
    ['ProductController', 'UC8', ['listProducts', 'addProduct', 'editProduct', 'removeProduct'], TEAL],
    ['PriceController', 'UC9', ['setPrice'], TEAL],
    ['StockController', 'UC10', ['receiveStock', 'listReceipts'], TEAL],
    ['SellerOrderController', 'UC14', ['listOrders'], TEAL],
    ['StoreApprovalController', 'UC11', ['listStores', 'approveStore', 'closeStore'], SLATE],
    ['CategoryController', 'UC12', ['listCategories', 'saveCategory'], SLATE],
    ['StatisticsController', 'UC13', ['showDashboard', 'platformTotals', 'salesByDay', 'salesByCategory', 'salesByStore'], SLATE],
    ['PaymentController', 'UC15', ['listTransfers', 'confirmTransfer', 'cancelOrder'], SLATE],
  ];
  list.forEach(([name, uc, ops, color], i) => {
    const x = 0.5 + (i % 4) * 3.11, y = 1.34 + Math.floor(i / 4) * 1.35;
    node(s, `${name} · ${uc}`, x, y, 3.0, 0.34, { shape: pres.ShapeType.rect, fill: color, line: color, color: WHITE, bold: true, size: 12.5 });
    const rows = ops.length > 4 ? ops.reduce((a, o, k) => { if (k % 2) a[a.length - 1] += `  + ${o}()`; else a.push(`+ ${o}()`); return a; }, []) : ops.map((o) => `+ ${o}()`);
    s.addText(rows.map((t, k) => ({ text: t, options: { breakLine: k < rows.length - 1 } })), {
      shape: pres.ShapeType.rect, x, y: y + 0.34, w: 3.0, h: 0.93, fill: { color: WHITE }, line: { color, width: 1 },
      fontSize: ops.length > 4 ? 11 : 12.5, color: INK, align: 'left', valign: 'middle', margin: [6, 4, 1, 1],
    });
  });
  node(s, '«entity»  Customer · Seller · Store · Category · Product · StockReceipt · Cart · CartItem · Order · SubOrder · OrderItem · Payment · Delivery · Review', 0.5, 6.72, 12.33, 0.34, { fill: SOFT, line: MUTED, size: 12, color: NAVY, bold: true });
}

// ================================================================ 11-13. sequence
function sequence(s, parts, msgs, frames = []) {
  const slot = 12.33 / parts.length, X = {};
  parts.forEach(([key, stereo, name], i) => {
    const cx = 0.5 + slot * i + slot / 2;
    X[key] = cx;
    line(s, cx, 1.86, cx, 7.02, { color: MUTED, dash: 'dash', width: 0.75 });
    const color = stereo === 'actor' ? NAVY : stereo === 'control' ? BLUE : stereo === 'entity' ? TEAL : SLATE;
    s.addText([{ text: `«${stereo}»`, options: { fontSize: 11.5, breakLine: true } }, { text: name, options: { fontSize: 13, bold: true } }], {
      shape: pres.ShapeType.rect, x: cx - 0.98, y: 1.34, w: 1.96, h: 0.54, fill: { color: stereo === 'actor' ? SOFT : WHITE }, line: { color, width: 1.25 }, color: INK, align: 'center', valign: 'middle', margin: 1,
    });
  });
  const bumps = [...new Set(frames.flatMap((f) => (f.split === undefined ? [f.from] : [f.from, f.split])))], EXTRA = 0.17;
  const pitch = Math.min(0.46, (4.72 - EXTRA * bumps.length) / Math.max(msgs.length - 1, 1));
  const Y = (i) => 2.26 + i * pitch + EXTRA * bumps.filter((b) => b <= i).length;
  for (const f of frames) {
    const x1 = X[f.keys[0]] - (f.pad ?? 0.55), x2 = X[f.keys[1]] + (f.pad ?? 0.55);
    const y1 = Y(f.from) - 0.42, y2 = Y(f.to) + 0.07;
    rect(s, x1, y1, x2 - x1, y2 - y1, { fill: null, line: NAVY, lw: 0.75 });
    T(s, f.label, x1 + 0.05, y1 + 0.015, 3.2, 0.18, { fontSize: 11, bold: true, color: NAVY });
    if (f.split !== undefined) {
      const y = Y(f.split) - 0.42;
      line(s, x1, y, x2, y, { color: NAVY, dash: 'dash', width: 0.75 });
      T(s, f.other, x1 + 0.05, y + 0.015, 3.2, 0.18, { fontSize: 11, bold: true, color: NAVY });
    }
  }
  msgs.forEach(([from, to, text, kind], i) => {
    const y = Y(i);
    if (from === to) {
      poly(s, [[X[from], y - 0.14], [X[from] + 0.3, y - 0.14], [X[from] + 0.3, y], [X[from], y]], { end: 'triangle', color: INK });
      T(s, text, X[from] + 0.38, y - 0.18, 2.8, 0.22, { fontSize: 12.5 });
      return;
    }
    const back = kind === 'r';
    line(s, X[from], y, X[to], y, { color: back ? MUTED : INK, dash: back ? 'dash' : 'solid', end: back ? 'arrow' : 'triangle' });
    const mid = (X[from] + X[to]) / 2, w = Math.max(Math.abs(X[to] - X[from]) - 0.08, 3.0);
    T(s, text, mid - w / 2, y - 0.21, w, 0.19, { fontSize: 12.5, align: 'center', color: back ? SLATE : INK });
  });
  return { X, Y };
}

function sequences() {
  let s = slideOf('Загварчлал', 'Шинжилгээний шатны дарааллын диаграм', 'Бараа захиалах: UC4. Хаяг (4a), төлбөр (4b) багтана',
    'Захиалах дэлгэцээс CheckoutController руу placeOrder() дуудна. Контроллер бараа бүрийн үлдэгдлийг шалгаж, хүрэлцэхгүй бол бүх өөрчлөлтийг буцаана. Хүрэлцвэл Order, дэлгүүр бүрээр SubOrder үүсгэнэ.');
  sequence(s, [['c', 'actor', 'Хэрэглэгч'], ['d', 'boundary', 'Захиалах дэлгэц'], ['h', 'control', 'CheckoutController'], ['p', 'entity', 'Product'], ['o', 'entity', 'Order'], ['so', 'entity', 'SubOrder']], [
    ['c', 'd', '«Захиалах»'], ['d', 'h', 'showCheckout()'], ['c', 'd', 'утас, хаяг, төлбөр'], ['d', 'h', 'placeOrder()'],
    ['h', 'p', 'takeStock(qty)'], ['h', 'd', 'алдаа: үлдэгдэл хүрэлцэхгүй', 'r'], ['h', 'o', 'place()'], ['o', 'so', 'create(items, delivery)'],
    ['h', 'd', 'захиалгын дугаар', 'r'], ['d', 'c', 'данс, дүн эсвэл COD', 'r'],
  ], [
    { from: 4, to: 4, keys: ['h', 'p'], label: 'loop [сагсны бараа бүр]' },
    { from: 5, to: 8, keys: ['d', 'so'], label: 'alt [үлдэгдэл хүрэлцэхгүй]', split: 6, other: '[хүрэлцэнэ]', pad: 0.8 },
    { from: 7, to: 7, keys: ['o', 'so'], label: 'loop [дэлгүүр бүр]' },
  ]);

  s = slideOf('Загварчлал', 'Шинжилгээний шатны дарааллын диаграм', 'Төлбөр баталгаажуулах: UC15. Мөнгө орсон ба ороогүй хоёр салаа, тус бүр бүгд хамт биелнэ',
    'Admin хэрэглэгчийн мэдэгдсэн шилжүүлгийг банкны хуулгатай тулгана. Мөнгө орсон бол Order, Payment PAID болж, зарагдсан тоо нэмэгдэнэ. Ороогүй бол захиалгыг цуцалж, үлдэгдлийг буцаана.');
  sequence(s, [['a', 'actor', 'Admin'], ['d', 'boundary', 'Admin-ы самбар'], ['h', 'control', 'PaymentController'], ['pay', 'entity', 'Payment'], ['o', 'entity', 'Order'], ['p', 'entity', 'Product']], [
    ['a', 'd', 'самбар нээх'], ['d', 'h', 'listTransfers()'], ['h', 'pay', 'filter(PENDING)'], ['h', 'd', 'дугаар, дүн, утас', 'r'], ['a', 'a', 'банкны хуулгатай тулгах'],
    ['d', 'h', 'confirmTransfer(order)'], ['h', 'o', 'markPaid()'], ['h', 'pay', 'төлбөрийн төлөв: төлөгдсөн, огноо'], ['h', 'p', 'зарагдсан тоо нэмэх'],
    ['d', 'h', 'cancelOrder(order)'], ['h', 'p', 'returnStock(qty)'], ['h', 'o', 'cancel()'], ['h', 'd', 'шинэ төлөв', 'r'],
  ], [{ from: 5, to: 11, keys: ['d', 'p'], label: 'alt [мөнгө орсон]', split: 9, other: '[мөнгө ороогүй]', pad: 0.8 }]);

  s = slideOf('Загварчлал', 'Шинжилгээний шатны дарааллын диаграм', 'Үнэ шинэчлэх, орлого авах: UC9, UC10. Борлуулагчийн урсгал',
    'Үнэ буруу бол хүлээн авахгүй; зөв бол шинэ үнэ зөвхөн шинэ захиалгад үйлчилнэ. Орлого авахад үлдэгдэл нэмэх, орлогын бичлэг үүсгэх хоёр бүгд хамт биелнэ.');
  const q = sequence(s, [['s', 'actor', 'Борлуулагч'], ['d', 'boundary', 'Барааны жагсаалт'], ['pc', 'control', 'PriceController'], ['sc', 'control', 'StockController'], ['p', 'entity', 'Product'], ['r', 'entity', 'StockReceipt']], [
    ['s', 'd', 'шинэ үнэ бичих'], ['d', 'pc', 'setPrice(product, price)'], ['pc', 'd', 'алдааны мэдэгдэл', 'r'], ['pc', 'p', 'setPrice(price)'], ['pc', 'd', 'шинэ үнэ', 'r'],
    ['s', 'd', 'орсон тоо, тэмдэглэл'], ['d', 'sc', 'receiveStock(product, qty, note)'], ['sc', 'p', 'үлдэгдэл нэмэгдэнэ'], ['sc', 'r', 'create(qty, stock_after)'], ['sc', 'd', 'шинэ үлдэгдэл', 'r'],
    ['d', 'sc', 'listReceipts()'], ['sc', 'd', 'орлогын түүх', 'r'],
  ], [
    { from: 2, to: 4, keys: ['d', 'p'], label: 'alt [үнэ буруу]', split: 3, other: '[зөв үнэ]', pad: 0.8 },
    { from: 7, to: 8, keys: ['sc', 'r'], label: 'critical [бүгд хамт биелнэ]' },
  ]);
  T(s, 'UC9', q.X.s - 0.74, q.Y(0) - 0.11, 0.62, 0.22, { fontSize: 13, bold: true, color: TEAL, align: 'right' });
  T(s, 'UC10', q.X.s - 0.74, q.Y(5) - 0.11, 0.62, 0.22, { fontSize: 13, bold: true, color: TEAL, align: 'right' });
}

// ================================================================ 14. state machines
function states() {
  const s = slideOf('Загварчлал', 'Төлөвийн диаграм', 'Хэд хэдэн use case-ээр төлөв нь өөрчлөгддөг дөрвөн объект',
    'Захиалгын төлбөрийн төлөв дансаар бол PENDING-ээс, бэлнээр бол COD-оос эхэлнэ. Дэд захиалга дэлгүүр тус бүрд тусдаа. Дэлгүүр баталгаажих хүртэл харагдахгүй. Захиалгад орсон барааг устгахгүй, нуудаг.');
  const state = (name, x, y, w, note, h = 0.5) => s.addText([{ text: name, options: { bold: true, fontSize: 13.5, breakLine: !!note } }, ...(note ? [{ text: note, options: { fontSize: 11 } }] : [])], {
    shape: pres.ShapeType.roundRect, rectRadius: 0.09, x, y, w, h, fill: { color: WHITE }, line: { color: BLUE, width: 1.25 }, color: INK, align: 'center', valign: 'middle', margin: 1,
  });
  const lab = (text, x, y, w, align = 'center') => T(s, text, x, y - 0.02, w, 0.19, { fontSize: 11, color: NAVY, align });
  const panel = (title, x, y) => { rect(s, x, y, 6.1, 2.79, { fill: SOFT, line: 'CBD5E1', round: 0.08 }); T(s, title, x + 0.15, y + 0.1, 4, 0.24, { fontSize: 14, bold: true, color: NAVY }); };
  const end = { end: 'triangle' };
  // Захиалгын төлбөрийн төлөв (ORDER)
  let x = 0.5, y = 1.34;
  panel('Захиалгын төлбөрийн төлөв (ORDER)', x, y);
  state('PENDING', x + 0.12, y + 0.56, 1.65, 'хүлээгдэж буй');
  state('COD', x + 4.33, y + 0.56, 1.65, 'бэлнээр');
  state('PENDING', x + 0.12, y + 1.78, 1.65, 'мэдэгдсэн');
  state('FAILED', x + 2.22, y + 1.78, 1.65, 'үлдэгдэл буцсан');
  state('PAID', x + 4.33, y + 1.78, 1.65, 'борлуулалт бичсэн');
  dot(s, x + 3.05, y + 0.7, 0.18);
  line(s, x + 2.96, y + 0.7, x + 1.77, y + 0.7, end); lab('дансаар', x + 1.9, y + 0.5, 0.9);
  line(s, x + 3.14, y + 0.7, x + 4.33, y + 0.7, end); lab('бэлнээр', x + 3.3, y + 0.5, 0.9);
  line(s, x + 0.94, y + 1.06, x + 0.94, y + 1.78, end); lab('reportTransfer()', x + 1.0, y + 1.34, 1.35, 'left');
  line(s, x + 5.15, y + 1.06, x + 5.15, y + 1.78, end); lab('хүлээн авсан', x + 3.8, y + 1.34, 1.27, 'right');
  poly(s, [[x + 1.77, y + 0.96], [x + 2.45, y + 0.96], [x + 2.45, y + 1.78]], end);
  poly(s, [[x + 4.33, y + 0.96], [x + 3.65, y + 0.96], [x + 3.65, y + 1.78]], end);
  lab('cancelOrder()', x + 2.48, y + 1.34, 1.14);
  line(s, x + 1.77, y + 2.03, x + 2.22, y + 2.03, end);
  poly(s, [[x + 0.94, y + 2.28], [x + 0.94, y + 2.5], [x + 5.15, y + 2.5], [x + 5.15, y + 2.28]], end); lab('confirmTransfer()', x + 2.2, y + 2.53, 1.7);
  // Дэд захиалгын төлөв (SUB_ORDER)
  x = 6.73;
  panel('Дэд захиалгын төлөв (SUB_ORDER)', x, y);
  dot(s, x + 0.3, y + 1.42, 0.18);
  state('PENDING', x + 0.75, y + 1.17, 1.6, 'дэлгүүрт ирсэн');
  state('COMPLETED', x + 4.1, y + 0.6, 1.5, 'хүлээн авсан огноо');
  state('CANCELLED', x + 4.1, y + 1.85, 1.5, 'үлдэгдэл буцсан');
  finalNode(s, x + 5.88, y + 0.85, 0.2); finalNode(s, x + 5.88, y + 2.1, 0.2);
  line(s, x + 0.39, y + 1.42, x + 0.75, y + 1.42, end);
  poly(s, [[x + 2.35, y + 1.3], [x + 2.6, y + 1.3], [x + 2.6, y + 0.85], [x + 4.1, y + 0.85]], end); lab('confirmReceived()', x + 2.65, y + 0.65, 1.4);
  poly(s, [[x + 2.35, y + 1.55], [x + 2.6, y + 1.55], [x + 2.6, y + 2.1], [x + 4.1, y + 2.1]], end); lab('cancelOrder()', x + 2.65, y + 1.9, 1.4);
  line(s, x + 5.6, y + 0.85, x + 5.78, y + 0.85, end); line(s, x + 5.6, y + 2.1, x + 5.78, y + 2.1, end);
  // Дэлгүүрийн төлөв (STORE)
  x = 0.5; y = 4.26;
  panel('Дэлгүүрийн төлөв (STORE)', x, y);
  dot(s, x + 0.22, y + 1.2, 0.18);
  state('PENDING', x + 0.45, y + 0.95, 1.15, 'харагдахгүй');
  state('ACTIVE', x + 2.8, y + 0.95, 1.15, 'зарна');
  state('BLOCKED', x + 5.0, y + 0.95, 1.05, 'нуугдана');
  line(s, x + 0.31, y + 1.2, x + 0.45, y + 1.2, end);
  line(s, x + 1.6, y + 1.2, x + 2.8, y + 1.2, end); lab('approveStore()', x + 1.6, y + 0.98, 1.2);
  line(s, x + 3.95, y + 1.2, x + 5.0, y + 1.2, end); lab('closeStore()', x + 3.95, y + 0.98, 1.05);
  poly(s, [[x + 1.02, y + 1.45], [x + 1.02, y + 2.0], [x + 5.52, y + 2.0], [x + 5.52, y + 1.45]], end); lab('closeStore()  [татгалзсан]', x + 2.0, y + 2.05, 2.5);
  // Барааны төлөв (PRODUCT)
  x = 6.73;
  panel('Барааны төлөв (PRODUCT)', x, y);
  dot(s, x + 0.3, y + 1.1, 0.18);
  state('ACTIVE', x + 0.7, y + 0.75, 1.55, 'харагдана', 0.7);
  state('HIDDEN', x + 4.35, y + 0.75, 1.55, 'түүхэд үлдэнэ', 0.7);
  finalNode(s, x + 1.47, y + 2.3, 0.2);
  line(s, x + 0.39, y + 1.1, x + 0.7, y + 1.1, end);
  line(s, x + 2.25, y + 0.92, x + 4.35, y + 0.92, end); lab('нуух [захиалгад орсон]', x + 2.3, y + 0.7, 2.0);
  line(s, x + 4.35, y + 1.3, x + 2.25, y + 1.3, end); lab('дахин харуулах', x + 2.3, y + 1.34, 2.0);
  line(s, x + 1.47, y + 1.45, x + 1.47, y + 2.2, end); lab('removeProduct() [захиалгад ороогүй]', x + 1.57, y + 1.85, 3.5, 'left');
}

// ================================================================ 15. activity with objects
function objects() {
  const s = slideOf('Загварчлал', 'Үйл ажиллагааны объект бүхий диаграм', 'Захиалга үүсэхээс үнэлгээ хүртэл объектын төлөв хэрхэн өөрчлөгдөхийг харуулав',
    'Үйлдэл бүр ямар объект үүсгэж, ямар төлөвт шилжүүлэхийг харуулав. Тэгш өнцөгт нь «объект : Класс [төлөв]», бөөрөнхий нь Control классын үйлдэл.');
  const action = (cls, op, x, y, w, color) => s.addText([{ text: `${cls}.`, options: { fontSize: 10, breakLine: true } }, { text: `${op}()`, options: { fontSize: 11.5, bold: true } }], {
    shape: pres.ShapeType.roundRect, rectRadius: 0.14, x, y: y - 0.42, w, h: 0.84, fill: { color, transparency: 88 }, line: { color, width: 1.5 }, color: INK, align: 'center', valign: 'middle', margin: 1,
  });
  const obj = (name, st, x, y, w) => s.addText([{ text: name, options: { fontSize: 11, bold: true, underline: { style: 'sng' }, breakLine: true } }, { text: `[${st}]`, options: { fontSize: 10 } }], {
    shape: pres.ShapeType.rect, x, y: y - 0.37, w, h: 0.74, fill: { color: WHITE }, line: { color: INK, width: 1 }, color: INK, align: 'center', valign: 'middle', margin: 1,
  });
  const end = { end: 'triangle' };
  const top = 2.45, bottom = 4.85;
  const row1 = [['a', 'CartController', 'addToCart', BLUE], ['o', 'cart : Cart', 'бараатай'], ['a', 'CheckoutController', 'placeOrder', BLUE], ['o', 'order : Order', 'PENDING'], ['a', 'CheckoutController', 'reportTransfer', BLUE], ['o', 'payment : Payment', 'мэдэгдсэн']];
  dot(s, 0.62, top, 0.24);
  let x = 0.72;
  row1.forEach(([kind, a, b, color]) => {
    const w = kind === 'a' ? 1.75 : 1.45, gap = 0.41;
    line(s, x, top, x + gap, top, end);
    x += gap;
    if (kind === 'a') action(a, b, x, top, w, color); else obj(a, b, x, top, w);
    x += w;
  });
  const lastX = x - 1.45 / 2;
  const row2 = [['a', 'PaymentController', 'confirmTransfer', SLATE], ['o', 'order : Order', 'PAID'], ['a', 'SellerOrderController', 'listOrders', TEAL], ['a', 'ReceiptController', 'confirmReceived', BLUE], ['o', 'subOrder : SubOrder', 'COMPLETED'], ['a', 'ReviewController', 'rateProduct', BLUE], ['o', 'review : Review', 'хадгалагдсан']];
  const firstW = 1.66;
  let right = lastX + firstW / 2 - 0.03;
  line(s, lastX, top + 0.37, lastX, bottom - 0.42, end);
  row2.forEach(([kind, a, b, color], i) => {
    const w = kind === 'a' ? firstW : 1.28, left = right - w;
    if (i) line(s, right + 0.19, bottom, right, bottom, end);
    if (kind === 'a') action(a, b, left, bottom, w, color); else obj(a, b, left, bottom, w);
    right = left - 0.19;
  });
  line(s, right + 0.19, bottom, 0.74, bottom, end);
  finalNode(s, 0.62, bottom, 0.26);
  [['Хэрэглэгч', BLUE], ['Admin', SLATE], ['Борлуулагч', TEAL]].forEach(([t, color], i) => {
    const lx = 0.5 + i * 1.7;
    rect(s, lx, 6.02, 0.26, 0.18, { fill: color, line: color, round: 0.04 });
    T(s, t, lx + 0.34, 6.0, 1.2, 0.24, { fontSize: 12 });
  });
  T(s, 'Бэлнээр (COD) төлөх бол reportTransfer(), confirmTransfer() алхмыг алгасаж, захиалга шууд дэлгүүрт харагдана. Цуцлах салаанд Order FAILED, SubOrder CANCELLED болж үлдэгдэл буцсан.', 0.5, 6.45, 12.3, 0.45, { fontSize: 13, color: SLATE });
}

// ================================================================ 16. conclusion
function conclusion() {
  pres.addSection({ title: 'Дүгнэлт' });
  const s = pres.addSlide({ masterName: 'TITLE_DARK', sectionTitle: 'Дүгнэлт' });
  s.addText('Дүгнэлт', { placeholder: 'title' });
  const column = (head, items, x) => {
    T(s, head, x, 1.75, 5.9, 0.4, { fontSize: 20, bold: true, color: WHITE });
    T(s, bulletRuns(items, { gap: 12 }), x, 2.35, 5.9, 3.9, { fontSize: 16, color: WHITE });
  };
  column('Хийсэн ажил', ['4 оролцогч, 15 use case, 3 «include» тодорхойлсон', '17 дэлгэцийн зохиомж гаргасан', 'ERD, 6 activity, класс, 17 дарааллын диаграм', '4 төлөвийн, 3 объект бүхий activity диаграм', 'Олон дэлгүүрийн захиалгыг нэг сагсанд нэгтгэсэн', 'Дэлгүүр бүрийн дэд захиалгыг тусад нь тооцсон'], 0.5);
  column('Цаашдын ажил', ['Банкны шилжүүлгийг автоматаар тулгах төлбөрийн систем холбох', 'Буцаалт, маргааны use case, мэдэгдэл нэмэх', 'Утасны аппликейшн болгох'], 6.93);
  T(s, 'Анхаарал тавьсанд баярлалаа. Асуулт байна уу?', 0.5, 6.65, 12.33, 0.4, { fontSize: 20, bold: true, color: WHITE, align: 'center' });
  s.addNotes(timed('Дүгнэвэл: 15 use case, 3 include-ийг дэлгэцийн зохиомж, ERD болон бүх шинжилгээний диаграмаар дүрсэлсэн. Цаашид бодит төлбөрийн систем холбох, буцаалтын урсгал нэмэх, утасны апп болгохоор төлөвлөж байна.'));
}

(async () => {
  if (WIDE) await wideMockups(); else await mockups();
  await erd();
  if (WIDE) relations();
  activityOrder();
  activityShop();
  classes();
  if (WIDE) bce();
  sequences();
  if (WIDE) receiveSequence();
  states();
  objects();
  conclusion();
  await pres.writeFile({ fileName: OUT });
  if (process.env.PPTX_SKILL) {
    const { applyTheme } = require(path.join(process.env.PPTX_SKILL, 'scripts', 'apply_theme.js'));
    await applyTheme(OUT, THEME);
  }
  console.log('written', path.relative(path.join(DOCS, '..'), OUT), (fs.statSync(OUT).size / 1e6).toFixed(2), 'MB');
})();
