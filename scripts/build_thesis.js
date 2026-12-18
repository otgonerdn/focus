// Бие даалтын ажлын тайлан (F.CSM317), дипломын ажлын бүтэц, чанараар. Ажиллуулах:
//   .venv/bin/python scripts/thesis_data.py                      # өгөгдлийн сангийн хүснэгтүүд
//   NODE_PATH=<docx суусан node_modules> node scripts/build_thesis.js
//   node scripts/thesis_pages.mjs && node scripts/build_thesis.js   # гарчгийн хуудасны дугаарыг бөглөнө
// Гаралт: docs/report/focus-diplom-tailan.docx
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  AlignmentType, HeadingLevel, LevelFormat, Footer, PageNumber, Bookmark, TableOfContents, InternalHyperlink,
  TabStopType, LeaderType, Tab, PageOrientation, NumberFormat, VerticalAlign,
} = require('docx');
const C = require('./thesis_content');

const ROOT = path.join(__dirname, '..');
const DOCS = path.join(ROOT, 'docs');
const REPORT = path.join(DOCS, 'report');
// COURSE=csa350 гэвэл Програм хангамжийн инженерчлэлийн төслийн нүүртэй, тусдаа файл гарна.
const COURSE = process.env.COURSE === 'csa350'
  ? { code: 'F.CSA350', name: 'Програм хангамжийн инженерчлэлийн төсөл', file: 'focus-tailan-F.CSA350.docx' }
  : { code: 'F.CSM317', name: 'Мобайл програмчлал', file: 'focus-diplom-tailan.docx' };
const OUT = path.join(REPORT, COURSE.file);
const PAGES_FILE = path.join(REPORT, 'thesis/pages.json');
const PAGES = fs.existsSync(PAGES_FILE) ? JSON.parse(fs.readFileSync(PAGES_FILE, 'utf8')) : {};
const TABLES = JSON.parse(fs.readFileSync(path.join(REPORT, 'thesis/tables.json'), 'utf8'));
const METRICS = JSON.parse(fs.readFileSync(path.join(REPORT, 'thesis/metrics.json'), 'utf8'));

const FONT = 'Times New Roman';
const MONO = 'Courier New';
const PX_PER_CM = 37.795;
const PORTRAIT_W = 9071, LAND_W = 14570; // DXA-аар бичвэрийн өргөн

// ------------------------------------------------------------------ inline markup: **bold**, `code`
const md = (text, o = {}) => String(text).split(/(\*\*[^*]+\*\*|`[^`]+`)/).filter(Boolean).map((part) => {
  if (part.startsWith('**')) return new TextRun({ text: part.slice(2, -2), font: FONT, size: 24, ...o, bold: true });
  if (part.startsWith('`')) return new TextRun({ text: part.slice(1, -1), font: MONO, ...o, size: (o.size || 24) - 3 });
  return new TextRun({ text: part, font: FONT, size: 24, ...o });
});

// ------------------------------------------------------------------ sections (portrait / landscape)
const sections = [];
let cur = [], curLand = false;
const flush = () => { if (cur.length) sections.push({ land: curLand, children: cur }); cur = []; };
const orient = (land) => { if (land !== curLand) { flush(); curLand = land; } };
const add = (...els) => { cur.push(...els.flat()); };

// ------------------------------------------------------------------ headings, captions
const headings = [], figures = [], tableList = [];
const heading = (level, text, land = false, newPage = false) => {
  orient(land);
  const id = `h${headings.length + 1}`;
  headings.push({ id, level, title: text });
  add(new Paragraph({
    heading: [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][level - 1],
    pageBreakBefore: (level === 1 || newPage) && cur.length > 0,
    keepNext: true,
    children: [new Bookmark({ id, children: [new TextRun(text)] })],
  }));
};
const H1 = (t, land) => heading(1, t, land);
const H2 = (t, land, newPage) => heading(2, t, land, newPage);
const H3 = (t, land) => heading(3, t, land);
const sub = (text) => add(new Paragraph({ keepNext: true, spacing: { before: 160, after: 80 }, children: [new TextRun({ text, font: FONT, size: 24, bold: true })] }));

const P = (text, o = {}) => add(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 80 }, indent: { firstLine: 567 }, children: md(text), ...o }));
const PN = (text, o = {}) => P(text, { indent: { firstLine: 0 }, ...o });
const bullets = (items) => items.forEach((t) => add(new Paragraph({ numbering: { reference: 'bul', level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: 336, after: 40 }, children: md(t) })));
let numberedRefs = 0;
const numbered = (items) => {
  const reference = `num${++numberedRefs}`;
  items.forEach((t) => add(new Paragraph({ numbering: { reference, level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: 336, after: 40 }, children: md(t) })));
};

// ------------------------------------------------------------------ images
const imageSize = (b) => {
  if (b[0] === 0x89) return [b.readUInt32BE(16), b.readUInt32BE(20)];           // PNG
  for (let i = 2; i < b.length;) {                                             // JPEG: SOF маркерыг хайна
    const m = b[i + 1], len = b.readUInt16BE(i + 2);
    if (m >= 0xc0 && m <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    i += 2 + len;
  }
  throw new Error('unknown image');
};
const image = (file, maxW, maxH, alt) => {
  const abs = path.join(DOCS, file);
  const data = fs.readFileSync(abs);
  const [w, h] = imageSize(data);
  const k = Math.min((maxW * PX_PER_CM) / w, (maxH * PX_PER_CM) / h);
  return new ImageRun({ type: file.endsWith('.png') ? 'png' : 'jpg', data, transformation: { width: Math.round(w * k), height: Math.round(h * k) },
    altText: { title: alt, description: alt, name: path.basename(file) } });
};
const captionLine = (list, prefix, text, o) => {
  const n = list.length + 1, id = `${o.key}${n}`;
  list.push({ id, title: `${prefix} ${n}. ${text}` });
  return new Paragraph({ alignment: o.align, keepNext: o.keepNext, spacing: { before: o.before, after: o.after },
    children: [new Bookmark({ id, children: [new TextRun({ text: `${prefix} ${n}. ${text}`, font: FONT, size: 24 })] })] });
};
const figCaption = (text) => captionLine(figures, 'Зураг', text, { key: 'fig', align: AlignmentType.CENTER, before: 40, after: 200 });
const picture = (run) => new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 }, children: [run] });
const figure = (file, text, o = {}) => {
  const [w, h] = curLand ? [o.w ?? 25.5, o.h ?? 14.8] : [o.w ?? 16, o.h ?? 21.5];
  add(picture(image(file, w, h, text)), figCaption(text));
};
const land = (file, text, o) => { orient(true); figure(file, text, o); };

