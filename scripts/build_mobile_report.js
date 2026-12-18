// F.CSM317 «Мобайл програмчлал» бие даалтын тайлан. Бүтэц нь удирдамжийн 2-р хуудасны 11 бүлэг.
//   NODE_PATH=<docx, sharp суусан node_modules> node scripts/build_mobile_report.js
//   гарчгийн хуудасны дугаарыг бөглөх: .venv эсвэл pypdf-тэй python scripts/mobile_report_pages.py, дараа нь дахин ажиллуулна.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  AlignmentType, HeadingLevel, LevelFormat, Footer, PageNumber, Bookmark, TableOfContents, TabStopType, Tab, VerticalAlign,
} = require('docx');
const sharp = require('sharp');

const ROOT = path.join(__dirname, '..');
const APP = path.join(ROOT, 'focus_app');
const REPORT = path.join(ROOT, 'docs/report');
const OUT = path.join(REPORT, 'focus-mobile-tailan-F.CSM317.docx');
const WORK = path.join(REPORT, 'mobile');
const PAGES_FILE = path.join(WORK, 'pages.json');
const PAGES = fs.existsSync(PAGES_FILE) ? JSON.parse(fs.readFileSync(PAGES_FILE, 'utf8')) : {};
fs.mkdirSync(WORK, { recursive: true });

const FONT = 'Times New Roman', MONO = 'Courier New', TEXT_W = 9071, PX = 37.795;
const body = [];
const add = (...e) => body.push(...e.flat());
const headings = [];
let figureNo = 0, tableNo = 0;

const run = (text, o = {}) => new TextRun({ text, font: FONT, size: 24, ...o });
const heading = (level, title) => {
  const id = `h${headings.length + 1}`;
  headings.push({ id, level, title });
  add(new Paragraph({
    heading: level === 1 ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2,
    keepNext: true,
    children: [new Bookmark({ id, children: [new TextRun(title)] })],
  }));
};
const H1 = (t) => heading(1, t);
const H2 = (t) => heading(2, t);
const P = (text, o = {}) => add(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 80 }, indent: { firstLine: 567 }, children: [run(text)], ...o }));
const sub = (text) => add(new Paragraph({ keepNext: true, spacing: { before: 160, after: 80 }, children: [run(text, { bold: true })] }));
const bullets = (items) => items.forEach((t) => add(new Paragraph({ numbering: { reference: 'bul', level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: 336, after: 40 }, children: [run(t)] })));
let lists = 0;
const numbered = (items) => {
  const reference = `num${++lists}`;
  items.forEach((t) => add(new Paragraph({ numbering: { reference, level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: 336, after: 40 }, children: [run(t)] })));
};

const border = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const borders = { top: border, bottom: border, left: border, right: border };
const table = (title, widths, head, rows, size = 22) => {
  add(new Paragraph({ keepNext: true, spacing: { before: 160, after: 80 }, children: [run(`Хүснэгт ${++tableNo}. ${title}`)] }));
  const cell = (text, w, isHead) => new TableCell({
    borders, width: { size: w, type: WidthType.DXA }, margins: { top: 60, bottom: 60, left: 100, right: 100 },
    verticalAlign: VerticalAlign.CENTER,
    shading: isHead ? { type: ShadingType.CLEAR, fill: 'D9D9D9', color: 'auto' } : undefined,
    children: [new Paragraph({ children: [run(String(text), { size, bold: isHead })] })],
  });
  add(new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [head, ...rows].map((r, i) => new TableRow({ tableHeader: i === 0, cantSplit: true, children: r.map((c, j) => cell(c, widths[j], i === 0)) })),
  }));
  add(new Paragraph({ spacing: { after: 60 }, children: [] }));
};

// ------------------------------------------------------------------ зураг
const imageRun = (file, maxW, maxH, alt) => {
  const data = fs.readFileSync(file);
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  const k = Math.min((maxW * PX) / w, (maxH * PX) / h);
  return new ImageRun({ type: 'png', data, transformation: { width: Math.round(w * k), height: Math.round(h * k) }, altText: { title: alt, description: alt, name: path.basename(file) } });
};
const caption = (text) => add(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 40, after: 200 }, children: [run(`Зураг ${++figureNo}. ${text}`)] }));
const figure = (file, text, maxW = 16, maxH = 20) => {
  add(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 }, children: [imageRun(file, maxW, maxH, text)] }));
  caption(text);
};
const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const noBorders = { top: none, bottom: none, left: none, right: none };
const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
/// Дэлгэцийн зургууд гурваар зэрэгцэнэ: [нэр, тайлбар, (дээрээс нь хэдэн хувиар тайрах)].
const screens = (items, text) => {
  const colW = Math.floor(TEXT_W / 3);
  const cells = items.map(([name, label]) => new TableCell({
    borders: noBorders, width: { size: colW, type: WidthType.DXA }, margins: { top: 40, bottom: 40, left: 60, right: 60 },
    children: name ? [
      new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, border: { top: thin, bottom: thin, left: thin, right: thin }, children: [imageRun(path.join(WORK, `${name}.png`), 4.7, 10.2, label)] }),
      new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 60 }, children: [run(label, { size: 20 })] }),
    ] : [new Paragraph({ children: [] })],
  }));
  while (cells.length < 3) cells.push(new TableCell({ borders: noBorders, width: { size: colW, type: WidthType.DXA }, children: [new Paragraph({ children: [] })] }));
  add(new Table({ width: { size: colW * 3, type: WidthType.DXA }, columnWidths: [colW, colW, colW], rows: [new TableRow({ cantSplit: true, children: cells })] }));
  caption(text);
};

