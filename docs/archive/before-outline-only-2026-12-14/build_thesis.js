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
const OUT = path.join(REPORT, 'focus-diplom-tailan.docx');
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
const heading = (level, text, land = false) => {
  orient(land);
  const id = `h${headings.length + 1}`;
  headings.push({ id, level, title: text });
  add(new Paragraph({
    heading: [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][level - 1],
    pageBreakBefore: level === 1 && cur.length > 0,
    keepNext: true,
    children: [new Bookmark({ id, children: [new TextRun(text)] })],
  }));
};
const H1 = (t, land) => heading(1, t, land);
const H2 = (t, land) => heading(2, t, land);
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
    children: [new Bookmark({ id, children: [new TextRun({ text: `${prefix} ${n}. ${text}`, font: FONT, size: 22, italics: true })] })] });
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
const border = { style: BorderStyle.SINGLE, size: 4, color: '7F8FA6' };
const borders = { top: border, bottom: border, left: border, right: border };
const cell = (text, w, o = {}) => new TableCell({
  borders, width: { size: w, type: WidthType.DXA }, margins: { top: 40, bottom: 40, left: 90, right: 90 },
  shading: o.head ? { fill: 'DCE6F7', type: ShadingType.CLEAR, color: 'auto' } : o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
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
P('Интернэтийн хэрэглээ өсөхийн хэрээр худалдан авалт лангуунаас дэлгэц рүү шилжиж байна. Монголын олон жижиг дэлгүүр барааг сошиал хуудсаар танилцуулж, захиалгыг чат, утсаар авдаг. Ийм хэлбэр нь худалдан авагчид бараа хайх, харьцуулах, захиалгаа хянахад төвөг учруулж, борлуулагчаас захиалга, үлдэгдлээ гараар тооцох их цаг шаарддаг бөгөөд хоёр талын итгэлцлийг сулруулдаг.');
P('Энэхүү ажлаар олон дэлгүүрийн барааг нэг дороос хайж, нэг сагсаар захиалж, хүлээн авснаа баталгаажуулж үнэлэх **«Focus»** веб системийг use case-д суурилсан аргачлалаар [1][2] шинжилж, зохиомжилж, хэрэгжүүлэв. Системд Зочин, Хэрэглэгч, Борлуулагч, Admin гэсэн 4 оролцогч, 15 use case, 3 «include» хамаарал бий. Диаграмуудыг UML [3] болон ER загварчлалын [4] тэмдэглэгээгээр зурав.');
table('Хөгжүүлэлтийн үе шат ба гарсан үр дүн', [2000, 3000, 4071], ['Үе шат', 'Арга, хэрэгсэл', 'Гарсан үр дүн'], [
  ['Шаардлага', 'Use case загварчлал', 'Use case диаграм, 15 use case, 3 «include»-ийн тодорхойлолт, функцын ба функцын бус шаардлага'],
  ['Шинжилгээ', 'Boundary–Control–Entity (robustness)', 'ERD, activity, шинжилгээний класс, дарааллын, төлөвийн, объект бүхий activity диаграм'],
  ['Зохиомж', 'Wireframe, mock-up, Figma', '17 дэлгэцийн зохиомж ба хэрэгжсэн дэлгэц'],
  ['Хэрэгжүүлэлт', 'Python, Django, Tailwind CSS', 'Ажиллаж буй веб систем (15 өгөгдлийн хүснэгт)'],
  ['Шалгалт', 'Django TestCase', '354 автомат тест, гүйцэтгэлийн хэмжилт'],
], { boldFirst: true });
P('Тайлангийн 2–4-р бүлэгт сэдвийн үндэслэл, зорилго, онцлогийг; 5-р бүлэгт хэрэгцээ шаардлага, системийн судалгаа, дэлгэцийн зохиомж, ERD болон шинжилгээний диаграмуудыг; 6-р бүлэгт дүгнэлтийг өгүүлнэ. Хавсралтад архитектур, backend түвшний диаграм, кодын хэрэгжилт, тестийн үр дүнг оруулав.');

// 2. СЭДВИЙН ҮНДЭСЛЭЛ
H1('2. СЭДВИЙН ҮНДЭСЛЭЛ');
P('Монголын жижиг, дунд борлуулагчийн цахим худалдаанд дараах асуудал нийтлэг байна.');
bullets([
  '**Сошиал худалдааны эмх замбараагүй байдал.** Бараа нь постын урсгалд холилдож, хайж шүүх, сагслах, захиалгын төлөв харах боломжгүй. Борлуулагч захиалга, үлдэгдлээ чат, дэвтэрт тус тусад нь хөтөлдөг.',
  '**Итгэлцэл, хяналтын дутагдал.** Баталгаажаагүй хуудаст урьдчилгаа төлбөр хийхэд залилуулах, чанаргүй бараа хүлээн авах эрсдэлтэй; үнэлгээ, сэтгэгдэл бодит худалдан авалттай холбогддоггүй. Zary.mn 2022 онд худалдан авагч барааг хүлээн авч, 6 оронтой кодоор баталгаажуулах хүртэл төлбөрийг түр барих шийдлийг танилцуулсан нь энэ хэрэгцээг харуулна [12].',
  '**Жижиг борлуулагчид тулгарах саад.** Өөрийн сайт болон захиалга, төлбөр, үлдэгдэл бүртгэх системийг дангаараа бүтээхэд мэдлэг, зардал шаардагдана.',
]);
P('Нөгөө талаас зах зээлийн өрсөлдөөн хурдацтай ширүүсэж байна: 2025 оны 10 дугаар сард Taobao Монголын зах зээлд албан ёсоор нэвтэрснээ зарласан [18]. Дотоодын жижиг дэлгүүрүүдэд барааг нь нэг дор харуулж, захиалгыг эхнээс нь дуустал бүртгэдэг, энгийн бөгөөд итгэж болохуйц суваг хэрэгтэй.');
P('Иймд борлуулагч дэлгүүр, бараа, үнэ, бараа орлогоо өөрөө хөтөлж, хэрэглэгч олон дэлгүүрээс нэг сагсаар захиалж, Admin дэлгүүр, ангилал, төлбөрийг хянах нэгдсэн системийг бүтээх нь практик ач холбогдолтой сэдэв болно.');

// 3. ЗОРИЛГО, ЗОРИЛТУУД
H1('3. ЗОРИЛГО, ЗОРИЛТУУД');
sub('Зорилго');
P('Хэрэглэгч олон дэлгүүрийн барааг нэг дороос хайж захиалах, хүлээн авснаа баталгаажуулж үнэлэх, борлуулагч дэлгүүрээ бие даан хөтлөх, Admin платформыг хянах боломжтой веб системийг use case-д суурилсан шинжилгээ, зохиомжийн аргачлалаар бүтээх.');
sub('Зорилтууд');
numbered([
  'Монголын болон олон улсын ижил төстэй системүүдийг судалж, авах ба авахгүй шийдлүүдийг тодорхойлох.',
  'Зочин, Хэрэглэгч, Борлуулагч, Admin-ы хэрэгцээг use case диаграм, тодорхойлолт, функцын ба функцын бус шаардлага хэлбэрээр тодорхойлох.',
  'ERD, activity, шинжилгээний класс, дарааллын, төлөвийн, объект бүхий activity диаграмаар системийг шинжлэх.',
  'Илүүц мэдээлэлгүй, гол агуулгыг тод харуулсан, утсанд тохирсон дэлгэцийн зохиомж (wireframe, mock-up) гаргах.',
  '15 use case, 3 «include»-ийг Django дээр өгөгдлийн сантай холбон хэрэгжүүлэх.',
  'Use case бүрийг автомат тестээр шалгаж, гүйцэтгэл, ашиглах хялбар байдлыг хэмжих.',
]);

// 4. ОНЦЛОГ, ДАВУУ ТАЛ
H1('4. ОНЦЛОГ, ДАВУУ ТАЛ');
P('Focus нь нэг дэлгүүрийн веб сайт биш, олон борлуулагч нэг платформд дэлгүүрээ нээдэг, худалдан авагч нэг сагсаар нэг захиалга өгдөг marketplace юм. Онцлог талууд:');
bullets([
  '**Бүртгэлгүй зочдод нээлттэй.** Бараа хайж үзэхэд нэвтрэх шаардлагагүй; худалдан авахаар шийдсэн үедээ бүртгүүлнэ.',
  '**Олон дэлгүүр — нэг сагс — нэг захиалга.** Захиалга дэлгүүр бүрээр SubOrder болж хуваагдаж, хүргэлт, хүлээн авалт дэлгүүр тус бүрээр явна.',
  '**Бодит үнэлгээ.** Зөвхөн барааг хүлээн авсан хэрэглэгч үнэлэх боломжтой тул хуурамч сэтгэгдэл хязгаарлагдана.',
  '**Баталгаажсан дэлгүүр.** Шинэ дэлгүүрийг Admin баталгаажуулах хүртэл бараа нь сайтад харагдахгүй; зөрчил гаргасан дэлгүүрийг Admin хаана.',
  '**Борлуулагчийн бие даасан ажил.** Бараа нэмэх, үнэ шинэчлэх, орлого авах, захиалга харахыг өөрөө хийнэ.',
  '**Найдвартай үлдэгдэл.** Үлдэгдлийг шалгах, хасах үйлдэл нэг transaction дотор явагддаг тул сүүлчийн ширхгийг хоёр хүн зэрэг авч чадахгүй; захиалга цуцлахад үлдэгдэл буцна.',
  '**Монголд тохирсон хаяг, бүртгэл.** Аймаг/хот → дүүрэг/сум → хороо/баг → дэлгэрэнгүй бүтэцтэй хаяг; 8 оронтой утасны дугаараар нэвтэрнэ.',
  '**Цэвэрхэн дэлгэц.** Нэг дэлгэц — нэг гол үйлдэл; use case диаграмд байхгүй боломжуудыг (купон, хямдрал, чат) нуусан.',
  '**Мөшгөх боломж.** Use case ↔ дэлгэц (MOCK) ↔ Control класс ↔ entity ↔ тест гэсэн холбоосыг баримтжуулсан.',
]);
table('Сошиал хуудсаар худалдах ба Focus-ийн харьцуулалт', [2200, 3200, 3671], ['Үйлдэл', 'Сошиал хуудас, чатаар', 'Focus системд'], [
  ['Бараа хайх', 'Пост гүйлгэж хайна', 'Ангилал, шүүлтүүр, эрэмбэ, хайлт'],
  ['Захиалах', 'Чат, утсаар тохирно', 'Сагс → хаяг → төлбөр, дугаартай захиалга'],
  ['Олон дэлгүүр', 'Дэлгүүр бүртэй тус тусад нь харилцана', 'Нэг сагс, дэлгүүр бүрээр автомат хуваалт'],
  ['Үлдэгдэл', 'Гараар тооцно', 'Захиалахад хасагдаж, цуцлахад буцна'],
  ['Захиалгын төлөв', 'Асууж мэднэ', '«Миний захиалга»-д шатлалаар харагдана'],
  ['Үнэлгээ', 'Хэн ч бичиж болно', 'Зөвхөн хүлээн авсан захиалгаас'],
  ['Борлуулалтын тайлан', 'Гараар нэгтгэнэ', 'Admin-ы самбарт автоматаар гарна'],
], { boldFirst: true });

// ====================================================================================================
// 5. ТӨСЛИЙН ХЭСЭГ
H1('5. ТӨСЛИЙН ХЭСЭГ');
P('Төслийн хэсэгт шаардлагыг use case-ээр тодорхойлоод, use case бүрийг Boundary (дэлгэц), Control (урсгалыг зохицуулагч), Entity (хадгалагдах объект) гэсэн гурван төрлийн классаар шинжилсэн [1][2]. Энэ нь дэлгэцийн зохиомжоос ERD, дарааллын диаграм, код хүртэл уялдан холбогдох давуу талтай.');

H2('5.1 Хэрэгцээ шаардлага тодорхойлох');
sub('Оролцогчид');
table('Системийн оролцогчид', [1900, 7171], ['Оролцогч', 'Тайлбар'], C.ACTORS, { boldFirst: true });
sub('Хэрэглэгчийн түүх (user stories)');
bullets(C.STORIES);
sub('Функцын шаардлага');
table('Функцын шаардлага', [900, 900, 5871, 1400], ['№', 'Use case', 'Шаардлага', 'Оролцогч'], C.FR, { size: 20, boldFirst: true });
sub('Функцын бус шаардлага');
table('Функцын бус шаардлага ба хэрэгжилт', [1800, 2600, 4671], ['Ангилал', 'Шаардлага', 'Хэрэгжилт, баталгаа'], C.NFR, { size: 20, boldFirst: true });

H3('5.1.1 Юз кейс диаграм');
P('Use case диаграм нь системийн хил, оролцогчид ба тэдгээрийн хийж чадах зүйлийг харуулна. Хэрэглэгч нь Зочноос удамшдаг (generalization) тул Зочны бүх боломжийг мөн эзэмшинэ. «include» нь үндсэн use case-ийн дотор заавал орох алхам: захиалахад хаяг оруулж, төлбөрийн хэлбэр сонгоно; хүлээн авсныг баталгаажуулахад бараа үнэлэх хэсэг нээгдэнэ (үнэлгээ бичих эсэх нь сонголтоор).');
figure('focus-usecase-diagram.png', 'Use case диаграм: 4 оролцогч, 15 use case, 3 «include»', { h: 19 });
figure('appendix/focus-uc-1-buyer.png', 'Зочин ба Хэрэглэгчийн use case (UC1–UC6a)', { h: 11 });
figure('appendix/focus-uc-2-seller.png', 'Борлуулагчийн use case (UC7–UC10, UC14)', { w: 11, h: 9 });
figure('appendix/focus-uc-3-admin.png', 'Admin-ы use case (UC11–UC13, UC15)', { w: 11, h: 8 });
table('Use case-ийн жагсаалт, дэлгэц ба Control класс', [600, 3400, 1500, 1400, 2171], ['№', 'Use case', 'Оролцогч', 'Дэлгэц', 'Control класс'], C.UC_LIST, { size: 20 });

H3('5.1.2 Юз кейсийн тодорхойлолт');
P('Use case бүрийг оролцогч, урьдчилсан нөхцөл, үндсэн урсгал, өөр урсгал, үр дүнгээр тодорхойлов.');
{
  const spec = fs.readFileSync(path.join(DOCS, 'use-case-spec.md'), 'utf8');
  const part = spec.slice(spec.indexOf('## 3.'), spec.indexOf('## 4.'));
  const clean = (s) => s.replace(/\s*\(диаграмын generalization\)/g, '').replace(/→/g, '→').trim();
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
sub('Нийтлэг дүрэм');
bullets([
  'Сагс, захиалга зөвхөн нэвтэрсэн Хэрэглэгчид байна; Зочин зөвхөн бараа хайж үзэж, бүртгүүлнэ.',
  'Хэрэглэгч өөрийн захиалгыг, Борлуулагч өөрийн дэлгүүрийг л харна; Admin-аас бусад хүн /manage/ хуудсанд орж чадахгүй.',
  'Олон дэлгүүрийн бараатай захиалга дэлгүүр бүрээр SubOrder болж хуваагдана; хүлээн авснаа дэлгүүр тус бүрээр баталгаажуулна.',
  'Захиалга үүсэхэд үлдэгдэл хасагдаж, цуцлахад буцна; үнэ өөрчлөхөд өмнөх захиалга хуучин үнээрээ үлдэнэ.',
]);

// 5.2 ШИНЖИЛГЭЭНИЙ ХЭСЭГ
H2('5.2 Шинжилгээний хэсэг');
P('Шинжилгээг ижил төстэй системүүдийг судлахаас эхэлж, дараагийн дэд бүлгүүдэд диаграмуудаар үргэлжлүүлэв.');
H3('5.2.1 Судалсан олон улсын болон монгол системүүд');
P('**Shoppy.mn** — Монголын цахим худалдааны платформ. Бараанаас гадна бэлгийн карт, тасалбар, аялал, ном, купон, цэнэглэгч карт, хандив зэрэг олон төрлийн бүтээгдэхүүн, үйлчилгээтэй; ангиллыг нэг товчоор нээдэг, борлуулагчдад зориулсан хамтран ажиллах холбоостой [11]. Давуу тал: монгол хэл, баялаг сонголт, шүүлтүүр. Сул тал: нэг дэлгэцэнд маш олон сонголт, сурталчилгаа байдаг (Хүснэгт ' + (tableList.length + 2) + ').');
P('**Zary.mn** — дэлгүүр нээх ба зар нийтлэх платформ. 2022 онд 3 хүртэлх дэлгүүрийг үнэ төлбөргүй нээх, 11 төлбөрийн сонголт, худалдан авагч барааг хүлээн авч, кодоор баталгаажуулах хүртэл төлбөрийг түр барих боломжийг танилцуулсан [12]. Одоо зар, онцлох дэлгүүр, бэлгийн карт, хуваан төлөх хэсэгтэй [13].');
P('**Unegui.mn** — үл хөдлөх, автомашин, хувцас, ажлын байр зэрэг ангилалтай зарын сайт [14]. Зар нийтлэх, хайх нь хялбар боловч захиалга, үлдэгдэл, хүргэлтийн урсгалгүй тул худалдан авагч худалдагчтай шууд холбогддог.');
P('**AliExpress** — хил дамнасан олон улсын marketplace. Худалдан авагч барааг хүлээн авснаа баталгаажуулах хүртэл төлбөрийг нь платформ барьдаг (escrow); хүлээн авснаас хойш 15 хоногийн хамгаалалттай бөгөөд маргаан гаргаж болно [15][16].');
P('**Amazon** — олон улсын marketplace; тус платформын борлуулалтын 60-аас дээш хувийг бие даасан борлуулагчид бүрдүүлдэг [17]. Олон борлуулагчийг нэг платформд нэгтгэх загварын жишээ юм.');
table('Судалсан системүүдийн харьцуулалт', [1500, 2100, 2700, 2771], ['Систем', 'Төрөл', 'Онцлох шийдэл', 'Focus-д авсан санаа'], [
  ['Shoppy.mn', 'Дотоодын платформ', '«Ангилал» нэг товч, шүүлтүүр, хамтран ажиллах зам', 'Ангиллын нэг товч, шүүлтүүр, «Дэлгүүр нээх» ил зам'],
  ['Zary.mn', 'Дэлгүүр, зарын платформ', 'Үнэгүй дэлгүүр, хүлээн авахад баталгаажуулах код', 'Дэлгүүрийг өөрөө нээх, хүлээн авсныг баталгаажуулах'],
  ['Unegui.mn', 'Зарын сайт', 'Ангиллаар зар хайх', 'Ангиллын энгийн бүтэц; захиалгын урсгалыг бүтэн болгох'],
  ['AliExpress', 'Хил дамнасан marketplace', 'Төлбөр барих, «Confirm received», хамгаалалтын хугацаа', 'Хүлээн авсны дараа үнэлэх («include»)'],
  ['Amazon', 'Олон улсын marketplace', 'Бие даасан борлуулагчид нэг платформд', 'Олон дэлгүүрийн барааг нэг сагс, нэг захиалгад нэгтгэх'],
], { size: 20, boldFirst: true });
P('Ашиглах төвөгшлийг тоогоор харьцуулахын тулд нүүр, жагсаалт, барааны хуудсыг ижил дүрмээр (1440 × 900, хуудас ачаалсны дараа, гүйлгэлгүйгээр) хэмжив. Shoppy.mn, AliExpress-ийг 2026.11.29-нд, Focus-ийг 2026.12.14-нд хэмжсэн; сайтууд өөрчлөгддөг тул энэ нь тухайн үеийн зураглал юм.');
const m = METRICS;
table('Хуудасны элементийн тооны хэмжилт', [2000, 1500, 1350, 1600, 1221, 1400], ['Хуудас', 'Сайт', 'Control', 'Эхний дэлгэцэнд', 'Үг', 'DOM элемент'], [
  ['Нүүр', 'Shoppy.mn', '89', '42', '337', '1,180'], ['', 'AliExpress', '224', '35', '4,068', '3,840'], ['', '**Focus**', `**${m.home.controls}**`, `**${m.home.aboveFold}**`, `**${m.home.words}**`, `**${m.home.dom}**`],
  ['Жагсаалт', 'Shoppy.mn', '436', '109', '1,311', '3,949'], ['', 'AliExpress', '253', '44', '1,486', '2,069'], ['', '**Focus**', `**${m.list.controls}**`, `**${m.list.aboveFold}**`, `**${m.list.words}**`, `**${Number(m.list.dom).toLocaleString('en-US')}**`],
  ['Барааны хуудас', 'Shoppy.mn', '108', '74', '806', '907'], ['', 'AliExpress', '96', '16', '571', '1,088'], ['', '**Focus**', `**${m.product.controls}**`, `**${m.product.aboveFold}**`, `**${m.product.words}**`, `**${m.product.dom}**`],
], { size: 20 });
P(`Барааны хуудсанд Focus ${m.product.controls} control, ${m.product.words} үгтэй байгаа нь Shoppy.mn-ээс (108 control, 806 үг) ба AliExpress-ээс (96 control, 571 үг) эрс цөөн. Жагсаалтын хуудасны эхний дэлгэцэнд Focus-ийн control AliExpress-ээс олон (${m.list.aboveFold} ба 44) байгаа нь барааны карт бүр дээр сагслах товч байдагтай холбоотой.`);
sub('Зориуд оруулаагүй боломжууд');
P('Хямдрал, flash deal, купон, хадгалсан барааны жагсаалт, апп татах сурталчилгаа, чат зэрэг нь use case диаграмд байхгүй тул үндсэн горимд оруулаагүй. Эдгээрийг FOCUS_EXTRAS тохиргоогоор нуусан.');

// 5.3 ДЭЛГЭЦИЙН ЗОХИОМЖ
H2('5.3 Дэлгэцийн зохиомж');
P('Дэлгэцийн зохиомжийг гурван түвшинд гаргав: (1) use case бүрийн дэлгэцийн wireframe, (2) Figma дахь UI/UX дизайн, (3) ажиллаж буй системээс авсан хэрэгжсэн дэлгэц. Дараах зарчмыг баримтлав:');
bullets([
  '**Хикийн хууль** [6]: сонголт олон байх тусам шийдвэр удаашрах тул дэлгэц бүрийн control-ын тоог цөөлсөн.',
  '**Миллерийн 7 ± 2** [7]: нэг дэлгэцийн мэдээллийг 7-оос ихгүй бүлэгт хуваасан.',
  '**Нэг дэлгэц — нэг гол товч**, алдааг талбарын доор шууд тайлбарлах [8].',
  '**Mobile-first**: эхлээд 390 px өргөнтэй утсанд зориулж зохиогоод, дараа нь компьютерт өргөтгөсөн.',
]);
table('Дэлгэцийн жагсаалт (MOCK) ба use case', [800, 2800, 1300, 2000, 2171], ['MOCK', 'Дэлгэц', 'Use case', 'Хаяг', 'Control класс'], C.SCREENS.map((s) => [String(s[0]).padStart(2, '0'), s[1], s[2], s[3], s[4]]), { size: 19 });
table('Figma дахь дизайны файлууд', [2800, 6271], ['Файл', 'Агуулга'], [
  ['Focus UI\nfigma.com/design/6kz9xpECdLkQ3m18455p2f', 'Хэрэглэгч, борлуулагч, Admin-ы дэлгэцүүдийн UI дизайн («Screens» хуудас)'],
  ['Focus · Диаграм самбар\nfigma.com/design/k0TDOrSJCQiO9wn30Ou1oK', 'Бүх диаграм ба 17 wireframe'],
], { size: 20 });
sub('Wireframe (дэлгэцийн зохиомж)');
C.SCREENS.forEach(([no, name, uc]) => figure(`report/img/wf${String(no).padStart(2, '0')}.png`, `Wireframe MOCK${String(no).padStart(2, '0')} · ${name} (${uc})`, { w: 13, h: 10.6 }));
sub('Хэрэгжсэн дэлгэцүүд (mock-up)');
P('Доорх зургуудыг 76 бараа, 10 дэлгүүртэй жишээ өгөгдөл дээр ажиллаж буй системээс авав.');
[
  ['01', 'MOCK01 · Нүүр хуудас (UC1)'], ['02', 'MOCK02 · Барааны жагсаалт, шүүлтүүр (UC1)'], ['03', 'MOCK03 · Барааны дэлгэрэнгүй, үнэлгээ (UC1, UC3)'],
  ['04', 'MOCK04 · Бүртгүүлэх (UC2)'], ['05', 'MOCK05 · Сагс, дэлгүүрээр бүлэглэсэн (UC3)'], ['06', 'MOCK06 · Бараа захиалах: хаяг, төлбөр (UC4, 4a, 4b)'],
  ['16', 'MOCK17 · Дансаар шилжүүлэх (UC4b)'], ['07', 'MOCK07 · Миний захиалга (UC5, UC6)'], ['08', 'MOCK08 · Захиалгын дэлгэрэнгүй, хүлээн авах (UC6)'],
  ['09', 'MOCK09 · Бараа үнэлэх (UC6a)'], ['12a', 'MOCK12 · Дэлгүүр нээх (UC7)'], ['12', 'MOCK12 · Дэлгүүрийн тохиргоо (UC7)'],
  ['10', 'MOCK10 · Борлуулагчийн самбар'], ['11', 'MOCK11 · Бараа, үнэ, орлого (UC8–UC10)'], ['13', 'MOCK13 · Бараа нэмэх (UC8)'],
  ['17', 'MOCK16 · Борлуулагчийн захиалга (UC14)'], ['14', 'MOCK14 · Admin-ы самбар (UC11, UC13, UC15)'], ['15', 'MOCK15 · Ангилал (UC12)'],
].forEach(([file, text]) => figure(`report/img/screens/${file}.jpg`, text, { w: 15.5, h: 10.6 }));
sub('Утасны дэлгэц');
gallery([['report/img/screens/m-home.jpg', 'Нүүр'], ['report/img/screens/m-list.jpg', 'Жагсаалт'], ['report/img/screens/m-product.jpg', 'Барааны хуудас'], ['report/img/screens/m-orders.jpg', 'Миний захиалга']], 4, 8.2, 'Утасны дэлгэц (390 px): хэрэглэгч');
gallery([['report/img/screens/m-order.jpg', 'Захиалга, хүлээн авах'], ['report/img/screens/m-seller.jpg', 'Борлуулагчийн самбар'], ['report/img/screens/m-products.jpg', 'Борлуулагчийн бараа']], 3, 9.4, 'Утасны дэлгэц (390 px): захиалга ба борлуулагч');

// 5.4 ERD
H2('5.4 Объектын холбоосын диаграм - ERD');
P('ERD-г дэлгэцийн зохиомжоос гаргав: дэлгэц бүр дээр харуулах, бөглөх талбар бүрийг объект, атрибутад харгалзуулж, объектуудын холбоог тодорхойлсон. 17 дэлгэцээс 15 объект, id-ээс бусад 58 атрибутын 56 нь гарсан бөгөөд ADMIN-ы нууц үг, CART-ын үүссэн огноо хоёр нь дэлгэцэнд харагддаггүй ч системд хэрэгтэй. Дэлгэц бүрийн задаргааг docs/focus-screen-erd.pdf-д өгөв.');
land('diagrams/screen-erd-matrix.png', 'Дэлгэц (MOCK01–17) ↔ ERD объектын матриц');
land('focus-er-chen.png', 'Концепцын ERD (Chen тэмдэглэгээ): объект, атрибут, холбоо');
orient(false);
figure('diagrams/er.png', 'Физик ERD (crow’s foot): 15 хүснэгт, 21 гадаад түлхүүр', { h: 20 });
table('Объектуудын холбоо', [3200, 1100, 4771], ['Холбоо', 'Харьцаа', 'Тайлбар'], C.RELATIONS, { size: 20 });
P('Өгөгдлийн сан гуравдугаар хэвийн хэлбэрт ойролцоо [5]: давхардлыг FK-ээр арилгасан. ORDER_ITEM дахь барааны нэр, нэгж үнэ, DELIVERY дахь утас, хаягийг зориуд хуулж хадгалсан нь үнэ, хаяг дараа өөрчлөгдсөн ч захиалгын түүх өөрчлөгдөхгүй байх шаардлагаас үүдэлтэй. (order, store), (cart, product), (product, order) хосууд давхцахгүй байх хязгаарлалттай.');
sub('Өгөгдлийн сангийн хүснэгтүүдийн тодорхойлолт');
P('«†» тэмдэгтэй багана нь use case диаграмаас гадуурх нэмэлт боломжид зориулагдсан бөгөөд үндсэн горимд ашиглагдахгүй.');
for (const t of TABLES) {
  table(`${t.table} (${t.db}) — ${t.row}`, [2100, 1500, 900, 700, 3871], ['Багана', 'Төрөл', 'Түлхүүр', 'Null', 'Тайлбар'],
    t.columns.map((c) => [c.name, c.type, c.keys, c.null ? 'тийм' : '', c.text + (c.extra ? ' †' : '')]), { size: 18, boldFirst: true });
}

// 5.5 ACTIVITY
H2('5.5 Үйл ажиллагааны диаграм - Activity');
P('Activity диаграм нь use case-ийн урсгалыг оролцогч тус бүрийн swimlane-ээр харуулна: дугуй — эхлэл, төгсгөл; дөрвөлжин — үйлдэл; ромбо — шийдвэр. Эхлээд бүх use case-ийг холбосон нэгдсэн диаграмыг, дараа нь оролцогч, урсгал тус бүрийн диаграмыг өгөв.');
figure('diagrams/activity-overall.png', 'Нэгдсэн activity диаграм (UC1–UC15)');
P('Зочин нүүр хуудаснаас бараа хайж, шүүж үзнэ; бараа олдохгүй бол дахин хайна; бүртгүүлбэл Customer үүсч нэвтэрнэ.');
figure('diagrams/activity-guest.png', 'Activity: Зочин (UC1, UC2)', { h: 19 });
P('Захиалах урсгалд систем үлдэгдлийг хоёр удаа (сагслах, захиалах үед) шалгана. Дансаар шилжүүлэх захиалгыг Admin банкны хуулгатай тулгаж баталгаажуулна; хэрэглэгч төлөхөөсөө өмнө цуцалж болно.');
figure('diagrams/activity-customer-order.png', 'Activity: сагс, захиалга, төлбөр (UC3, UC4, UC5, UC15)');
P('Хэрэглэгч захиалгаа нээгээд цуцлах, эсвэл хүлээн авснаа баталгаажуулна; баталгаажуулсны дараа «include»-ийн дагуу үнэлгээний хэсэг нээгдэнэ.');
figure('diagrams/activity-customer-receive.png', 'Activity: цуцлах, хүлээн авах, үнэлэх (UC5, UC6, UC6a)', { h: 17 });
P('Admin дэлгүүрийг баталгаажуулсны дараа борлуулагч бараа, үнэ, бараа орлогоо хөтөлж, захиалгаа харж хүргэнэ.');
figure('diagrams/activity-seller.png', 'Activity: Борлуулагч (UC7–UC10, UC14)');
P('Admin самбараас хүлээгдэж буй дэлгүүр, шилжүүлгийг шийдвэрлэж, ангиллыг засна.');
figure('diagrams/activity-admin.png', 'Activity: Admin (UC11–UC13, UC15)', { h: 18 });

// 5.6 КЛАСС
H2('5.6 Шинжилгээний шатны класс диаграм');
P('Шинжилгээний шатанд классыг **Boundary** (дэлгэц), **Control** (use case-ийн урсгалыг зохицуулагч), **Entity** (хадгалагдах объект) гэж ангилна [1]. Boundary зөвхөн Control-той харьцаж, Entity-тэй шууд холбогдохгүй. Үндсэн use case бүрт болон 6a-д нэг Control класс харгалзана; 4a, 4b нь CheckoutController-т багтана.');
table('Control классууд', [2500, 900, 3600, 2071], ['Control класс', 'Use case', 'Үйлдэл (method)', 'Entity'], C.CONTROLS, { size: 19, boldFirst: true });
P('Хэрэгжүүлэлтэд Django-гийн view функцууд ба services.py модуль эдгээр Control классын үүргийг гүйцэтгэнэ.');
land('diagrams/control-guest.png', 'Boundary–Control–Entity: Зочин (UC1, UC2)');
land('diagrams/control-customer-order.png', 'Boundary–Control–Entity: сагс, захиалга (UC3, UC4)');
land('diagrams/control-customer-after.png', 'Boundary–Control–Entity: цуцлах, хүлээн авах, үнэлэх (UC5, UC6, UC6a)');
land('diagrams/control-seller.png', 'Boundary–Control–Entity: Борлуулагч (UC7–UC10, UC14)');
land('diagrams/control-admin.png', 'Boundary–Control–Entity: Admin (UC11–UC13, UC15)');
orient(false);
figure('diagrams/class.png', 'Entity классын диаграм (атрибут, үйлдэл, хамаарал, enumeration)');

// 5.7 ДАРААЛАЛ
H2('5.7 Шинжилгээний шатны дарааллын диаграм', true);
P('Дарааллын диаграм нь use case-ийн үндсэн урсгалын дагуу Actor → Boundary → Control → Entity хоорондын мессежийг цаг хугацааны дарааллаар харуулна. alt — нөхцөлт салаа, opt — заавал биш хэсэг, loop — давталт, critical — нэг transaction.');
C.SEQUENCES.forEach(([file, title, text], i) => {
  P(`**${title}.** ${text}`, { pageBreakBefore: i > 0 });
  figure(`diagrams/${file}.png`, `Дарааллын диаграм: ${title}`, { h: i ? 13.6 : 11.2 });
});

// 5.8 ТӨЛӨВ
H2('5.8 Төлөвийн диаграм');
P('Хэд хэдэн use case-ийн явцад төлөв нь өөрчлөгддөг объектуудад (ORDER, SUB_ORDER, STORE, PRODUCT) төлөвийн диаграм зурав.');
figure('diagrams/state-order.png', 'Төлөвийн диаграм: Order.payment_status', { h: 10 });
figure('diagrams/state-suborder.png', 'Төлөвийн диаграм: SubOrder.status', { h: 8 });
figure('diagrams/state-store.png', 'Төлөвийн диаграм: Store.status', { h: 7 });
figure('diagrams/state-product.png', 'Төлөвийн диаграм: Product.status', { h: 8 });
table('Төлбөрийн төлөвийн шилжилт (Order.payment_status)', [1800, 3200, 1600, 2471], ['Эхний төлөв', 'Үйл явдал', 'Шинэ төлөв', 'Дагалдах үйлдэл'], [
  ['—', 'placeOrder(), дансаар', 'PENDING', 'Үлдэгдэл хасах'],
  ['—', 'placeOrder(), бэлнээр', 'COD', 'Үлдэгдэл хасах'],
  ['PENDING', 'confirmTransfer() (Admin)', 'PAID', 'Борлуулалтад тооцох'],
  ['PENDING', 'cancelOrder(), эсвэл мэдэгдээгүй 24 цаг өнгөрвөл expireUnpaid()', 'FAILED', 'Үлдэгдэл буцаах, SubOrder цуцлах'],
  ['COD', 'бүх SubOrder-ыг хүлээн авсан', 'PAID', 'Борлуулалтад тооцох'],
  ['COD', 'cancelOrder() (бүх SubOrder PENDING)', 'FAILED', 'Үлдэгдэл буцаах'],
], { size: 20 });

// 5.9 ОБЪЕКТТОЙ ACTIVITY
H2('5.9 Үйл ажиллагааны объект бүхий диаграм');
P('Объект бүхий activity диаграм нь үйлдлүүдийн дунд ямар объект үүсч, ямар төлөвт шилжихийг харуулна. Объектыг тэгш өнцөгтөд «нэр : Класс», төлөвийг нь дөрвөлжин хаалтад бичив.');
figure('diagrams/objects-order.png', 'Объект бүхий activity: захиалгаас үнэлгээ хүртэл (UC3, UC4, UC15, UC14, UC6, UC6a)');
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
P('Бие даалтын ажлын хүрээнд олон дэлгүүрийн нэгдсэн цахим худалдааны «Focus» системийг use case-д суурилсан аргачлалаар шинжилж, зохиомжилж, Django дээр өгөгдлийн сантай холбон хэрэгжүүлэв. Системийн 15 use case, 3 «include» бүрэн ажиллаж байгааг 354 автомат тестээр баталгаажуулсан (2026.12.14).');
table('Зорилт ба гүйцэтгэл', [4200, 4871], ['Зорилт', 'Гүйцэтгэл'], [
  ['Ижил төстэй системийг судлах', 'Shoppy.mn, Zary.mn, Unegui.mn, AliExpress, Amazon; дэлгэцийн элементийн тоог харьцуулсан'],
  ['Шаардлага тодорхойлох', 'Use case диаграм, 15 use case-ийн тодорхойлолт (3 «include»-ийн хамт), 22 функцын, 8 функцын бус шаардлага'],
  ['Шинжилгээний диаграм', 'ERD, 6 activity, класс (16 control), 9 дарааллын, 4 төлөвийн, 3 объект бүхий activity'],
  ['Дэлгэцийн зохиомж', '17 wireframe, хэрэгжсэн дэлгэцүүд, утасны дэлгэц'],
  ['Хэрэгжүүлэлт', '15 хүснэгттэй Django веб систем, Tailwind CSS responsive дэлгэц'],
  ['Шалгалт, хэмжилт', '354 тест; нүүр ≈ 22–24 мс; барааны хуудас цөөн control, цөөн үгтэй'],
], { boldFirst: true });
sub('Гол шийдлүүд');
numbered([
  'Олон дэлгүүрийн барааг нэг сагс, нэг захиалгад нэгтгэж, дэлгүүр бүрээр SubOrder болгон хувааж хөтлөх.',
  'Үлдэгдлийг нэг transaction дотор хасаж (PostgreSQL дээр select_for_update мөрийг мөн түгжинэ), цуцлахад буцаах.',
  'Хүлээн авсныг баталгаажуулсны дараа л үнэлгээ бичих «include» урсгал.',
  'Дэлгэцийн зохиомжоос ERD, Control класс, тест хүртэл нэг дугаарлалтаар (MOCK, UC) мөшгөх.',
]);
sub('Хязгаарлалт ба цаашдын ажил');
bullets([
  'Дансаар шилжүүлсэн төлбөрийг банктай автоматаар тулгадаггүй тул QPay зэрэг төлбөрийн gateway холбох (туршилтын горим нь FOCUS_EXTRAS тохиргоонд бий).',
  'Буцаалт, маргаан шийдэх use case, SMS/и-мэйл мэдэгдэл нэмэх.',
  'PostgreSQL рүү шилжүүлж, бодит серверт байршуулах.',
  'Веб системийг PWA эсвэл native мобайл аппликейшн болгох.',
]);

// АШИГЛАСАН МАТЕРИАЛ
H1('АШИГЛАСАН МАТЕРИАЛ');
C.REFS.forEach((r) => add(new Paragraph({ numbering: { reference: 'refs', level: 0 }, alignment: AlignmentType.LEFT, spacing: { line: 312, after: 60 }, children: md(r) })));

// ХАВСРАЛТ
H1('ХАВСРАЛТ');
H2('Хавсралт А. Архитектур ба байршуулалт');
P('Систем нь Django-гийн MTV загвартай, сервер талд HTML үүсгэдэг (server-rendered) веб аппликейшн. Бизнес дүрэм services.py-д төвлөрсөн; production орчинд Docker Compose, gunicorn ашиглана.');
figure('diagrams/architecture.png', 'Давхаргат архитектур', { h: 12.5 });
figure('diagrams/deployment.png', 'Байршуулалтын диаграм', { h: 8 });
figure('diagrams/screens.png', 'Дэлгэцийн шилжилт: нэг control, олон дэлгэц', { h: 9 });

H2('Хавсралт Б. Backend түвшний дарааллын диаграм', true);
[['seqb-order', 'POST /checkout/ (UC4)'], ['seqb-payment', 'Шилжүүлгийг мэдэгдэх ба баталгаажуулах (UC4, UC15)'], ['seqb-cancel', 'Захиалга цуцлах (UC5, UC15)'], ['seqb-receive', 'Хүлээн авах ба үнэлэх (UC6, UC6a)']]
  .forEach(([file, text], i) => { if (i) orient(true); figure(`diagrams/${file}.png`, `Backend: ${text}`, { h: 14.6 }); });

H2('Хавсралт В. Кодын хэрэгжилт');
sub('Төслийн бүтэц');
code([
  'focus-django/',
  '├── focus/                 # settings.py, urls.py, wsgi.py',
  '├── market/                # үндсэн апп',
  '│   ├── models.py          # Entity: ORM хүснэгтүүд',
  '│   ├── services.py        # бизнес дүрэм: захиалах, цуцлах, төлбөр, үлдэгдэл',
  '│   ├── views_shop.py      # Зочин, Хэрэглэгч (UC1–UC6a)',
  '│   ├── views_account.py   # бүртгэл, нэвтрэлт (UC2, UC7)',
  '│   ├── views_seller.py    # Борлуулагч (UC7–UC10, UC14)',
  '│   ├── views_manage.py    # Admin (UC11–UC13, UC15)',
  '│   ├── decorators.py      # эрхийн шалгуур',
  '│   ├── templates/market/  # Boundary: дэлгэцүүд',
  '│   ├── migrations/        # өгөгдлийн сангийн өөрчлөлт',
  '│   └── tests/             # автомат тест',
  '├── theme/                 # Tailwind CSS эх файл',
  '└── docs/                  # диаграм, mock-up, тайлан',
]);
sub('Entity: дэлгүүрийн захиалга (SubOrder)');
code([
  'class SubOrder(models.Model):',
  '    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="sub_orders")',
  '    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="sub_orders")',
  '    sub_total = models.PositiveIntegerField("Барааны дүн")',
  '    delivery_fee = models.PositiveIntegerField("Хүргэлт", default=0)',
  '    commission = models.PositiveIntegerField("Шимтгэл", default=0)',
  '    payout = models.PositiveIntegerField("Дэлгүүрт очих", default=0)',
  '    status = models.CharField(max_length=10, choices=SubStatus.choices, default=SubStatus.PENDING)',
  '',
  '    class Meta:',
  '        constraints = [models.UniqueConstraint(fields=["order", "store"], name="uniq_order_store")]',
]);
sub('Control: захиалга үүсгэх (services.place_order, товчилсон)');
code([
  '@transaction.atomic',
  'def place_order(customer, groups_by_product, phone, address, ...):',
  '    products = {p.pk: p for p in Product.objects.select_for_update()',
  '                .select_related("store").filter(pk__in=groups_by_product.keys())}',
  '    per_store = {}',
  '    for pid, qty in groups_by_product.items():',
  '        p = products.get(pid)',
  '        if not p or p.status != ProductStatus.ACTIVE or p.store.status != StoreStatus.ACTIVE:',
  '            raise ServiceError("Сагсан дахь зарим бараа худалдаанаас хасагдсан байна.")',
  '        if qty < 1 or qty > p.stock:',
  '            raise ServiceError("Үлдэгдэл хүрэлцэхгүй байна.")',
  '        per_store.setdefault(p.store_id, []).append((p, qty))',
  '    order = Order.objects.create(customer=customer, phone=phone, address=address, ...)',
  '    for store_id, rows in per_store.items():      # дэлгүүр бүрээр нэг SubOrder',
  '        sub = SubOrder.objects.create(order=order, store=rows[0][0].store, ...)',
  '        Delivery.objects.create(sub_order=sub, phone=phone, address=order.address, ...)',
  '        for p, q in rows:',
  '            OrderItem.objects.create(sub_order=sub, product=p, name=p.name,',
  '                                     quantity=q, unit_price=p.price)',
  '            p.stock -= q',
  '            p.save(update_fields=["stock", "updated_at"])',
  '    Payment.objects.create(order=order, amount=order.total_amount, method=payment_method)',
  '    return order',
]);
sub('Эрхийн шалгалт (decorators.py)');
code([
  'customer_required = _guard(lambda u: hasattr(u, "customer"), ...)',
  'seller_required   = _guard(lambda u: hasattr(u, "seller"), ...)',
  'staff_required    = _guard(lambda u: u.is_staff, "Зөвхөн админд нээлттэй.", ..., "market:manage_login")',
]);

H2('Хавсралт Г. Тест ба гүйцэтгэлийн хэмжилт');
P('`manage.py test market` командаар 2026.12.14-нд 354 тест ажиллаж, бүгд амжилттай (OK) болсон. Тэдгээрээс test_diagram.py нь use case бүрийг дор хаяж нэг тестээр шалгана.');
table('Тестийн гол файлууд', [3000, 6071], ['Файл', 'Шалгах зүйл'], [
  ['test_diagram.py', 'Use case диаграмын 15 use case (Зочин, Хэрэглэгч, Борлуулагч, Admin)'],
  ['test_services.py', 'Захиалга, үлдэгдэл, цуцлалт, төлбөр, үнэлгээ'],
  ['test_views.py', 'Дэлгэцийн хариу, эрхийн хяналт'],
  ['test_core_mode.py', 'Диаграмд нийцсэн үндсэн горим'],
], { boldFirst: true });
table('Хуудасны хариу өгөх хугацаа (локал сервер, 5 удаагийн хэмжилт)', [3000, 3000, 3071], ['Хуудас', 'Хугацаа, мс', 'HTML хэмжээ, KB'], [
  ['Нүүр /', '21.9 – 23.8', '128'], ['Жагсаалт /products/', '10.8 – 11.2', '130'], ['Барааны хуудас /p/14/', '7.6 – 7.8', '57'], ['Бүртгүүлэх /register/', '1.3 – 1.6', '8'],
], { boldFirst: true });

flush();

// ====================================================================================================
// Нүүр, урьд хэсэг
const center = (text, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 60 }, children: [new TextRun({ text, font: FONT, size: o.size || 28, bold: o.bold })] });
const sig = (label, value) => new Paragraph({
  tabStops: [{ type: TabStopType.LEFT, position: 4300 }], spacing: { before: 200, after: 40 },
  children: [new TextRun({ text: label, font: FONT, size: 26, bold: true }), new TextRun({ children: [new Tab(), value], font: FONT, size: 26 })],
});
const cover = [
  center('ШИНЖЛЭХ УХААН ТЕХНОЛОГИЙН ИХ СУРГУУЛЬ', { bold: true, after: 20 }),
  center('МЭДЭЭЛЭЛ, ХОЛБООНЫ ТЕХНОЛОГИЙН СУРГУУЛЬ', { bold: true, after: 500 }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(path.join(REPORT, 'img/shutis.png')), transformation: { width: 80, height: 150 }, altText: { title: 'ШУТИС', description: 'ШУТИС-ийн лого', name: 'shutis' } })] }),
  center('БИЕ ДААЛТЫН АЖЛЫН ТАЙЛАН', { size: 36, bold: true, after: 240 }),
  center('Мобайл програмчлал (F.CSM317)', { size: 30, bold: true }),
  center('2026–2027 оны хичээлийн жил', { size: 26, after: 700 }),
  center('Сэдэв: «Focus» — олон дэлгүүрийн нэгдсэн цахим худалдааны систем', { bold: true }),
  center('(Use case-д суурилсан шинжилгээ, зохиомж ба хэрэгжүүлэлт)', { size: 24, after: 1600 }),
  sig('Шалгасан багш:', 'Ч.Даариймаа'),
  sig('Гүйцэтгэсэн:', 'Отгон-Эрдэнэ'),
  sig('Лабораторийн цаг:', '1-7 пар'),
  new Paragraph({ spacing: { before: 900 }, children: [] }),
  center('УЛААНБААТАР ХОТ', { bold: true, after: 20 }),
  center('2026 ОН', { bold: true, after: 0 }),
];