const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const noBorders = { top: none, bottom: none, left: none, right: none };
// зэрэгцээ зургууд: [файл, жижиг тайлбар]
const gallery = (items, perRow, maxH, text) => {
  const total = curLand ? LAND_W : PORTRAIT_W;
  const colW = Math.floor(total / perRow);
  const widthCm = (colW / 567) - 0.35;
  const rows = [];
  for (let i = 0; i < items.length; i += perRow) {
    const part = items.slice(i, i + perRow);
    while (part.length < perRow) part.push(null);
    rows.push(new TableRow({ cantSplit: true, children: part.map((it) => new TableCell({
      borders: noBorders, width: { size: colW, type: WidthType.DXA }, verticalAlign: VerticalAlign.TOP,
      margins: { top: 60, bottom: 60, left: 80, right: 80 },
      children: it ? [
        new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 40 }, children: [image(it[0], widthCm, maxH, it[1])] }),
        new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 60 }, children: [new TextRun({ text: it[1], font: FONT, size: 20 })] }),
      ] : [new Paragraph({ children: [] })],
    })) }));
  }
  add(new Table({ width: { size: colW * perRow, type: WidthType.DXA }, columnWidths: Array(perRow).fill(colW), rows }), figCaption(text));
};

// ------------------------------------------------------------------ tables
const border = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const borders = { top: border, bottom: border, left: border, right: border };
const cell = (text, w, o = {}) => new TableCell({
  borders, width: { size: w, type: WidthType.DXA }, margins: { top: 40, bottom: 40, left: 90, right: 90 },
  children: String(text).split('\n').map((l) => new Paragraph({ alignment: o.center ? AlignmentType.CENTER : AlignmentType.LEFT, spacing: { after: 20 }, keepNext: o.keepNext,
    children: md(l, { size: o.size || 21, bold: !!o.head || !!o.bold }) })),
});
const table = (title, widths, head, rows, o = {}) => {
  if (title) add(captionLine(tableList, 'Хүснэгт', title, { key: 'tbl', before: 160, after: 80, keepNext: true }));
  add(new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [
      ...(head ? [new TableRow({ tableHeader: true, cantSplit: true, children: head.map((h, i) => cell(h, widths[i], { head: true, center: true, size: o.size })) })] : []),
      ...rows.map((r, k) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, widths[i], { size: o.size, bold: o.boldFirst && i === 0, fill: o.fillFirst && i === 0 ? 'F1F5FB' : undefined, keepNext: o.keep && k < rows.length - 1 })) })),
    ],
  }), new Paragraph({ spacing: { after: 80 }, children: [] }));
};
const code = (lines) => add(lines.map((l, i) => new Paragraph({
  spacing: { line: 240, after: 0 }, indent: { left: 120 }, shading: { fill: 'F2F4F7', type: ShadingType.CLEAR, color: 'auto' },
  keepNext: i < lines.length - 1, children: [new TextRun({ text: l === '' ? ' ' : l, font: MONO, size: 17 })],
})), new Paragraph({ spacing: { after: 80 }, children: [] }));

// ====================================================================================================
// 1. УДИРТГАЛ
H1('1. УДИРТГАЛ');
P('Мэдээллийн технологи, интернэтийн хэрэглээ өргөжихийн хэрээр худалдаа, үйлчилгээ цахим орчинд шилжиж, бараагаа гар утас, компьютерээс сонгож захиалах нь өдөр тутмын хэрэглээ болж байна. Энэ өөрчлөлт нь жижиг, дунд дэлгүүрүүдээс цахим орчинд бараагаа ойлгомжтой танилцуулж, захиалгыг үнэн зөв, шуурхай хүлээн авахыг шаардаж байна.');
P('Гэвч Монголын олон жижиг дэлгүүр барааг сошиал хуудсаар танилцуулж, захиалгыг чат, утсаар хүлээн авсаар байна. Ийм нөхцөлд худалдан авагч бараа хайх, харьцуулах, захиалгынхаа явцыг хянахад хүндрэлтэй байдаг бол борлуулагч захиалга, барааны үлдэгдлээ гараар бүртгэхэд их цаг зарцуулж, алдаа гаргах эрсдэлтэй болдог. Мөн захиалга, төлбөр, хүлээн авалтын баталгаатай бүртгэлгүй байх нь хоёр талын итгэлцлийг сулруулдаг.');
P('Иймд олон дэлгүүрийн барааг нэг дор төвлөрүүлж, захиалга өгөхөөс барааг хүлээн авах хүртэлх үйл явцыг нэг системээр зохицуулах шаардлагатай байна. Ийм платформ нь худалдан авагчийн цагийг хэмнэхийн зэрэгцээ жижиг дэлгүүрт өөрийн веб сайт хөгжүүлэх зардалгүйгээр цахим худалдаа эрхлэх боломж олгоно.');
P('Энэхүү бие даалтын ажлаар олон дэлгүүрийг нэгтгэсэн цахим худалдааны «Focus» веб системийг боловсрууллаа. Уг систем нь хэрэглэгчид өөр өөр дэлгүүрийн барааг нэг сагсаар захиалах, борлуулагчид дэлгүүр, бараа, захиалгаа бие даан хөтлөх боломжийг бүрдүүлнэ.');
P('Тайланд сэдвийн үндэслэл, зорилго зорилтууд, системийн онцлог, давуу тал, төслийн хэсэг, дүгнэлтийг дарааллаар нь тусгав. Төслийн хэсэгт хэрэгцээ шаардлага, ижил төстэй системийн судалгаа, дэлгэцийн зохиомж, өгөгдлийн загвар болон шинжилгээний диаграмуудыг оруулав.');

// 2. СЭДВИЙН ҮНДЭСЛЭЛ
H1('2. СЭДВИЙН ҮНДЭСЛЭЛ');
P('Монголын жижиг, дунд борлуулагчийн цахим худалдаанд дараах асуудал нийтлэг байна.');
bullets([
  'Сошиал хуудсаар хийдэг худалдаанд бараа постын урсгалд холилддог тул хайх, шүүх, сагслах, захиалгын төлөв харах боломжгүй. Борлуулагч захиалга, үлдэгдлээ чат, дэвтэрт тусад нь хөтөлдөг.',
  'Баталгаажаагүй хуудаст урьдчилгаа төлөхөд залилуулах, чанаргүй бараа авах эрсдэлтэй бөгөөд үнэлгээ, сэтгэгдэл нь бодит худалдан авалттай холбоогүй байдаг. Zary.mn 2022 онд худалдан авагч барааг хүлээн авч, 6 оронтой кодоор баталгаажуулах хүртэл төлбөрийг түр барих шийдлийг танилцуулсан нь ийм хэрэгцээ байгааг харуулна.',
  'Жижиг борлуулагч өөрийн сайт болон захиалга, төлбөр, үлдэгдэл бүртгэх системийг дангаараа хийхэд мэдлэг, зардал шаардагдана.',
]);
P('Нөгөө талаас зах зээлийн өрсөлдөөн хурдацтай ширүүсэж байна: 2025 оны 10 дугаар сард Taobao Монголын зах зээлд албан ёсоор нэвтэрснээ зарласан. Дотоодын жижиг дэлгүүрүүдэд барааг нь нэг дор харуулж, захиалгыг эхнээс нь дуустал бүртгэдэг, энгийн бөгөөд итгэж болохуйц суваг хэрэгтэй.');
P('Иймд борлуулагч дэлгүүр, бараа, үнэ, бараа орлогоо өөрөө хөтөлж, хэрэглэгч олон дэлгүүрээс нэг сагсаар захиалж, Admin дэлгүүр, ангилал, төлбөрийг хянах нэгдсэн системийг бүтээх нь практик ач холбогдолтой сэдэв болно.');