// ------------------------------------------------------------------ код: эх файлаас шууд авна
const snippet = (file, start, lines, title) => {
  const src = fs.readFileSync(path.join(APP, file), 'utf8').split('\n');
  const i = src.findIndex((l) => l.includes(start));
  if (i < 0) throw new Error(`snippet not found: ${file} ${start}`);
  add(new Paragraph({ keepNext: true, spacing: { before: 160, after: 60 }, children: [run(`${title} (${file})`, { bold: true })] }));
  // lines = 0 бол эхэлсэн догол мөртэй «}» хүртэл авна
  const close = `${' '.repeat(src[i].length - src[i].trimStart().length)}}`;
  const part = src.slice(i, lines ? i + lines : src.indexOf(close, i) + 1);
  const indent = Math.min(...part.filter((l) => l.trim()).map((l) => l.length - l.trimStart().length));
  part.forEach((l, k) => add(new Paragraph({
    keepLines: true, keepNext: k < part.length - 1,
    shading: { type: ShadingType.CLEAR, fill: 'F2F2F2', color: 'auto' },
    spacing: { line: 228, after: 0 },
    children: [new TextRun({ text: l.slice(indent) || ' ', font: MONO, size: 16 })],
  })));
  add(new Paragraph({ spacing: { after: 60 }, children: [] }));
};

// ====================================================================================================
async function prepareImages() {
  const src = path.join(APP, 'docs_screens');
  for (const f of fs.readdirSync(src).filter((x) => x.endsWith('.png') && !x.startsWith('zz'))) {
    const { width, height } = await sharp(path.join(src, f)).metadata();
    await sharp(path.join(src, f)).extract({ left: 0, top: 0, width, height: Math.min(height, 1688) }).toFile(path.join(WORK, f));
  }
  // урт дэлгэцийн доод хэсгийг тусад нь
  const cut = async (from, to, top) => {
    const { width, height } = await sharp(path.join(src, from)).metadata();
    await sharp(path.join(src, from)).extract({ left: 0, top, width, height: Math.min(1688, height - top) }).toFile(path.join(WORK, to));
  };
  await cut('11-checkout.png', 'checkout-address.png', 900);
  await cut('11-checkout.png', 'checkout-pay.png', 1900);
  await cut('26-admin-home.png', 'admin-payments.png', 1000);
  await cut('26-admin-home.png', 'admin-charts.png', 2040);
}