const frontTitle = (text, first) => new Paragraph({ pageBreakBefore: !first, alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun({ text, font: FONT, size: 28, bold: true })] });
const listEntry = (e) => new Paragraph({
  tabStops: [{ type: TabStopType.RIGHT, position: PORTRAIT_W, leader: LeaderType.DOT }], spacing: { line: 276, after: 40 }, indent: { left: 0, right: 0 },
  children: [new InternalHyperlink({ anchor: e.id, children: [new TextRun({ children: [e.title, new Tab(), String(PAGES[e.id] ?? 0)], font: FONT, size: 22 })] })],
});
const ABBR = [
  ['BCE', 'Boundary–Control–Entity: шинжилгээний классын гурван төрөл'], ['COD', 'Cash on delivery: барааг хүргэж ирэхэд бэлнээр төлөх'],
  ['CSRF', 'Cross-site request forgery: өөр сайтаас хуурамч хүсэлт илгээх халдлага'], ['DOM', 'Document Object Model: хуудасны элементүүдийн мод бүтэц'],
  ['ERD', 'Entity Relationship Diagram: объектын холбоосын диаграм'], ['FK / PK / UQ', 'Гадаад / анхдагч / давхцахгүй түлхүүр'],
  ['FR / NFR', 'Функцын / функцын бус шаардлага'], ['MOCK', 'Дэлгэцийн зохиомжийн дугаар'], ['MTV', 'Model–Template–View: Django-гийн архитектур'],
  ['ORM', 'Object-Relational Mapping'], ['UC', 'Use case: хэрэглээний тохиолдол'], ['UI / UX', 'Хэрэглэгчийн интерфейс / хэрэглэгчийн туршлага'],
  ['UML', 'Unified Modeling Language'],
];
const preface = [];
{
  const push = (...e) => preface.push(...e.flat());
  push(frontTitle('ХУРААНГУЙ', true));
  [
    'Энэхүү ажилд олон дэлгүүрийн барааг нэг дороос захиалах «Focus» веб системийг use case-д суурилсан аргачлалаар шинжилж, зохиомжилж, хэрэгжүүлэв. Зочин, Хэрэглэгч, Борлуулагч, Admin гэсэн 4 оролцогчийн 15 use case, 3 «include» хамаарлыг тодорхойлж, ERD, activity, класс, дарааллын, төлөвийн, объект бүхий activity диаграм гаргав.',
    'Системийг Python, Django 4.2, Tailwind CSS, SQLite ашиглан, сервер талдаа HTML үүсгэдэг веб аппликейшн хэлбэрээр бүтээж, 15 хүснэгттэй өгөгдлийн сантай холбов. Дэлгэцийн зохиомжийг 17 wireframe болон хэрэгжсэн дэлгэцийн зургаар харуулав. Use case бүрийг дор хаяж нэг тестээр шалгасан бөгөөд нийт 354 автомат тест амжилттай ажилласан.',
  ].forEach((t) => push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 80 }, indent: { firstLine: 567 }, children: md(t) })));
  push(new Paragraph({ spacing: { before: 160 }, children: md('**Түлхүүр үг:** цахим худалдаа, marketplace, use case, ERD, UML, Django, mobile-first') }));
  push(frontTitle('ГАРЧИГ'));
  push(new TableOfContents('Гарчиг', {
    hyperlink: true, headingStyleRange: '1-3',
    cachedEntries: headings.map((h) => ({ title: h.title, level: h.level, page: PAGES[h.id] ?? 0, href: h.id })),
  }));
  push(frontTitle('ЗУРГИЙН ЖАГСААЛТ'));
  push(figures.map(listEntry));
  push(frontTitle('ХҮСНЭГТИЙН ЖАГСААЛТ'));
  push(tableList.map(listEntry));
  push(frontTitle('ТОВЧИЛСОН ҮГИЙН ЖАГСААЛТ'));
  push(new Table({
    width: { size: PORTRAIT_W, type: WidthType.DXA }, columnWidths: [1900, 7171],
    rows: ABBR.map(([a, b]) => new TableRow({ children: [cell(a, 1900, { bold: true }), cell(b, 7171)] })),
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
  creator: 'Отгон-Эрдэнэ', title: 'Focus — бие даалтын ажлын тайлан', description: 'F.CSM317 Мобайл програмчлал',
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