// 3. ЗОРИЛГО, ЗОРИЛТУУД
H1('3. ЗОРИЛГО, ЗОРИЛТУУД');
sub('Зорилго');
P('Хэрэглэгч олон дэлгүүрийн барааг нэг дороос хайж захиалах, хүлээн авснаа баталгаажуулж үнэлэх, борлуулагч дэлгүүрээ бие даан хөтлөх, Admin платформыг хянах боломжтой веб системийг бүтээх.');
sub('Зорилтууд');
numbered([
  'Зочин, Хэрэглэгч олон дэлгүүрийн барааг нэг дороос хайж, ангиллаар шүүж, дэлгэрэнгүйг нь үзэх боломжтой байх.',
  'Хэрэглэгч олон дэлгүүрийн барааг нэг сагсанд хийж, хаяг, төлбөрийн хэлбэрээ сонгон нэг захиалгаар өгөх боломжтой байх.',
  'Хэрэглэгч захиалгаа хянаж, шаардлагатай бол цуцалж, хүлээн авснаа баталгаажуулан барааг үнэлэх боломжтой байх.',
  'Борлуулагч дэлгүүр, бараа, үнэ, үлдэгдлээ бие даан хөтөлж, өөрийн дэлгүүрийн захиалгыг харах боломжтой байх.',
  'Admin дэлгүүрийг баталгаажуулж, банкаар шилжүүлсэн төлбөрийг шалгаж, платформын үйл ажиллагааг хянах боломжтой байх.',
  'Захиалгыг дэлгүүр тус бүрийн дэд захиалгад хувааж, барааны үлдэгдэл, хүргэлт, төлбөрийг дэлгүүр бүрээр нь үнэн зөв тооцох.',
]);

// 4. ОНЦЛОГ, ДАВУУ ТАЛ
H1('4. ОНЦЛОГ, ДАВУУ ТАЛ');
P('Focus нь нэг дэлгүүрийн веб сайт биш, олон борлуулагч нэг платформд дэлгүүрээ нээдэг, худалдан авагч нэг сагсаар нэг захиалга өгдөг marketplace юм. Онцлог талууд:');
bullets([
  'Бараа хайж үзэхэд нэвтрэх шаардлагагүй. Хэрэглэгч худалдан авахаар шийдсэн үедээ бүртгүүлнэ.',
  'Олон дэлгүүрийн барааг нэг сагсанд хийж, нэг удаа захиална. Захиалга дэлгүүр бүрээр SubOrder болж хуваагддаг тул хүргэлт, хүлээн авалт тус тусдаа явна.',
  'Зөвхөн барааг хүлээн авсан хэрэглэгч үнэлгээ өгнө. Ингэснээр худалдан авалт хийгээгүй хүний сэтгэгдэл орохгүй.',
  'Шинэ дэлгүүрийн бараа Admin баталгаажуулах хүртэл сайтад харагдахгүй. Зөрчил гаргасан дэлгүүрийг Admin хаана.',
  'Борлуулагч бараагаа нэмэх, үнээ шинэчлэх, орлого авах, захиалгаа харах ажлыг өөрөө хийнэ.',
  'Захиалахад барааны үлдэгдэл шалгагдаж хасагдах тул сүүлчийн ширхгийг хоёр хүн зэрэг авч чадахгүй. Захиалга цуцлагдвал үлдэгдэл буцна.',
  'Хаягийг аймаг/хот, дүүрэг/сум, хороо/баг, дэлгэрэнгүй гэсэн талбараар авна. Хэрэглэгч 8 оронтой утасны дугаараараа нэвтэрнэ.',
  'Дэлгэц бүр нэг гол үйлдэлтэй. Use case диаграмд ороогүй боломжийг (купон, хямдрал, чат) харуулаагүй.',
]);
table('Сошиал хуудсаар худалдах ба Focus-ийн харьцуулалт', [2200, 3200, 3671], ['Үйлдэл', 'Сошиал хуудас, чатаар', 'Focus системд'], [
  ['Бараа хайх', 'Пост гүйлгэж хайна', 'Ангилал, шүүлтүүр, эрэмбэ, хайлт'],
  ['Захиалах', 'Чат, утсаар тохирно', 'Сагс, хаяг, төлбөрөөр дамжиж дугаартай захиалга үүснэ'],
  ['Олон дэлгүүр', 'Дэлгүүр бүртэй тус тусад нь харилцана', 'Нэг сагс, дэлгүүр бүрээр автомат хуваалт'],
  ['Үлдэгдэл', 'Гараар тооцно', 'Захиалахад хасагдаж, цуцлахад буцна'],
  ['Захиалгын төлөв', 'Асууж мэднэ', '«Миний захиалга»-д шатлалаар харагдана'],
  ['Үнэлгээ', 'Хэн ч бичиж болно', 'Зөвхөн хүлээн авсан захиалгаас'],
  ['Борлуулалтын тайлан', 'Гараар нэгтгэнэ', 'Admin-ы самбарт автоматаар гарна'],
], { boldFirst: true });

// ====================================================================================================
// 5. ТӨСЛИЙН ХЭСЭГ
H1('5. ТӨСЛИЙН ХЭСЭГ');
P('Төслийн хэсэгт шаардлагыг use case-ээр тодорхойлоод, use case бүрийг Boundary (дэлгэц), Control (урсгалыг зохицуулагч), Entity (хадгалагдах объект) гэсэн гурван төрлийн классаар шинжилсэн.');

H2('5.1 Хэрэгцээ шаардлага тодорхойлох');
H3('5.1.1 Юз кейс диаграм');
P('Use case диаграм нь системийн хил, оролцогчид ба тэдгээрийн хийж чадах зүйлийг харуулна. Хэрэглэгч нь Зочноос удамшдаг (generalization) тул Зочны бүх боломжийг мөн эзэмшинэ. «include» нь үндсэн use case-ийн дотор заавал орох алхам: захиалахад хаяг оруулж, төлбөрийн хэлбэр сонгоно; хүлээн авсныг баталгаажуулахад бараа үнэлэх хэсэг нээгдэнэ (үнэлгээ бичих эсэх нь сонголтоор).');
land('appendix/focus-uc-all.png', 'Use case диаграм: 4 оролцогч, 15 use case, 3 «include»');
orient(false);
table('Use case-ийн жагсаалт, дэлгэц ба Control класс', [600, 3400, 1500, 1400, 2171], ['№', 'Use case', 'Оролцогч', 'Дэлгэц', 'Control класс'], C.UC_LIST, { size: 20 });