function content() {
  // ---------------------------------------------------------------- 2
  H1('2. Бие даалтын ажлын үндэслэл, зорилго, зорилт');
  H2('2.1 Үндэслэл');
  P('Монголд жижиг дэлгүүрүүдийн ихэнх нь барааныхаа зураг, үнийг сошиал сүлжээнд нийтэлж, захиалгыг чатаар авдаг. Худалдан авагч хэд хэдэн дэлгүүрээс бараа авахын тулд дэлгүүр бүртэй тусад нь харилцаж, тус тусад нь төлбөр шилжүүлж, захиалгынхаа явцыг өөрөө мөшгөх шаардлагатай болдог. Борлуулагчийн хувьд үлдэгдэл, захиалга, хүргэлтийн мэдээлэл нэг дор байдаггүй.');
  P('Худалдан авалтын ихэнх нь гар утсаар хийгддэг тул энэ асуудлыг мобайл аппликейшнаар шийдэх нь зүйтэй. Өмнө нь Django дээр хөгжүүлсэн «Focus» олон дэлгүүрийн вэб системийн үндсэн боломжуудыг энэ ажлаар Flutter ашиглан Dart хэл дээр мобайл аппликейшн болгон хэрэгжүүллээ.');
  H2('2.2 Зорилго');
  P('Олон дэлгүүрийн барааг нэг сагсаар захиалж, захиалгаа хянах боломжтой, өөрийн өгөгдлийн сантай мобайл аппликейшныг UI/UX дизайны дагуу хөгжүүлэх.');
  H2('2.3 Зорилтууд');
  numbered([
    'Мобайл аппликейшн хөгжүүлэх арга, технологийн онолыг судлах.',
    'Дотоод, гадаадын ижил төстэй аппликейшнуудыг судалж, өөрийн шийдлийг тодорхойлох.',
    'Хэрэглэгчийн шаардлага, функцын болон функцын бус шаардлагыг тодорхойлох.',
    'UI/UX дизайны дагуу дэлгэцүүдийг Dart хэл дээр бичих.',
    'Аппликейшныг SQLite өгөгдлийн сантай холбож, бизнесийн дүрмийг хэрэгжүүлэх.',
    'Use case бүрийг тестээр шалгаж, үр дүнг баримтжуулах.',
  ]);

  // ---------------------------------------------------------------- 3
  H1('3. Сэдвийн онолын судалгаа, ижил төстэй аппликейшнуудын судалгаа');
  H2('3.1 Мобайл аппликейшн хөгжүүлэх хандлага');
  P('Мобайл аппликейшныг үндсэндээ гурван аргаар хөгжүүлдэг. Native хөгжүүлэлтэд платформ бүрд тусад нь (Android дээр Kotlin, iOS дээр Swift) код бичдэг тул төхөөрөмжийн боломжийг бүрэн ашиглах боловч хоёр дахин их ажил гардаг. Вэб болон PWA арга нэг кодоор бүх төхөөрөмжид ажиллах боловч хөтчөөс хамааралтай. Cross-platform арга нэг эх кодоос хэд хэдэн платформын аппликейшн угсардаг [1].');
  table('Хөгжүүлэлтийн хандлагын харьцуулалт', [1900, 2400, 2350, 2421], ['Хандлага', 'Хэл, хэрэгсэл', 'Давуу тал', 'Сул тал'], [
    ['Native', 'Kotlin, Swift', 'Хурд, төхөөрөмжийн бүх боломж', 'Платформ бүрд тусдаа код'],
    ['Вэб, PWA', 'HTML, CSS, JavaScript', 'Суулгах шаардлагагүй, нэг код', 'Хөтчийн хязгаарлалт'],
    ['Cross-platform', 'Flutter (Dart), React Native', 'Нэг код, олон платформ', 'Зарим боломжид нэмэлт сан хэрэгтэй'],
  ]);
  H2('3.2 Flutter ба Dart');
  P('Flutter бол Google-ийн нээлттэй эхийн UI framework бөгөөд нэг эх кодоос Android, iOS, вэб болон компьютерын аппликейшн угсардаг [1][2]. Интерфэйсийг widget гэж нэрлэх жижиг хэсгүүдээс угсардаг. Төлөв өөрчлөгдөхөд widget дахин зурагдаж, дэлгэц шинэчлэгдэнэ. Dart нь статик төрөлтэй, null safety-тэй, async, await бүхий асинхрон програмчлалтай хэл юм [3]. Нэг эх кодоор хоёр үндсэн үйлдлийн системийг дэмждэг тул энэ ажилд Flutter-ийг сонгосон.');
  H2('3.3 Дотоод өгөгдлийн сан SQLite');
  P('SQLite нь тусдаа сервер шаарддаггүй, өгөгдлөө нэг файлд хадгалдаг реляц өгөгдлийн сан бөгөөд мобайл аппликейшнд түгээмэл ашиглагддаг [4]. Flutter дээр sqflite сангаар хандана [5]. Вэб хөтөч дээр sqflite_common_ffi_web сан WebAssembly хэлбэрийн SQLite-ийг ажиллуулдаг [6]. Гадаад түлхүүр, transaction дэмждэг тул захиалга үүсгэх, үлдэгдэл хасах үйлдлийг бүхэлд нь амжилттай эсвэл бүхэлд нь буцаах боломжтой.');
  H2('3.4 Мобайл UI/UX зарчим');
  P('Material Design нь мобайл интерфэйсийн бүрэлдэхүүн, зай хэмжээ, навигацийн зөвлөмж өгдөг [7]. Гол цэсийг дэлгэцийн доод хэсэгт эрхий хуруунд ойр байрлуулах, товч болон дарах талбайг хангалттай том байлгах, нэг дэлгэцэд нэг гол үйлдлийг тодотгох, алдааг ойлгомжтой үгээр тайлбарлах зарчмыг баримтална.');
  H2('3.5 Ижил төстэй аппликейшнуудын судалгаа');
  P('Дотоодын Shoppy.mn, Zary.mn, Unegui.mn, гадаадын AliExpress, Amazon платформыг авч үзэв. Shoppy.mn нь бараанаас гадна тасалбар, купон, үйлчилгээ зэрэг олон төрлийн бүтээгдэхүүнтэй бөгөөд App Store дээр аппликейшнтэй [8]. Zary.mn нь дэлгүүр нээх, зар нийтлэх платформ [9]. Unegui.mn нь зарын сайт, аппликейшн бөгөөд захиалга, үлдэгдлийн урсгалгүй тул худалдан авагч худалдагчтай шууд холбогддог [10]. AliExpress нь хил дамнасан marketplace бөгөөд хүлээн авснаа баталгаажуулах хүртэл төлбөрийг платформ барьдаг [11]. Amazon нь бие даасан олон борлуулагчийг нэг платформд нэгтгэдэг [12].');
  table('Ижил төстэй аппликейшнуудын харьцуулалт', [1600, 2100, 2500, 2871], ['Аппликейшн', 'Төрөл', 'Анхаарах боломж', 'Focus апп-д авсан санаа'], [
    ['Shoppy.mn', 'Дотоодын худалдааны платформ', 'Ангилал, шүүлтүүр, баялаг сонголт', 'Ангиллын дэлгэц, үнэ ба үлдэгдлээр шүүх'],
    ['Zary.mn', 'Дэлгүүр, зарын платформ', 'Өөрөө дэлгүүр нээх, кодоор хүлээн авах', 'Борлуулагч өөрөө бүртгүүлж дэлгүүр нээх'],
    ['Unegui.mn', 'Зарын сайт, аппликейшн', 'Ангиллаар хайх энгийн бүтэц', 'Захиалгын урсгалыг бүтэн болгох'],
    ['AliExpress', 'Хил дамнасан marketplace', 'Хүлээн авснаа баталгаажуулах', 'Хүлээн авсны дараа үнэлгээ бичих'],
    ['Amazon', 'Олон улсын marketplace', 'Олон борлуулагч нэг дор', 'Олон дэлгүүрийг нэг сагсанд нэгтгэх'],
  ], 20);
  P('Судалгаанаас харахад дотоодын платформуудад дэлгүүр бүр тусдаа захиалга үүсгэх эсвэл зөвхөн зар харуулах хэлбэр нийтлэг байна. Иймд олон дэлгүүрийн барааг нэг удаагийн захиалга, нэг төлбөрөөр авч, дэлгүүр бүрийн хүргэлтийг тусад нь хянах шийдлийг гол ялгаа болгон сонгосон.');

  // ---------------------------------------------------------------- 4
  H1('4. Сэдвийн ерөнхий танилцуулга болон бусад сэдвээс юугаар ялгаатай тухай');
  H2('4.1 Ерөнхий танилцуулга');
  P('Focus нь олон дэлгүүрийг нэгтгэсэн цахим худалдааны мобайл аппликейшн юм. Зочин бараа хайж үзэж, бүртгүүлнэ. Хэрэглэгч сагсандаа бараа цуглуулж захиалж, хүлээн авснаа баталгаажуулж, үнэлгээ бичнэ. Борлуулагч дэлгүүрээ нээж, бараа, үнэ, орлогоо бүртгэж, ирсэн захиалгаа харна. Admin дэлгүүр баталгаажуулж, ангилал засаж, төлбөр баталгаажуулж, борлуулалтын статистик харна. Нийт 15 use case, 3 «include» use case хамаарна (Зураг 1) [13].');
  figure(path.join(ROOT, 'docs/focus-usecase-diagram.png'), 'Системийн use case диаграм', 16, 20);
  H2('4.2 Бусад сэдвээс ялгаатай тал');
  numbered([
    'Олон дэлгүүрийн барааг нэг сагсанд хийж, нэг удаа захиалж төлнө. Захиалга дэлгүүр бүрээр дэд захиалга болон хуваагдаж, хүргэлтийн үнэ, төлөв тус тусдаа хөтлөгдөнө.',
    'Дэлгүүрийг Admin баталгаажуулсны дараа л бараа нь худалдан авагчид харагдана.',
    'Үнэлгээг зөвхөн тухайн барааг захиалж, хүлээн авсан хэрэглэгч нэг удаа бичнэ.',
    'Үлдэгдэл захиалга өгөх үед нэг transaction дотор хасагдаж, цуцлахад буцаж нэмэгдэнэ.',
    'Дөрвөн төрлийн хэрэглэгчийн ажлыг нэг аппликейшнд эрхээр нь ялгаж харуулна.',
    'Мэдээллээ төхөөрөмж дээрх өөрийн өгөгдлийн санд хадгалдаг тул сервергүйгээр туршиж үзэх боломжтой. Барааны зургийг интернэтээс татдаг.',
  ]);

  // ---------------------------------------------------------------- 5
  H1('5. Хэрэглэгчийн шаардлага (User requirements)');
  P('Аппликейшныг дөрвөн төрлийн хэрэглэгч ашиглана. Тэдгээрийн хэрэгцээ, зорилгыг доор тодорхойлов.');
  table('Хэрэглэгчийн төрөл, хэрэгцээ, зорилго', [1700, 4200, 3171], ['Төрөл', 'Хэрэгцээ', 'Зорилго'], [
    ['Зочин', 'Бүртгэлгүйгээр бараа, дэлгүүр хайж үзэх, бүртгүүлэх', 'Юу зарагдаж байгааг хурдан мэдэх'],
    ['Хэрэглэгч', 'Бараа сагслах, захиалах, захиалгаа цуцлах, хүлээн авснаа баталгаажуулах, үнэлэх', 'Олон дэлгүүрээс нэг дор, ойлгомжтой авах'],
    ['Борлуулагч', 'Дэлгүүр нээж тохируулах, бараа нэмж засах, үнэ шинэчлэх, орлого авах, захиалга харах', 'Бараагаа зарж, үлдэгдэл, захиалгаа нэг дороос хянах'],
    ['Admin', 'Дэлгүүр баталгаажуулж хаах, ангилал засах, төлбөр баталгаажуулах, статистик харах', 'Платформыг найдвартай байлгах'],
  ]);

  // ---------------------------------------------------------------- 6
  H1('6. Функцын шаардлага (Functional Requirements)');
  P('Функцын шаардлагыг use case бүртэй нь холбон Хүснэгт ' + (tableNo + 1) + '-т жагсаав.');
  table('Функцын шаардлага', [800, 800, 5500, 1971], ['№', 'UC', 'Шаардлага', 'Хэрэглэгч'], [
    ['FR1', 'UC1', 'Бараа, дэлгүүрийг нэрээр хайж, ангилал, үнэ, үлдэгдлээр шүүж, эрэмбэлнэ', 'Зочин'],
    ['FR2', 'UC2', 'Нэр, утасны дугаар, нууц үгээр бүртгүүлж, нэвтэрнэ; давхардсан дугаарыг татгалзана', 'Зочин'],
    ['FR3', 'UC3', 'Сагсанд бараа нэмж, тоог өөрчилж, хасна; тоо үлдэгдлээс хэтрэхгүй', 'Хэрэглэгч'],
    ['FR4', 'UC4', 'Сагсны барааг захиалж, захиалгыг дэлгүүр бүрээр хуваана', 'Хэрэглэгч'],
    ['FR5', '4a', 'Хүргэлтийн хаяг, холбоо барих утас оруулна', 'Хэрэглэгч'],
    ['FR6', '4b', 'Дансаар шилжүүлэх эсвэл хүргэлтээр бэлнээр төлөхийг сонгоно', 'Хэрэглэгч'],
    ['FR7', 'UC5', 'Төлөгдөөгүй захиалгыг цуцалж, үлдэгдлийг буцаана', 'Хэрэглэгч'],
    ['FR8', 'UC6', 'Дэлгүүр бүрийн бараагаа хүлээн авснаа баталгаажуулна', 'Хэрэглэгч'],
    ['FR9', '6a', 'Хүлээн авсан барааг 1-5 одоор үнэлж, сэтгэгдэл бичнэ', 'Хэрэглэгч'],
    ['FR10', 'UC7', 'Дэлгүүр нээж, нэр, тайлбар, утас, хүргэлтийн үнийг тохируулна', 'Борлуулагч'],
    ['FR11', 'UC8', 'Бараа нэмж, засаж, нууж, устгана; захиалгад орсон барааг устгахгүй, нууна', 'Борлуулагч'],
    ['FR12', 'UC9', 'Барааны үнийг шинэчилнэ', 'Борлуулагч'],
    ['FR13', 'UC10', 'Бараа орлого авч үлдэгдлийг нэмэгдүүлж, түүхийг харна', 'Борлуулагч'],
    ['FR14', 'UC14', 'Төлөгдсөн болон бэлнээр авах захиалгыг хаягтай нь харна', 'Борлуулагч'],
    ['FR15', 'UC11', 'Дэлгүүрийг баталгаажуулж, хаана', 'Admin'],
    ['FR16', 'UC12', 'Ангилал, дэд ангилал нэмж, засна', 'Admin'],
    ['FR17', 'UC13', 'Нийт борлуулалт, 7 хоногийн явц, ангилал ба дэлгүүрийн үзүүлэлтийг харна', 'Admin'],
    ['FR18', 'UC15', 'Дансаар шилжүүлсэн төлбөрийг шалгаж баталгаажуулна', 'Admin'],
  ], 20);

  // ---------------------------------------------------------------- 7
  H1('7. Функцын бус шаардлага (Non-Functional Requirements)');
  P('Шаардлага бүрийн хажууд аппликейшнд хэрхэн хэрэгжүүлснийг, дутуу байгаа зүйлийг мөн тэмдэглэв.');
  table('Функцын бус шаардлага', [1700, 3500, 3871], ['Ангилал', 'Шаардлага', 'Хэрэгжилт'], [
    ['Performance', 'Дэлгэц гацалтгүй, 2 секундийн дотор нээгдэх', 'Өгөгдлийг төхөөрөмжийн SQLite-ээс шууд уншина. Хугацааны хэмжилт хийгээгүй'],
    ['Security', 'Нууц үгийг ил хадгалахгүй; эрхээр нь дэлгэц ялгах', 'Нууц үгийг давстай, давталттай SHA-256 хэшээр хадгална. Асуулгад параметр ашиглана. Төрөл бүрийн хэрэглэгчид өөрийн цэс харагдана. Өгөгдлийн санг шифрлээгүй'],
    ['Compatibility', 'Android, iOS дэмжих', 'Flutter-ийн Android, iOS төсөл үүсгэсэн. Одоогоор вэб (Chrome) дээр утасны хэмжээгээр туршсан, утсан дээр угсарч туршаагүй'],
    ['Scalability', 'Олон хэрэглэгч зэрэг ашиглах', 'Өгөгдөл төхөөрөмж бүрд тусдаа тул одоогоор хуваалцахгүй. Services давхаргыг серверийн API-гаар сольж өргөтгөнө'],
    ['UI/UX', 'Утсанд тохирсон, нэг загвартай, монгол хэлтэй', 'Focus системийн өнгө, карт, товчны загварыг баримтална. Доод цэс, ойлгомжтой алдааны мэдээлэл, баталгаажуулах асуулттай'],
  ], 20);

  // ---------------------------------------------------------------- 8
  H1('8. Гаргасан үр дүнгийн зураг, кодын хэрэгжилт, тайлбар');
  H2('8.1 Аппликейшны бүтэц');
  P('Аппликейшн гурван давхаргатай. UI давхарга дэлгэцүүдийг зурж, хэрэглэгчийн үйлдлийг хүлээн авна. Services давхарга бизнесийн дүрмийг шалгаж, алдааг хэрэглэгчид ойлгомжтойгоор буцаана. Өгөгдлийн давхарга SQLite санд хадгална. Дэлгэцүүд өгөгдлийн санд шууд бичдэггүй тул дүрэм нэг газарт байна.');
  table('Эх кодын файлууд', [2900, 6171], ['Файл', 'Үүрэг'], [
    ['lib/main.dart', 'Аппликейшныг эхлүүлж, хэрэглэгчийн төрлөөр үндсэн дэлгэцийг сонгоно'],
    ['lib/ui/widgets.dart', 'Өнгө, загвар, толгой хэсэг, доод цэс, нийтлэг widget'],
    ['lib/ui/guest.dart', 'Нүүр, ангилал, хайлт, дэлгүүр, бараа, нэвтрэх, бүртгүүлэх'],
    ['lib/ui/buyer.dart', 'Сагс, захиалах, төлбөр, миний захиалга, үнэлгээ'],
    ['lib/ui/seller.dart', 'Самбар, бараа, орлого, захиалга, дэлгүүрийн тохиргоо, профайл'],
    ['lib/ui/admin.dart', 'Самбар, статистик, баталгаажуулалт, ангилал'],
    ['lib/data/services.dart', 'Use case бүрийн бизнесийн дүрэм'],
    ['lib/data/database.dart', 'Хүснэгтийн бүтэц, анхны өгөгдөл'],
    ['lib/data/core.dart', 'Төлөвүүд, утас, мөнгөн дүн, нууц үгийн хэш'],
  ], 20);
  H2('8.2 Өгөгдлийн сан');
  P('Өгөгдлийн сан 16 хүснэгттэй. Анх нээхэд assets/seed.json файлаас туршилтын дэлгүүр, бараа, захиалгын өгөгдөл оруулна.');
  table('Өгөгдлийн сангийн хүснэгтүүд', [3600, 5471], ['Хүснэгт', 'Агуулга'], [
    ['user, customer, seller', 'Нэвтрэх мэдээлэл, хэрэглэгч ба борлуулагчийн мэдээлэл'],
    ['store, category', 'Дэлгүүр, түүний төлөв, ангилал ба дэд ангилал'],
    ['product, stock_receipt', 'Бараа, үнэ, үлдэгдэл, орлогын түүх'],
    ['cart, cart_item', 'Сагс ба доторх бараа'],
    ['orders, sub_order, order_item', 'Захиалга, дэлгүүр бүрийн дэд захиалга, барааны мөр'],
    ['payment, delivery', 'Төлбөр, дэлгүүр бүрийн хүргэлт'],
    ['review, settings', 'Үнэлгээ, платформын дансны мэдээлэл'],
  ], 20);

  H2('8.3 Дэлгэцийн зохиомж ба үр дүн');
  P('Дэлгэцүүдийн загварыг Focus системийн UI/UX дизайнаар гаргасан. Лого, дүрс, цэнхэр үндсэн өнгө, дугуй өнцөгтэй карт, хөвөгч доод цэсийг мобайл аппликейшнд адилхан хэрэгжүүллээ. Доорх зургуудыг аппликейшныг 390 x 844 хэмжээтэй дэлгэцэд ажиллуулж авсан.');
  sub('Зочны дэлгэцүүд');
  screens([['01-home', 'Нүүр'], ['02-categories', 'Ангилал'], ['03-catalog', 'Бүх бараа']], 'Нүүр, ангилал, барааны жагсаалт');
  P('Нүүр дэлгэцэд ангилал, баталгаажсан дэлгүүр, шинэ бараа дарааллаар харагдана. Барааны картаас шууд сагслах боломжтой.');
  screens([['04-product', 'Барааны дэлгэрэнгүй'], ['05-store', 'Дэлгүүрийн хуудас'], ['03b-filter', 'Шүүлтүүр']], 'Бараа, дэлгүүр, шүүлтүүр');
  screens([['07-login', 'Нэвтрэх'], ['08-register', 'Бүртгүүлэх'], ['09-seller-register', 'Дэлгүүр нээх']], 'Нэвтрэх ба бүртгүүлэх');
  sub('Хэрэглэгчийн дэлгэцүүд');
  screens([['10-cart', 'Сагс'], ['checkout-address', 'Хаяг оруулах'], ['checkout-pay', 'Төлбөр сонгох']], 'Сагс ба захиалах алхам');
  P('Сагсанд бараа дэлгүүрээрээ бүлэглэгдэж, хүргэлтийн үнэ дэлгүүр бүрээр нэмэгдэнэ. Захиалахад хаяг оруулах, төлбөр сонгох хоёр «include» алхам нэг дэлгэцэд хийгдэнэ.');
  screens([['12-pay', 'Дансаар шилжүүлэх'], ['14-orders', 'Миний захиалга'], ['15-order-detail', 'Захиалгын дэлгэрэнгүй']], 'Төлбөр ба захиалгын явц');
  screens([['16-review', 'Бараа үнэлэх'], ['13-orders-new', 'Шинэ захиалга'], ['06-profile-guest', 'Нэвтрээгүй үе']], 'Үнэлгээ болон бусад төлөв');
  sub('Борлуулагчийн дэлгэцүүд');
  screens([['17-seller-home', 'Самбар'], ['18-seller-products', 'Бараа'], ['19-product-form', 'Бараа нэмэх']], 'Самбар ба барааны бүртгэл');
  P('Самбарт хүргэх захиалга, үлдэгдэл багатай барааг шууд харуулна. Барааны карт дээр үнэ шинэчлэх, орлого авах хэсэг дэлгэгдэнэ.');
  screens([['20-receipts', 'Орлогын түүх'], ['21-seller-orders', 'Захиалга'], ['22-seller-shop', 'Дэлгүүрийн тохиргоо']], 'Орлого, захиалга, тохиргоо');
  sub('Admin-ы дэлгэцүүд');
  screens([['26-admin-home', 'Самбар'], ['admin-payments', 'Баталгаажуулалт'], ['admin-charts', 'Статистик']], 'Admin-ы самбар');
  P('Admin-ы самбарт хүлээгдэж буй дэлгүүр, шалгах шилжүүлэг эхэнд харагдана. Мөнгө баталгаажуулах, дэлгүүр хаах үйлдэл дахин асууна.');

  H2('8.4 Кодын хэрэгжилт');
  P('Гол хэсгүүдийн кодыг эх файлаас нь авч тайлбарлав.');
  snippet('lib/main.dart', 'class Shell extends StatelessWidget', 0, 'Хэрэглэгчийн төрлөөр дэлгэц сонгох');
  P('Shell нь нэвтэрсэн хэрэглэгчийн төрөл болон сонгосон цэсээс хамаарч дэлгэцийг буцаана. Төлөв өөрчлөгдөхөд Scope-оор дамжуулан дахин зурагдана.');
  snippet('lib/data/database.dart', 'Future<Database> openAppDatabase', 0, 'Өгөгдлийн сантай холбогдох');
  P('Вэб дээр databaseFactoryFfiWeb, утсан дээр sqflite-ийн үндсэн factory сонгогдоно. Гадаад түлхүүрийн шалгалтыг асааж, анх үүсгэх үед хүснэгт, туршилтын өгөгдлийг оруулна.');
  snippet('lib/data/services.dart', 'Future<int> placeOrder', 37, 'Захиалга үүсгэх: шалгалт');
  snippet('lib/data/services.dart', 'var total = 0;', 20, 'Захиалга үүсгэх: дэлгүүр бүрээр хуваах');
  P('Бүх үйлдэл нэг transaction дотор явна. Аль нэг барааны үлдэгдэл хүрэлцэхгүй бол алдаа гарч, захиалгын юу ч хадгалагдахгүй.');
  snippet('lib/data/core.dart', 'String hashPassword', 0, 'Нууц үгийг хэшлэх');

  H2('8.5 Туршилт');
  P('Бизнесийн дүрмийг flutter test командаар санах ойн SQLite сан дээр шалгасан. 9 тест бүгд амжилттай. Код шинжилгээ (flutter analyze) алдаагүй гарсан.');
  table('Тестийн жагсаалт', [800, 6300, 1971], ['№', 'Шалгасан зүйл', 'Үр дүн'], [
    ...[...fs.readFileSync(path.join(APP, 'test/services_test.dart'), 'utf8').matchAll(/^\s*test\('([^']+)'/gm)].map((m, i) => [String(i + 1), m[1], 'Амжилттай']),
  ], 20);

  // ---------------------------------------------------------------- 9
  H1('9. Дүгнэлт');
  P('Бие даалтын ажлаар олон дэлгүүрийг нэгтгэсэн «Focus» мобайл аппликейшныг Flutter, Dart хэл дээр хөгжүүллээ. Мобайл хөгжүүлэлтийн онол, ижил төстэй аппликейшнуудыг судалж, дөрвөн төрлийн хэрэглэгчийн шаардлагыг тодорхойлон, 15 use case болон 3 «include» use case-ийг хэрэгжүүлэв. Дэлгэцүүдийг системийн UI/UX дизайны дагуу бичиж, SQLite өгөгдлийн сантай холбосон.');
  P('Хязгаарлалт: аппликейшныг зөвхөн вэб хөтөч дээр туршсан, Android, iOS төхөөрөмжид угсарч шалгаагүй; өгөгдөл төхөөрөмж бүрд тусдаа тул хэрэглэгчид хооронд хуваалцахгүй; төлбөрийг банктай автоматаар тулгадаггүй, Admin гараар баталгаажуулна.');
  P('Цаашид серверийн API холбож өгөгдлийг нэгдсэн болгох, Android, iOS хувилбарыг угсарч утсан дээр турших, төлбөрийн gateway холбох, мэдэгдэл нэмэх боломжтой.');

  // ---------------------------------------------------------------- 10
  H1('10. Ашигласан материал');
  [
    'Flutter documentation. https://docs.flutter.dev',
    'Flutter. Supported deployment platforms. https://docs.flutter.dev/reference/supported-platforms',
    'Dart documentation. https://dart.dev/overview',
    'SQLite. About SQLite. https://www.sqlite.org/about.html',
    'sqflite package. https://pub.dev/packages/sqflite',
    'sqflite_common_ffi_web package. https://pub.dev/packages/sqflite_common_ffi_web',
    'Material Design 3. https://m3.material.io',
    'Shoppy.mn. https://shoppy.mn; App Store: https://apps.apple.com/mn/app/shoppy-mn/id1477140860',
    'Zary.mn. https://zary.mn',
    'Unegui.mn. https://www.unegui.mn',
    'AliExpress. https://www.aliexpress.com',
    'Amazon. Independent sellers. https://www.aboutamazon.com/news/small-business/amazon-independent-sellers-growth-sales',
    'Object Management Group. OMG Unified Modeling Language (UML), Version 2.5.1. https://www.omg.org/spec/UML/2.5.1/',
  ].forEach((r) => add(new Paragraph({ numbering: { reference: 'refs', level: 0 }, spacing: { line: 336, after: 60 }, children: [run(r)] })));
  P('Цахим эх сурвалжуудыг 2026.12.14-нд үзсэн.', { indent: { firstLine: 0 } });

  // ---------------------------------------------------------------- 11
  H1('11. Хавсралт');
  H2('Хавсралт А. Аппликейшныг ажиллуулах');
  numbered([
    'Flutter SDK болон Visual Studio Code дээр Dart, Flutter өргөтгөл суулгана.',
    'focus_app хавтсыг Visual Studio Code дээр нээнэ.',
    'Терминалд flutter pub get командыг ажиллуулна.',
    'Run цэснээс «Focus (Chrome)» тохиргоог сонгож эхлүүлнэ, эсвэл flutter run -d chrome командыг ажиллуулна.',
    'Тестийг flutter test командаар ажиллуулна.',
  ]);
  H2('Хавсралт Б. Нэмэлт дэлгэцүүд');
  screens([['23-seller-menu', 'Борлуулагчийн цэс'], ['24-seller-profile', 'Профайл, нууц үг'], ['25-admin-login', 'Admin нэвтрэх']], 'Борлуулагчийн цэс, профайл, Admin нэвтрэх');
  screens([['27-admin-categories', 'Ангилал']], 'Admin-ы ангиллын дэлгэц');
  H2('Хавсралт В. Бусад кодын хэсэг');
  snippet('lib/ui/guest.dart', 'Future<bool> addToCart', 0, 'Сагсанд нэмэх товчны үйлдэл');
  snippet('lib/ui/widgets.dart', 'Future<bool> attempt', 0, 'Үйлдлийн алдааг харуулах');
}

// ====================================================================================================
const center = (text, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 60 }, children: [run(text, { size: o.size || 28, bold: o.bold })] });
const sig = (label) => new Paragraph({ tabStops: [{ type: TabStopType.LEFT, position: 5400 }], spacing: { before: 240, after: 40 }, children: [run(label[0], { size: 26, bold: true }), new TextRun({ children: [new Tab(), label[1]], font: FONT, size: 26 })] });