H3('5.1.2 Юз кейсийн тодорхойлолт');
P('Use case бүрийг оролцогч, урьдчилсан нөхцөл, үндсэн урсгал, өөр урсгал, үр дүнгээр тодорхойлов.');
{
  const spec = fs.readFileSync(path.join(DOCS, 'use-case-spec.md'), 'utf8');
  const part = spec.slice(spec.indexOf('## 3.'), spec.indexOf('## 4.'));
  const PLAIN = [
    [/`Order\.payment_status` = FAILED, `SubOrder\.status` = CANCELLED, `Payment` = FAILED, `Product\.stock` буцаж нэмэгдэнэ\./, 'Захиалга, дэд захиалга, төлбөр «цуцлагдсан» төлөвтэй болж, барааны үлдэгдэл буцаж нэмэгдэнэ.'],
    [/`SubOrder\.status` = COMPLETED, `Delivery\.delivered_at`; 6a-д `Review` үүснэ/, 'Дэд захиалга «хүлээн авсан» төлөвтэй болж, хүлээн авсан огноо бичигдэнэ; 6a-д Review үүснэ'],
    [/`SubOrder`-ын төлөвийг «хүлээн авсан» болгож, `Delivery\.delivered_at`-д огноо бичнэ/, 'дэд захиалгын төлөвийг «хүлээн авсан» болгож, хүлээн авсан огноог бичнэ'],
    [/`status = HIDDEN` болгож нууна/, '«нуусан» төлөвтэй болгож нууна'],
    [/`Product\.price`-ыг шинэчилнэ/, 'барааны үнийг шинэчилнэ'],
    [/`OrderItem\.unit_price`-д/, 'барааны мөрийн нэгж үнэд'],
    [/`Product\.stock` нэмэгдэнэ/, 'барааны үлдэгдэл нэмэгдэнэ'],
    [/`Product\.stock` буурна/, 'барааны үлдэгдэл буурна'],
    [/`Store\.status`-ыг `PENDING`-ээс `ACTIVE` эсвэл `BLOCKED` болгоно/, 'дэлгүүрийн төлвийг «хүлээгдэж байна»-аас «идэвхтэй» эсвэл «хаагдсан» болгоно'],
    [/`Store\.status` өөрчлөгдөнө\. Зөвхөн `ACTIVE` төлөвтэй/, 'Дэлгүүрийн төлөв өөрчлөгдөнө. Зөвхөн «идэвхтэй» төлөвтэй'],
    [/давтагдашгүй `slug` үүснэ/, 'давтагдашгүй хаягийн нэр үүснэ'],
    [/`Order\.payment_status` `PENDING → PAID`, `Payment` шинэчлэгдэнэ/, 'Захиалгын төлбөр «хүлээгдэж байна»-аас «төлөгдсөн» болж, Payment шинэчлэгдэнэ'],
    [/`\/pay\/<дугаар>\/` дээр/, 'төлбөрийн хуудас дээр'],
    [/`\/orders\/<дугаар>\/` дээр/, 'захиалгын хуудас дээр'],
    [/`\/seller\/register\/` дээр/, 'борлуулагчийн бүртгэлийн хуудас дээр'],
    [/`\/seller\/shop\/` дээр/, 'дэлгүүрийн тохиргооны хуудас дээр'],
    [/`\/seller\/products\/` жагсаалтаас/, 'барааны жагсаалтаас'],
    [/`\/seller\/stock\/` дээр/, 'орлогын хуудас дээр'],
    [/\(`\/manage\/login\/`\)/, '(Admin-ы нэвтрэх хуудсаар)'],
    [/`\/manage\/categories\/` дээр/, 'ангиллын хуудас дээр'],
    [/`\/manage\/` самбар нээнэ/, 'Admin-ы самбар нээнэ'],
    [/`\/seller\/orders\/` нээнэ/, '«Захиалга» хуудсыг нээнэ'],
  ];
  const clean = (s) => {
    let t = s.replace(/\s*\(диаграмын generalization\)/g, '').replace(/\*\*/g, '');
    for (const [re, to] of PLAIN) t = t.replace(re, to);
    return t.replace(/`([^`]+)`/g, '$1').trim();
  };
  for (const block of part.split(/\n### /).slice(1)) {
    const [titleLine, ...lines] = block.split('\n');
    const [no, ...rest] = titleLine.split(' · ');
    const rows = lines.filter((l) => /^\|/.test(l) && !/^\|\s*\|\s*\|$/.test(l) && !/^\|---/.test(l)).map((l) => {
      const cells = l.split('|').slice(1, -1).map(clean);
      // дугаарласан алхмуудыг мөр мөрөөр
      return [cells[0], cells[1].replace(/\s+(?=\d{1,2}\. )/g, '\n')];
    });
    const [name, inc] = rest.join(' · ').trim().split(' «include» ');
    table(`UC${no.trim()} «${name}» use case-ийн тодорхойлолт${inc ? ` («include» ${inc})` : ''}`, [2100, 6971], null, rows, { size: 20, boldFirst: true, fillFirst: true, keep: true });
  }
}
// 5.2 ШИНЖИЛГЭЭНИЙ ХЭСЭГ
H2('5.2 Шинжилгээний хэсэг');
P('Шинжилгээг ижил төстэй системүүдийг судлахаас эхэлж, дараагийн дэд бүлгүүдэд диаграмуудаар үргэлжлүүлэв.');
H3('5.2.1 Судалсан олон улсын болон монгол системүүд');
P('Shoppy.mn бол Монголын цахим худалдааны платформ. Бараанаас гадна бэлгийн карт, тасалбар, аялал, ном, купон, цэнэглэгч карт, хандив зэрэг олон төрлийн бүтээгдэхүүн, үйлчилгээтэй; ангиллыг нэг товчоор нээдэг, борлуулагчдад зориулсан хамтран ажиллах холбоостой. Давуу тал нь монгол хэл, баялаг сонголт, шүүлтүүр, сул тал нь нэг дэлгэцэнд сонголт, сурталчилгаа хэт олон байдаг явдал юм (Хүснэгт ' + (tableList.length + 1) + ').');
P('Zary.mn нь дэлгүүр нээх, зар нийтлэх платформ. 2022 онд 3 хүртэлх дэлгүүрийг үнэ төлбөргүй нээх, 11 төлбөрийн сонголт, худалдан авагч барааг хүлээн авч, кодоор баталгаажуулах хүртэл төлбөрийг түр барих боломжийг танилцуулсан. Одоо зар, онцлох дэлгүүр, бэлгийн карт, хуваан төлөх хэсэгтэй.');
P('Unegui.mn нь үл хөдлөх, автомашин, хувцас, ажлын байр зэрэг ангилалтай зарын сайт. Зар нийтлэх, хайх нь хялбар боловч захиалга, үлдэгдэл, хүргэлтийн урсгалгүй тул худалдан авагч худалдагчтай шууд холбогддог.');
P('AliExpress нь хил дамнасан олон улсын marketplace. Худалдан авагч барааг хүлээн авснаа баталгаажуулах хүртэл төлбөрийг нь платформ барьдаг (escrow); хүлээн авснаас хойш 15 хоногийн хамгаалалттай бөгөөд маргаан гаргаж болно.');
P('Amazon нь олон улсын marketplace бөгөөд борлуулалтынх нь 60-аас дээш хувийг бие даасан борлуулагчид бүрдүүлдэг. Олон борлуулагчийг нэг платформд нэгтгэх загварын жишээ юм.');
table('Судалсан системүүдийн харьцуулалт', [1500, 2100, 2700, 2771], ['Систем', 'Төрөл', 'Онцлох шийдэл', 'Focus-д авсан санаа'], [
  ['Shoppy.mn', 'Дотоодын платформ', '«Ангилал» нэг товч, шүүлтүүр, хамтран ажиллах зам', 'Ангиллын нэг товч, шүүлтүүр, «Дэлгүүр нээх» ил зам'],
  ['Zary.mn', 'Дэлгүүр, зарын платформ', 'Үнэгүй дэлгүүр, хүлээн авахад баталгаажуулах код', 'Дэлгүүрийг өөрөө нээх, хүлээн авсныг баталгаажуулах'],
  ['Unegui.mn', 'Зарын сайт', 'Ангиллаар зар хайх', 'Ангиллын энгийн бүтэц; захиалгын урсгалыг бүтэн болгох'],
  ['AliExpress', 'Хил дамнасан marketplace', 'Төлбөр барих, «Confirm received», хамгаалалтын хугацаа', 'Хүлээн авсны дараа үнэлэх («include»)'],
  ['Amazon', 'Олон улсын marketplace', 'Бие даасан борлуулагчид нэг платформд', 'Олон дэлгүүрийн барааг нэг сагс, нэг захиалгад нэгтгэх'],
], { size: 20, boldFirst: true });

// 5.3 ДЭЛГЭЦИЙН ЗОХИОМЖ
H2('5.3 Дэлгэцийн зохиомж');
P('Дэлгэцийн зохиомжийг UI/UX дизайнаар гаргав. Дараах зарчмыг баримтлав:');
bullets([
  'Хикийн хуулиар сонголт олон байх тусам шийдвэр гаргах хугацаа уртасдаг тул дэлгэц бүрийн control-ын тоог цөөлсөн.',
  'Миллерийн 7 ± 2 дүрмийн дагуу нэг дэлгэцийн мэдээллийг 7-оос ихгүй бүлэгт хуваасан.',
  'Дэлгэц бүрт нэг гол товч байрлуулж, алдааг тухайн талбарын доор тайлбарласан.',
  'Эхлээд утасны дэлгэцэнд зориулж зохиогоод, дараа нь компьютерын дэлгэцэд өргөтгөсөн.',
]);
table('Дэлгэцийн жагсаалт (MOCK) ба use case', [900, 3900, 1500, 2771], ['MOCK', 'Дэлгэц', 'Use case', 'Control класс'], C.SCREENS.map((s) => [String(s[0]).padStart(2, '0'), s[1], s[2], s[4]]), { size: 19 });
sub('Дэлгэцүүд (mock-up)');
P('Доорх mock-up-уудыг 76 бараа, 10 дэлгүүрийн жишээ агуулгаар зурав.');
[
  ['01', 'MOCK01: Нүүр хуудас (UC1)'], ['02', 'MOCK02: Барааны жагсаалт, шүүлтүүр (UC1)'], ['03', 'MOCK03: Барааны дэлгэрэнгүй, үнэлгээ (UC1, UC3)'],
  ['04', 'MOCK04: Бүртгүүлэх (UC2)'], ['05', 'MOCK05: Сагс, дэлгүүрээр бүлэглэсэн (UC3)'], ['06', 'MOCK06: Бараа захиалах: хаяг, төлбөр (UC4, 4a, 4b)'],
  ['16', 'MOCK17: Дансаар шилжүүлэх (UC4b)'], ['07', 'MOCK07: Миний захиалга (UC5, UC6)'], ['08', 'MOCK08: Захиалгын дэлгэрэнгүй, хүлээн авах (UC6)'],
  ['09', 'MOCK09: Бараа үнэлэх (UC6a)'], ['12a', 'MOCK12: Дэлгүүр нээх (UC7)'], ['12', 'MOCK12: Дэлгүүрийн тохиргоо (UC7)'],
  ['10', 'MOCK10: Борлуулагчийн самбар'], ['11', 'MOCK11: Бараа, үнэ, орлого (UC8–UC10)'], ['13', 'MOCK13: Бараа нэмэх (UC8)'],
  ['17', 'MOCK16: Борлуулагчийн захиалга (UC14)'], ['14', 'MOCK14: Admin-ы самбар (UC11, UC13, UC15)'], ['15', 'MOCK15: Ангилал (UC12)'],
].forEach(([file, text]) => figure(`report/img/screens/${file}.jpg`, text, { w: 15.5, h: 10.6 }));
sub('Утасны дэлгэц');
gallery([['report/img/screens/m-home.jpg', 'Нүүр'], ['report/img/screens/m-list.jpg', 'Жагсаалт'], ['report/img/screens/m-product.jpg', 'Барааны хуудас'], ['report/img/screens/m-orders.jpg', 'Миний захиалга']], 4, 8.2, 'Утасны дэлгэц: хэрэглэгч');
gallery([['report/img/screens/m-order.jpg', 'Захиалга, хүлээн авах'], ['report/img/screens/m-seller.jpg', 'Борлуулагчийн самбар'], ['report/img/screens/m-products.jpg', 'Борлуулагчийн бараа']], 3, 9.4, 'Утасны дэлгэц: захиалга ба борлуулагч');

// 5.4 ERD
H2('5.4 Объектын холбоосын диаграм - ERD');
P('ERD-г дэлгэцийн зохиомжоос гаргав: дэлгэц бүр дээр харуулах, бөглөх талбар бүрийг объект, атрибутад харгалзуулж, объектуудын холбоог тодорхойлсон. 17 дэлгэцээс 15 объект, id-ээс бусад 58 атрибутын 56 нь гарсан бөгөөд ADMIN-ы нууц үг, CART-ын үүссэн огноо хоёр нь дэлгэцэнд харагддаггүй ч системд хэрэгтэй.');
land('diagrams/screen-erd-matrix.png', 'Дэлгэц (MOCK01–17) ба ERD объектын матриц');
orient(false);
figure('diagrams/er.png', 'Объектын холбоосын диаграм (ERD)', { h: 22.6 });
table('Объектуудын холбоо', [3200, 1100, 4771], ['Холбоо', 'Харьцаа', 'Тайлбар'], C.RELATIONS, { size: 20, keep: true });
P('Өгөгдлийн сан гуравдугаар хэвийн хэлбэрт ойролцоо: давхардлыг FK-ээр арилгасан. ORDER_ITEM дахь барааны нэр, нэгж үнэ, DELIVERY дахь утас, хаягийг зориуд хуулж хадгалсан нь үнэ, хаяг дараа өөрчлөгдсөн ч захиалгын түүх өөрчлөгдөхгүй байх шаардлагаас үүдэлтэй. (order, store), (cart, product), (product, order) хосууд давхцахгүй байх хязгаарлалттай.');
sub('Өгөгдлийн сангийн хүснэгтүүдийн тодорхойлолт');
for (const t of TABLES) {
  table(`${t.table}: ${t.row}`, [2100, 1500, 900, 700, 3871], ['Багана', 'Төрөл', 'Түлхүүр', 'Null', 'Тайлбар'],
    t.columns.filter((c) => !c.extra && !(t.table === 'AUTH_USER' && ['is_active', 'date_joined'].includes(c.name))).map((c) => [c.name, c.type, c.keys, c.null ? 'тийм' : '', c.text]), { size: 18, boldFirst: true });
}

// 5.5 ACTIVITY
H2('5.5 Үйл ажиллагааны диаграм - Activity');
P('Activity диаграм нь use case-ийн урсгалыг оролцогч тус бүрийн swimlane-ээр харуулна. Дугуй нь эхлэл, төгсгөлийг, дөрвөлжин нь үйлдлийг, ромбо нь шийдвэрийг илэрхийлнэ. Эхлээд бүх use case-ийг холбосон нэгдсэн диаграмыг, дараа нь оролцогч, урсгал тус бүрийн диаграмыг өгөв.');
P('Нэг хуудсанд багтахгүй урсгалыг хоёр хэсэгт хувааж, үргэлжлэх цэгийг «А» холбогчоор тэмдэглэв.');
figure('diagrams/activity-overall-1.png', 'Нэгдсэн activity диаграм, 1-р хэсэг: дэлгүүр бэлтгэхээс захиалга үүсэх хүртэл');
figure('diagrams/activity-overall-2.png', 'Нэгдсэн activity диаграм, 2-р хэсэг: төлбөрөөс үнэлгээ, статистик хүртэл');
P('Зочин нүүр хуудаснаас бараа хайж, шүүж үзнэ; бараа олдохгүй бол дахин хайна; бүртгүүлбэл Customer үүсч нэвтэрнэ.');
figure('diagrams/activity-guest.png', 'Activity: Зочин (UC1, UC2)', { h: 19 });
P('Захиалах урсгалд систем үлдэгдлийг хоёр удаа (сагслах, захиалах үед) шалгана. Дансаар шилжүүлэх захиалгыг Admin банкны хуулгатай тулгаж баталгаажуулна; хэрэглэгч төлөхөөсөө өмнө цуцалж болно.');
figure('diagrams/activity-customer-order-1.png', 'Activity: сагс ба захиалга үүсгэх (UC3, UC4)');
figure('diagrams/activity-customer-order-2.png', 'Activity: төлбөр ба цуцлалт (UC4, UC5, UC15)');
P('Хэрэглэгч захиалгаа нээгээд цуцлах, эсвэл хүлээн авснаа баталгаажуулна; баталгаажуулсны дараа «include»-ийн дагуу үнэлгээний хэсэг нээгдэнэ.');
figure('diagrams/activity-customer-receive.png', 'Activity: цуцлах, хүлээн авах, үнэлэх (UC5, UC6, UC6a)', { h: 17 });
P('Admin дэлгүүрийг баталгаажуулсны дараа борлуулагч бараа, үнэ, бараа орлогоо хөтөлж, захиалгаа харж хүргэнэ.');
figure('diagrams/activity-seller.png', 'Activity: Борлуулагч (UC7–UC10, UC14)');
P('Admin самбараас хүлээгдэж буй дэлгүүр, шилжүүлгийг шийдвэрлэж, ангиллыг засна.');
figure('diagrams/activity-admin.png', 'Activity: Admin (UC11–UC13, UC15)', { h: 18 });

// 5.6 КЛАСС
H2('5.6 Шинжилгээний шатны класс диаграм');
P('Шинжилгээний шатанд классыг Boundary (дэлгэц), Control (use case-ийн урсгалыг зохицуулагч), Entity (хадгалагдах объект) гэж ангилна. Boundary зөвхөн Control-той харьцаж, Entity-тэй шууд холбогдохгүй. Үндсэн use case бүрт болон 6a-д нэг Control класс харгалзана; 4a, 4b нь CheckoutController-т багтана.');
table('Control классууд', [2500, 900, 3600, 2071], ['Control класс', 'Use case', 'Үйлдэл (method)', 'Entity'], C.CONTROLS, { size: 19, boldFirst: true });
land('diagrams/control-guest.png', 'Boundary–Control–Entity: Зочин (UC1, UC2)');
land('diagrams/control-customer-order.png', 'Boundary–Control–Entity: сагс, захиалга (UC3, UC4)');
land('diagrams/control-customer-after.png', 'Boundary–Control–Entity: цуцлах, хүлээн авах, үнэлэх (UC5, UC6, UC6a)', { h: 15.6 });
land('diagrams/control-seller-1.png', 'Boundary–Control–Entity: дэлгүүр, бараа, үнэ (UC7–UC9)');
land('diagrams/control-seller-2.png', 'Boundary–Control–Entity: бараа орлого, захиалга (UC10, UC14)');
land('diagrams/control-admin.png', 'Boundary–Control–Entity: Admin (UC11–UC13, UC15)', { h: 15.6 });
land('diagrams/class-catalog.png', 'Entity классын диаграм: бүртгэл, дэлгүүр, бараа');
land('diagrams/class-order.png', 'Entity классын диаграм: сагс, захиалга, төлбөр');

// 5.7 ДАРААЛАЛ
H2('5.7 Шинжилгээний шатны дарааллын диаграм');
P('Дарааллын диаграм нь use case-ийн үндсэн урсгалд Actor, Boundary, Control, Entity хооронд солилцох мессежийг цаг хугацааны дарааллаар харуулна. Диаграм дахь alt нь нөхцөлт салаа, opt нь заавал биш хэсэг, loop нь давталт, critical нь бүгд хамт биелэх хэсгийг заана.');
// өндөр, нарийн диаграмууд босоо хуудсанд, бусад нь хэвтээ хуудсанд нэг нэгээрээ
const TALL = ['seq-uc01', 'seq-uc08'];
C.SEQUENCES.forEach(([file, title, text], i) => {
  const flat = !TALL.includes(file), same = flat === curLand;
  orient(flat);
  P(`${title}. ${text}`, { pageBreakBefore: i > 0 && same });
  // жижиг диаграмыг хэт томруулахгүй: үсэг 10pt-ээс хэтрэхгүй өргөн
  const widest = imageSize(fs.readFileSync(path.join(DOCS, `diagrams/${file}.png`)))[0] / 2 * 0.0235;
  figure(`diagrams/${file}.png`, `Дарааллын диаграм: ${title}`, flat ? { w: Math.min(25.5, widest), h: 13 } : { w: Math.min(16, widest), h: 17 });
});

// 5.8 ТӨЛӨВ
H2('5.8 Төлөвийн диаграм', true, true);
P('Хэд хэдэн use case-ийн явцад төлөв нь өөрчлөгддөг объектуудад (ORDER, SUB_ORDER, STORE, PRODUCT) төлөвийн диаграм зурав.');
land('diagrams/state-order.png', 'Төлөвийн диаграм: Захиалгын төлбөрийн төлөв (ORDER)', { w: 23 });
land('diagrams/state-suborder.png', 'Төлөвийн диаграм: Дэд захиалгын төлөв (SUB_ORDER)', { w: 22 });
land('diagrams/state-store.png', 'Төлөвийн диаграм: Дэлгүүрийн төлөв (STORE)', { w: 25 });
land('diagrams/state-product.png', 'Төлөвийн диаграм: Барааны төлөв (PRODUCT)', { w: 22 });
orient(false);
table('Захиалгын төлбөрийн төлөвийн шилжилт (ORDER)', [1800, 3200, 1600, 2471], ['Эхний төлөв', 'Үйл явдал', 'Шинэ төлөв', 'Дагалдах үйлдэл'], [
  ['-', 'placeOrder(), дансаар', 'PENDING', 'Үлдэгдэл хасах'],
  ['-', 'placeOrder(), бэлнээр', 'COD', 'Үлдэгдэл хасах'],
  ['PENDING', 'confirmTransfer() (Admin)', 'PAID', 'Борлуулалтад тооцох'],
  ['PENDING', 'cancelOrder(), эсвэл мэдэгдээгүй 24 цаг өнгөрвөл expireUnpaid()', 'FAILED', 'Үлдэгдэл буцаах, SubOrder цуцлах'],
  ['COD', 'бүх SubOrder-ыг хүлээн авсан', 'PAID', 'Борлуулалтад тооцох'],
  ['COD', 'cancelOrder() (бүх SubOrder PENDING)', 'FAILED', 'Үлдэгдэл буцаах'],
], { size: 20 });

// 5.9 ОБЪЕКТТОЙ ACTIVITY
H2('5.9 Үйл ажиллагааны объект бүхий диаграм', false, true);
P('Объект бүхий activity диаграм нь үйлдлүүдийн дунд ямар объект үүсч, ямар төлөвт шилжихийг харуулна. Объектыг тэгш өнцөгтөд «нэр : Класс», төлөвийг нь дөрвөлжин хаалтад бичив.');
figure('diagrams/objects-order.png', 'Объект бүхий activity: захиалгаас үнэлгээ хүртэл (UC3, UC4, UC15, UC14, UC6, UC6a)', { h: 20.5 });
figure('diagrams/objects-store.png', 'Объект бүхий activity: дэлгүүр, бараа (UC7–UC11)');
figure('diagrams/objects-cancel.png', 'Объект бүхий activity: захиалга цуцлах (UC5, UC15)');
table('Захиалгын урсгал дахь объектын төлөв', [2600, 3400, 3071], ['Үйлдэл', 'Объект', 'Үүсэх / өөрчлөгдөх төлөв'], [
  ['CartController.addToCart()', 'cart : Cart', 'бараатай'],
  ['CheckoutController.placeOrder()', 'order : Order, subOrder : SubOrder', 'PENDING эсвэл COD'],
  ['CheckoutController.reportTransfer()', 'payment : Payment', 'PENDING, мэдэгдсэн'],
  ['PaymentController.confirmTransfer()', 'order : Order', 'PAID'],
  ['ReceiptController.confirmReceived()', 'subOrder : SubOrder', 'COMPLETED'],
  ['ReviewController.rateProduct()', 'review : Review', 'хадгалагдсан'],
], { size: 20 });

// 6. ДҮГНЭЛТ
H1('6. ДҮГНЭЛТ');
P('Бие даалтын ажлын хүрээнд олон дэлгүүрийг нэгтгэсэн цахим худалдааны «Focus» системийн шинжилгээ, зохиомжийг гүйцэтгэв. 4 оролцогч, 15 use case, 3 «include»-ийг тодорхойлж, 17 дэлгэцийн зохиомж, ERD, activity, класс, дарааллын, төлөвийн болон объект бүхий activity диаграмаар дүрсэлсэн. Ижил төстэй 5 системийг судалж, авах санаагаа сонгосон.');
table('Зорилт ба гүйцэтгэл', [4200, 4871], ['Системийн зорилт', 'Гүйцэтгэл'], [
  ['Бараа хайх, үзэх', 'Нүүр, хайлт, ангилал, шүүлтүүр, барааны хуудас (Зочин, Хэрэглэгч)'],
  ['Нэг сагсаар захиалах', 'Сагс дэлгүүрээр бүлэглэгдэж, нэг захиалга дэлгүүр тус бүрийн SubOrder болно; төлбөрийн хэлбэр сонгоно'],
  ['Захиалгаа хянах, хүлээн авах', 'Захиалга цуцлах, хүлээн авснаа баталгаажуулах, барааг үнэлэх'],
  ['Борлуулагчийн ажил', 'Дэлгүүр, бараа, үнэ, үлдэгдэл хөтлөх, өөрийн захиалгыг харах'],
  ['Admin-ы хяналт', 'Дэлгүүр баталгаажуулах, шилжүүлгийн төлбөр шалгах'],
  ['Үнэн зөв тооцоо', 'Үлдэгдлийг захиалахад хасаж, цуцлахад буцаах; дэлгүүр бүрийн дэд захиалгыг тусад нь тооцох'],
], { boldFirst: true });
sub('Гол шийдлүүд');
numbered([
  'Олон дэлгүүрийн барааг нэг сагс, нэг захиалгад нэгтгэж, дэлгүүр бүрээр SubOrder болгон хувааж хөтлөх.',
  'Үлдэгдлийг захиалахад хасаж, цуцлахад буцаах.',
  'Хүлээн авсныг баталгаажуулсны дараа л үнэлгээ бичих «include» урсгал.',
  'Дэлгэцийн зохиомжоос ERD, Control класс хүртэл нэг дугаарлалтаар (MOCK, UC) холбох.',
]);
sub('Хязгаарлалт ба цаашдын ажил');
bullets([
  'Дансаар шилжүүлсэн төлбөрийг банктай автоматаар тулгах төлбөрийн системтэй холбох.',
  'Буцаалт, маргаан шийдэх use case, SMS/и-мэйл мэдэгдэл нэмэх.',
  'Системийг утасны аппликейшн болгох.',
]);

flush();

// ====================================================================================================
// Нүүр, урьд хэсэг
const SHUTIS_RED = 'DB261B';
const center = (text, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 60 }, children: [new TextRun({ text, font: FONT, size: o.size || 28, bold: o.bold, color: o.color })] });
const sig = (label, value) => new Paragraph({
  tabStops: [{ type: TabStopType.LEFT, position: 4300 }], spacing: { before: 200, after: 40 },
  children: [new TextRun({ text: label, font: FONT, size: 26, bold: true }), new TextRun({ children: [new Tab(), value], font: FONT, size: 26 })],
});
const cover = [
  center('ШИНЖЛЭХ УХААН ТЕХНОЛОГИЙН ИХ СУРГУУЛЬ', { bold: true, after: 20, color: SHUTIS_RED }),
  center('МЭДЭЭЛЭЛ, ХОЛБООНЫ ТЕХНОЛОГИЙН СУРГУУЛЬ', { bold: true, after: 500, color: SHUTIS_RED }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(path.join(REPORT, 'img/shutis.png')), transformation: { width: 80, height: 150 }, altText: { title: 'ШУТИС', description: 'ШУТИС-ийн лого', name: 'shutis' } })] }),
  center('БИЕ ДААЛТЫН АЖЛЫН ТАЙЛАН', { size: 36, bold: true, after: 240, color: SHUTIS_RED }),
  center(`${COURSE.name} (${COURSE.code})`, { size: 30, bold: true }),
  center('2026–2027 оны хичээлийн жил', { size: 26, after: 700 }),
  center('Сэдэв: «Focus» олон дэлгүүрийг нэгтгэсэн цахим худалдааны систем', { bold: true, after: 1900 }),
  sig('Шалгасан багш:', 'Б.Батзолбоо'),
  sig('Гүйцэтгэсэн:', 'Д. Отгон-Эрдэнэ'),
  sig('Лабораторийн цаг:', '1-7 пар'),
  new Paragraph({ spacing: { before: 900 }, children: [] }),
  center('УЛААНБААТАР ХОТ', { bold: true, after: 20, color: SHUTIS_RED }),
  center('2026 ОН', { bold: true, after: 0, color: SHUTIS_RED }),
];

const frontTitle = (text, first) => new Paragraph({ pageBreakBefore: !first, alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun({ text, font: FONT, size: 28, bold: true })] });
const preface = [];
{
  const push = (...e) => preface.push(...e.flat());
  push(frontTitle('ГАРЧИГ', true));
  push(new TableOfContents('Гарчиг', {
    hyperlink: true, headingStyleRange: '1-3',
    cachedEntries: headings.map((h) => ({ title: h.title, level: h.level, page: PAGES[h.id] ?? 0, href: h.id })),
  }));
}

// ====================================================================================================
const A4 = { width: 11906, height: 16838 };
const portraitPage = { size: A4, margin: { top: 1134, bottom: 1134, left: 1701, right: 1134 } };
const landPage = { size: { ...A4, orientation: PageOrientation.LANDSCAPE }, margin: { top: 1134, bottom: 850, left: 1134, right: 1134 } };
const footer = () => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })] })] });
const emptyFooter = () => new Footer({ children: [new Paragraph({ children: [] })] });

const heading1 = { run: { font: FONT, size: 28, bold: true, color: '000000' }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 0, after: 240 }, outlineLevel: 0 } };
const heading2 = { run: { font: FONT, size: 26, bold: true, color: '000000' }, paragraph: { spacing: { before: 240, after: 140 }, outlineLevel: 1 } };
const heading3 = { run: { font: FONT, size: 24, bold: true, italics: true, color: '000000' }, paragraph: { spacing: { before: 200, after: 100 }, outlineLevel: 2 } };
const tocStyle = (level, o) => ({ id: `TOC${level}`, name: `toc ${level}`, basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 22, ...o.run }, paragraph: { spacing: { line: 288, after: 40 }, indent: { left: o.left } } });

const levels = (format, text, left = 720, hanging = 360) => [{ level: 0, format, text, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left, hanging } } } }];
const doc = new Document({
  creator: 'Д. Отгон-Эрдэнэ', title: 'Focus: бие даалтын ажлын тайлан', description: `${COURSE.code} ${COURSE.name}`,
  features: { updateFields: false },
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...heading1 },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...heading2 },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...heading3 },
      tocStyle(1, { left: 0, run: { bold: true } }), tocStyle(2, { left: 280, run: {} }), tocStyle(3, { left: 560, run: {} }),
    ],
  },
  numbering: {
    config: [
      { reference: 'bul', levels: levels(LevelFormat.BULLET, '•') },
      ...Array.from({ length: numberedRefs }, (_, i) => ({ reference: `num${i + 1}`, levels: levels(LevelFormat.DECIMAL, '%1.') })),
      { reference: 'refs', levels: levels(LevelFormat.DECIMAL, '[%1]', 720, 540) },
    ],
  },
  sections: [
    { properties: { page: portraitPage }, footers: { default: emptyFooter() }, children: cover },
    { properties: { page: { ...portraitPage, pageNumbers: { start: 2, formatType: NumberFormat.LOWER_ROMAN } } }, footers: { default: footer() }, children: preface },
    ...sections.map((s, i) => ({
      properties: { page: { ...(s.land ? landPage : portraitPage), pageNumbers: i ? { formatType: NumberFormat.DECIMAL } : { start: 1, formatType: NumberFormat.DECIMAL } } },
      footers: { default: footer() },
      children: s.children,
    })),
  ],
});

// docx сан хавчуурга бүрт w:id=1 өгдөг тул Word алдаа өгөхөөс сэргийлж дахин дугаарлана
const uniqueBookmarks = async (buf) => {
  const zip = await require('jszip').loadAsync(buf);
  let n = 0;
  const xml = (await zip.file('word/document.xml').async('string'))
    .replace(/<w:bookmarkStart ([^>]*?)w:id="\d+"/g, (_, a) => `<w:bookmarkStart ${a}w:id="${++n}"`);
  let m = 0;
  zip.file('word/document.xml', xml.replace(/<w:bookmarkEnd w:id="\d+"/g, () => `<w:bookmarkEnd w:id="${++m}"`));
  if (n !== m) throw new Error(`bookmarks: ${n} start, ${m} end`);
  Object.keys(zip.files).filter((k) => zip.files[k].dir).forEach((k) => delete zip.files[k]); // хавтасны бичлэг зарим программд саад болдог
  return zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
};

Packer.toBuffer(doc).then(uniqueBookmarks).then((buf) => {
  fs.writeFileSync(OUT, buf);
  fs.writeFileSync(path.join(REPORT, 'thesis/index.json'), JSON.stringify({ headings, figures, tables: tableList }, null, 1));
  console.log('written', path.relative(ROOT, OUT), (buf.length / 1024 / 1024).toFixed(2) + ' MB', `· ${headings.length} гарчиг, ${figures.length} зураг, ${tableList.length} хүснэгт`);
});