async function main() {
  await prepareImages();
  content();
  const cover = [
    center('ШИНЖЛЭХ УХААН ТЕХНОЛОГИЙН ИХ СУРГУУЛЬ', { bold: true, after: 20 }),
    center('МЭДЭЭЛЭЛ, ХОЛБООНЫ ТЕХНОЛОГИЙН СУРГУУЛЬ', { bold: true, after: 700 }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 900 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(path.join(REPORT, 'img/shutis.png')), transformation: { width: 80, height: 150 }, altText: { title: 'ШУТИС', description: 'ШУТИС-ийн лого', name: 'shutis' } })] }),
    center('БИЕ ДААЛТЫН АЖЛЫН ТАЙЛАН', { size: 36, bold: true, after: 400 }),
    center('Мобайл програмчлал (F.CSM317)', { size: 30, bold: true }),
    center('/2026-2027 оны хичээлийн жил/', { size: 26, after: 1800 }),
    sig(['Шалгасан багш:', 'Б.Батзолбоо']),
    sig(['Бие даалтын ажил гүйцэтгэсэн:', 'Д. Отгон-Эрдэнэ']),
    sig(['Лабораторийн цаг:', '1-7 пар']),
    new Paragraph({ spacing: { before: 2200 }, children: [] }),
    center('УЛААНБААТАР ХОТ', { bold: true, after: 20 }),
    center('2026 ОН', { bold: true, after: 0 }),
  ];
  const toc = [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [run('ГАРЧИГ', { size: 28, bold: true })] }),
    new TableOfContents('Гарчиг', { hyperlink: true, headingStyleRange: '1-2', cachedEntries: headings.map((h) => ({ title: h.title, level: h.level, page: PAGES[h.id] ?? 0, href: h.id })) }),
  ];
  const page = { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1701, right: 1134 } };
  const footer = (on) => ({ default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: on ? [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })] : [] })] }) });
  const heading1 = { run: { font: FONT, size: 28, bold: true, color: '000000' }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 360, after: 240 }, outlineLevel: 0 } };
  const heading2 = { run: { font: FONT, size: 26, bold: true, color: '000000' }, paragraph: { spacing: { before: 240, after: 140 }, outlineLevel: 1 } };
  const tocStyle = (level, o) => ({ id: `TOC${level}`, name: `toc ${level}`, basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 22, bold: o.bold }, paragraph: { spacing: { line: 264, after: 30 }, indent: { left: o.left } } });
  const levels = (format, text, left = 720, hanging = 360) => [{ level: 0, format, text, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left, hanging } } } }];

  const doc = new Document({
    creator: 'Д. Отгон-Эрдэнэ', title: 'Focus мобайл аппликейшн — бие даалтын ажлын тайлан', description: 'F.CSM317 Мобайл програмчлал',
    features: { updateFields: false },
    styles: {
      default: { document: { run: { font: FONT, size: 24 } } },
      paragraphStyles: [
        { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...heading1 },
        { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...heading2 },
        tocStyle(1, { left: 0, bold: true }), tocStyle(2, { left: 280 }),
      ],
    },
    numbering: {
      config: [
        { reference: 'bul', levels: levels(LevelFormat.BULLET, '•') },
        ...Array.from({ length: lists }, (_, i) => ({ reference: `num${i + 1}`, levels: levels(LevelFormat.DECIMAL, '%1.') })),
        { reference: 'refs', levels: levels(LevelFormat.DECIMAL, '[%1]', 720, 540) },
      ],
    },
    sections: [
      { properties: { page }, footers: footer(false), children: cover },
      { properties: { page: { ...page, pageNumbers: { start: 2 } } }, footers: footer(true), children: toc },
      { properties: { page: { ...page, pageNumbers: { start: 1 } } }, footers: footer(true), children: body },
    ],
  });

  // docx сан хавчуурга бүрт w:id=1 өгдөг тул дахин дугаарлана
  const zip = await require('jszip').loadAsync(await Packer.toBuffer(doc));
  let n = 0, m = 0;
  const xml = (await zip.file('word/document.xml').async('string'))
    .replace(/<w:bookmarkStart ([^>]*?)w:id="\d+"/g, (_, a) => `<w:bookmarkStart ${a}w:id="${++n}"`)
    .replace(/<w:bookmarkEnd w:id="\d+"/g, () => `<w:bookmarkEnd w:id="${++m}"`);
  if (n !== m) throw new Error(`bookmarks ${n} ${m}`);
  zip.file('word/document.xml', xml);
  Object.keys(zip.files).filter((k) => zip.files[k].dir).forEach((k) => delete zip.files[k]);
  fs.writeFileSync(OUT, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
  fs.writeFileSync(path.join(WORK, 'headings.json'), JSON.stringify(headings));
  console.log('written', OUT, `${headings.length} гарчиг, ${figureNo} зураг, ${tableNo} хүснэгт`);
}
main();
