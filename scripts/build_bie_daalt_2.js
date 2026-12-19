// Бие даалтын ажил №2 (CS316): Focus-ийн програм хөгжүүлэлтийн баримт бичиг, удирдамжийн
// бүтцийг бүрэн дагаж нэгтгэв (нүүр, агуулга, зураг/хүснэгтийн жагсаалт, нэр томьёо,
// нарийвчилсан тодорхойлолт, шаардлага, зохиомж, тест, ашигласан материал, хавсралт).
// Ажиллуулах: NODE_PATH=<docx суусан node_modules> node scripts/build_bie_daalt_2.js
// Гаралт: docs/bie-daalt/bie-daalt-2-focus-baridag-bichig.docx
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, BorderStyle,
  AlignmentType, HeadingLevel, VerticalAlign, TableOfContents, Bookmark,
} = require('docx');

const ROOT = path.join(__dirname, '..');
const DOCS = path.join(ROOT, 'docs');
const OUT_DIR = path.join(DOCS, 'bie-daalt');
const OUT = path.join(OUT_DIR, 'bie-daalt-2-focus-baridag-bichig.docx');
const FONT = 'Times New Roman';

let figN = 0;
let tabN = 0;
const figures = [];
const tables = [];

const md = (text, o = {}) => String(text).split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((part) => (
  part.startsWith('**')
    ? new TextRun({ text: part.slice(2, -2), font: FONT, size: o.size || 24, bold: true, italics: !!o.italics })
    : new TextRun({ text: part, font: FONT, size: o.size || 24, bold: !!o.bold, italics: !!o.italics })
));

const p = (text, o = {}) => new Paragraph({
  alignment: o.center ? AlignmentType.CENTER : AlignmentType.JUSTIFIED,
  spacing: { after: o.after ?? 160, line: 360 },
  children: md(text, o),
});

const h1 = (num, text) => new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 360, after: 160 },
  children: [new TextRun({ text: `${num}. ${text}`, font: FONT, size: 28, bold: true })],
});

const h2 = (num, text) => new Paragraph({
  heading: HeadingLevel.HEADING_2, spacing: { before: 240, after: 120 },
  children: [new TextRun({ text: `${num}. ${text}`, font: FONT, size: 26, bold: true })],
});

const bullet = (text) => new Paragraph({
  spacing: { after: 90, line: 360 }, indent: { left: 400 },
  children: [new TextRun({ text: `•  ${text}`, font: FONT, size: 24 })],
});

const numbered = (lines) => lines.map((t, i) => new Paragraph({
  spacing: { after: 90, line: 360 }, indent: { left: 400 },
  children: [new TextRun({ text: `${i + 1}. ${t}`, font: FONT, size: 24 })],
}));

const note = (text) => p(text, { italics: true, size: 22 });

const border = { style: BorderStyle.SINGLE, size: 4, color: '999999' };
const borders = { top: border, bottom: border, left: border, right: border, insideHorizontal: border, insideVertical: border };
const cell = (text, w, o = {}) => new TableCell({
  borders, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
  margins: { top: 80, bottom: 80, left: 100, right: 100 },
  children: [new Paragraph({ children: [new TextRun({ text, font: FONT, size: 21, bold: !!o.bold })] })],
});

function table(caption, widths, head, rows) {
  tabN += 1;
  tables.push(`Хүснэгт ${tabN}. ${caption}`);
  const cap = p(`Хүснэгт ${tabN}. ${caption}`, { bold: true, size: 22, after: 80, center: true });
  const t = new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: head.map((t2, i) => cell(t2, widths[i], { bold: true })) }),
      ...rows.map((r) => new TableRow({ children: r.map((t2, i) => cell(t2, widths[i])) })),
    ],
  });
  return [cap, t, p('', { after: 200 })];
}

function figure(caption, file, maxW = 520) {
  figN += 1;
  figures.push(`Зураг ${figN}. ${caption}`);
  const full = path.join(DOCS, file);
  const buf = fs.readFileSync(full);
  const { width, height } = require('image-size')(full);
  const w = Math.min(maxW, width);
  const h = Math.round((w / width) * height);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ data: buf, transformation: { width: w, height: h }, type: file.endsWith('.jpg') ? 'jpg' : 'png' })],
    }),
    p(`Зураг ${figN}. ${caption}`, { bold: true, size: 20, center: true, after: 240 }),
  ];
}

// ------------------------------------------------------------------ title page
const titlePage = [
  p('БИЕ ДААЛТЫН АЖИЛ №2', { center: true, bold: true, size: 32, after: 80 }),
  p('FOCUS — ОЛОН ДЭЛГҮҮРИЙГ НЭГТГЭСЭН ЦАХИМ ХУДАЛДААНЫ СИСТЕМИЙН', { center: true, bold: true, size: 28, after: 20 }),
  p('ПРОГРАМ ХАНГАМЖ ХӨГЖҮҮЛЭЛТИЙН БАРИМТ БИЧИГ', { center: true, bold: true, size: 28, after: 400 }),
  p('Хичээл: Програм хангамж хөгжүүлэлтийн процесс (CS316)', { center: true, size: 24, after: 500 }),
  p('Гүйцэтгэсэн: Д. Отгон-Эрдэнэ', { center: true, size: 24, after: 500 }),
  p('2026 он', { center: true, size: 24 }),
];

// ------------------------------------------------------------------ terminology (5)
const termRows = [
  ['Use case', 'Системийн нэг үйл ажиллагааг оролцогчийн (actor) үүднээс тодорхойлсон тодорхойлолт.'],
  ['Оролцогч (Actor)', 'Системтэй харьцдаг хүн эсвэл гадаад систем (жишээ: Зочин, Хэрэглэгч, Борлуулагч, Admin).'],
  ['UML', 'Unified Modeling Language — объект хандлагат системийг графикаар дүрслэх стандарт тэмдэглэгээ.'],
  ['ERD', 'Entity-Relationship Diagram — өгөгдлийн сангийн хүснэгт, холбоосыг дүрсэлсэн диаграм.'],
  ['ORM', 'Object-Relational Mapping — Python классыг SQL хүснэгттэй харгалзуулдаг давхарга (энд Django ORM).'],
  ['Agile / Scrum', 'Богино мөчлөгт (sprint) суурилсан, өөрчлөлтөд дасан зохицдог хөгжүүлэлтийн процессын загвар.'],
  ['Backlog', 'Хийгдэх ёстой хэрэглэгчийн түүхүүдийн (user story) эрэмбэлсэн жагсаалт.'],
  ['Marketplace', 'Олон борлуулагч нэг платформ дээр бараагаа зарж, худалдан авагч нэг дороос авдаг систем.'],
  ['SubOrder (дэд захиалга)', 'Нэг захиалгыг дэлгүүр тус бүрээр хуваасан, тус тусдаа төлөв хянагддаг нэгж (Focus-ийн тусгай загвар).'],
  ['CSRF', 'Cross-Site Request Forgery — хэрэглэгчийн мэдэлгүйгээр хүсэлт илгээлгэх халдлага; токеноор хамгаална.'],
  ['Middleware', 'HTTP хүсэлт, хариу боловсруулах дамжлага бүрийн хоорондох давхарга (жишээ: аюулгүй байдлын шалгалт).'],
  ['CI (Continuous Integration)', 'Код нэгтгэх бүрт автоматаар тест, шалгалт ажиллуулдаг дадал.'],
];

// ------------------------------------------------------------------ requirements tables data (from docs/use-case-spec.md)
const UC_LIST = [
  [1, 'Бараа хайж үзэх', 'Зочин, Хэрэглэгч'],
  [2, 'Бүртгүүлэх', 'Зочин'],
  [3, 'Сагсанд бараа нэмж, хасах', 'Хэрэглэгч'],
  [4, 'Бараа захиалах («include» хаяг, төлбөр)', 'Хэрэглэгч'],
  [5, 'Захиалга цуцлах', 'Хэрэглэгч'],
  [6, 'Хүлээн авсныг баталгаажуулах («include» үнэлэх)', 'Хэрэглэгч'],
  [7, 'Дэлгүүр нээж тохируулах', 'Борлуулагч'],
  [8, 'Бараа нэмж, хасах, засах', 'Борлуулагч'],
  [9, 'Үнэ шинэчлэх', 'Борлуулагч'],
  [10, 'Бараа орлого авах', 'Борлуулагч'],
  [11, 'Дэлгүүр баталгаажуулж, хаах', 'Admin'],
  [12, 'Ангилал нэмж, засах', 'Admin'],
  [13, 'Борлуулалтын статистик харах', 'Admin'],
  [14, 'Захиалга харах', 'Борлуулагч'],
  [15, 'Төлбөр баталгаажуулах', 'Admin'],
];

// ==================================================================== body
const children = [];
const push = (...items) => { items.flat().forEach((it) => children.push(it)); };

// 1. terminology ------------------------------------------------------------
push(h1('1', 'Нэр томьёоны тодорхойлолт'));
push(table('Нэр томьёоны тодорхойлолт', [2600, 7171], ['Нэр томьёо', 'Тодорхойлолт'], termRows));

// 2. project detailed description -------------------------------------------
push(h1('2', 'Төслийн нарийвчилсан тодорхойлолт'));

push(h2('2.1', 'Зорилго'));
push(p('Олон жижиг, дунд дэлгүүрийг нэг онлайн платформ дээр нэгтгэж, худалдан авагчид олон дэлгүүрийн '
  + 'барааг нэг сагсанд хийж, нэг захиалгаар авах боломж олгодог цахим худалдааны систем (Focus) бий болгох.'));

push(h2('2.2', 'Зорилт'));
push(...numbered([
  'Хэрэглэгчийн бүртгэл, нэвтрэлт, гарах системийг хэрэгжүүлэх.',
  'Олон дэлгүүрийн нэгдсэн каталог, хайлт, ангиллаар шүүх боломжийг хэрэгжүүлэх.',
  'Олон дэлгүүрийн барааг нэг сагсанд нэгтгэж, захиалгыг дэлгүүр тус бүрээр дэд захиалга (SubOrder) '
    + 'болгон хуваах бизнес логикийг хэрэгжүүлэх.',
  'Төлбөрийн баталгаажуулалт, захиалгын төлөв шилжилтийг (хүлээгдэж буй → баталгаажсан → хүргэгдсэн → '
    + 'хүлээн авсан) хэрэгжүүлэх.',
  'Борлуулагчийн бараа, үнэ, нөөцийн удирдлагын цонхыг хэрэгжүүлэх.',
  'Админы дэлгүүр баталгаажуулалт, ангилал удирдлага, борлуулалтын статистикийн цонхыг хэрэгжүүлэх.',
  'Автомат тестээр (unit, integration) системийн найдвартай байдлыг хангах.',
]));

push(h2('2.3', 'Шинэлэг тал'));
push(p('Монголын зах зээлд нэг борлуулагчийн нэг дэлгүүрийн сайтууд түгээмэл байдаг бол Focus нь нэг '
  + 'худалдан авагч НЭГ сагс, НЭГ захиалгаар ОЛОН өөр дэлгүүрээс зэрэг худалдан авах боломжийг, захиалгыг '
  + 'дэлгүүр тус бүрээр автоматаар задалж (SubOrder), тус бүрийн төлбөр/хүргэлт/цуцлалтыг бие даан хянах '
  + 'логикоор хэрэгжүүлсэн.'));

push(h2('2.4', 'Ач холбогдол'));
push(...numbered([
  'Худалдан авагчид: олон дэлгүүрийг нэг дороос хайж, нэг удаагийн захиалгаар цаг хэмнэнэ.',
  'Жижиг, дунд борлуулагчдад: өөрийн цахим дэлгүүр нээх зардал, саадыг бууруулна.',
  'Сургалтын үүднээс: процессын загвар, use case, диаграм, автомат тестээр баяжуулсан бодит жишээ '
    + 'системийг судлах боломж олгоно.',
]));

push(h2('2.5', 'Систем хөгжүүлэх үндэслэл'));
push(p('**Техникийн үндэслэл.** Django 4.2 (Python) framework нь баталгаажсан, баримтжуулалт сайтай, '
  + 'аюулгүй байдлын механизм (CSRF, session, ORM-ийн SQL-injection хамгаалалт) бэлнээр агуулдаг тул цахим '
  + 'худалдааны систем хөгжүүлэхэд тохиромжтой. Tailwind CSS v4 нь frontend-ийг хурдан, тогтсон загвартай '
  + 'хөгжүүлэх боломж олгоно. Өгөгдлийн сан нь хөгжүүлэлтэд SQLite, шаардлагатай бол PostgreSQL руу '
  + 'шилжих боломжтойгоор зохион бүтээгдсэн.'));
push(p('**Эдийн засгийн үндэслэл.** Систем бүхэлдээ нээлттэй эх (open source) сан дээр суурилсан тул '
  + 'лицензийн зардал гарахгүй. Сургалтын зорилготой тул арилжааны өртөг тооцоогүй; харин бодит '
  + 'үйлдвэрлэлд (production) гаргах тохиолдолд сервер хостинг (ойролцоогоор сард 10–30 ам.доллар '
  + 'VPS-ийн түвшинд), домайн нэрийн жилийн хураамж зэрэг зардал гарна гэж тооцоолж болно.'));

push(h2('2.6', 'Ижил төстэй системийн судлагдсан байдал'));
push(p('Чанарын (feature) түвшинд харьцуулахад:'));
push(...table('Ижил төстэй системийн харьцуулалт', [3000, 2000, 2200, 1971], ['Систем', 'Олон борлуулагч', '1 сагс, олон дэлгүүрээс', 'Нээлттэй эх'], [
  ['Ердийн нэг дэлгүүрийн онлайн сайт', 'Үгүй', 'Үгүй', 'Ихэвчлэн үгүй'],
  ['Олон улсын маркетплейс загвар (жишээ төрөл: Amazon/Shopee)', 'Тийм', 'Тийм (vendor-ээр задарна)', 'Үгүй (хаалттай эх)'],
  ['Focus (энэ төсөл)', 'Тийм', 'Тийм (SubOrder)', 'Тийм'],
]));
push(h2('2.6.1', 'Системийн онцлог'));
push(p('Олон улсын маркетплейс системүүд (жишээ загвараар) нэг захиалгыг борлуулагчаар задалж тусад нь '
  + 'хүргэдэг concept-ийг түгээмэл ашигладаг; Focus энэ зарчмыг жижиг цар хүрээтэй, сургалтын орчинд '
  + 'бүрэн ойлгомжтой байдлаар хэрэгжүүлсэн.'));
push(h2('2.6.2', 'Давуу ба сул талууд'));
push(bullet('Давуу тал: нээлттэй эх код, бүрэн Монгол хэл дээрх интерфейс, use case/диаграм/тестээр баримтжуулагдсан.'));
push(bullet('Сул тал: жинхэнэ төлбөрийн gateway (жишээ QPay) бодитоор холбогдоогүй (зөвхөн sandbox судлагдсан), '
  + 'олон хэл дэмжлэггүй, зөвлөмж гаргах алгоритм байхгүй.'));

push(h2('2.7', 'Програм хөгжүүлэлтийн процессын загвар'));
push(p('Хөгжүүлэлтэд **Scrum-д суурилсан Agile** процессын загвар сонгосон. Шалтгаан: шаардлага (онцлог '
  + 'бүтээгдэхүүн) эхнээсээ бүрэн тодорхой бус, сургалтын явцад долоо хоног бүр шинэ мэдлэг (TDD, код '
  + 'хяналт, аюулгүй байдал, CI, алдааны менежмент) нэмэгдэж байсан тул **богино мөчлөг (sprint) бүрээр '
  + 'баталгаажуулж, сайжруулах** боломжтой Agile загвар ус-урсгал (Waterfall) загвараас илүү тохиромжтой '
  + 'байв. Энэ нь долоо хоног бүрийн лабораторийн ажлуудад (Лаб 1–11, [docs/lab-reports/](../lab-reports/)) '
  + 'тусгагдсан бөгөөд баг, backlog, sprint тооцоолол, TDD мөчлөг, код хяналт, CI хоолой зэрэг Scrum-ийн '
  + 'бүрэлдэхүүн хэсгүүд бодитоор хэрэгжсэн.'));

push(h2('2.8', 'Хөгжүүлэлтийн төлөвлөгөө (хугацаа)'));
push(...table('Хөгжүүлэлтийн төлөвлөгөө (15 долоо хоног)', [1200, 7971], ['Долоо хоног', 'Үйл ажиллагаа'], [
  ['1', 'Scrum баг бүрдүүлэх, Git/GitHub тохиргоо (Лаб 1)'],
  ['2', 'Хэрэглэгчийн түүх, backlog боловсруулах (Лаб 2)'],
  ['3', 'Багцчлал, sprint төлөвлөгөө (Лаб 3)'],
  ['4', 'Done-ий тодорхойлолт (DoD), тестийн стандарт (Лаб 4)'],
  ['5', 'TDD-ээр функц хөгжүүлэлт (Лаб 5); Бие даалт 1 судалгаа эхлэх'],
  ['6', 'Код хяналт (Лаб 6)'],
  ['7', 'Аюулгүй байдлын сайжруулалт (Лаб 7)'],
  ['8', 'CI/CD автомат тестийн хоолой (Лаб 8)'],
  ['9', 'Алдааны менежмент, лог (Лаб 9); Бие даалт 1 танилцуулга'],
  ['10', 'Нэвтрэх түүх, SQLite интеграц, интеграци тест (Лаб 10)'],
  ['11', 'Frontend сайжруулалт — төлөв badge, responsive (Лаб 11)'],
  ['12–13', 'Use case/class/sequence/ERD диаграмын баяжуулалт'],
  ['14', 'Тестийн тоо нэмэгдүүлэлт, нийт системийн шалгалт'],
  ['15', 'Бие даалт 2-ын баримт бичиг, танилцуулга бэлтгэх, хамгаалах'],
]));

push(h2('2.9', 'Хөгжүүлэлтийн төсөв тооцоолол (хүн/цаг)'));
push(note('Энэ бол сургалтын зорилготой нээлттэй эх төсөл тул бодит мөнгөн төсөв зарцуулаагүй; доорх нь '
  + 'нэг хөгжүүлэгчийн ойролцоогоор зарцуулсан цагийн тооцоолол.'));
push(...table('Хүний нөөц, цагийн тооцоолол', [4400, 2200, 2571], ['Үе шат', 'Ойролцоо цаг', 'Эзлэх хувь'], [
  ['Шаардлага, дизайн (use case, ERD, диаграм)', '~40 цаг', '17%'],
  ['Backend хөгжүүлэлт (Django models/views/services)', '~80 цаг', '33%'],
  ['Frontend (Tailwind загвар, UI)', '~40 цаг', '17%'],
  ['Автомат тест бичих (363 тест)', '~50 цаг', '21%'],
  ['Баримт бичиг, тайлан', '~30 цаг', '12%'],
  ['Нийт', '~240 цаг', '100%'],
]));

push(h2('2.10', 'Хэрэглэгчийн онцлогууд'));
push(...table('Хэрэглэгчийн төрлүүд', [2200, 4800, 2171], ['Төрөл', 'Тодорхойлолт', 'Demo жишээ'], [
  ['Зочин', 'Нэвтрээгүй хандагч; бараа хайх, бүртгүүлэх боломжтой', '—'],
  ['Хэрэглэгч (худалдан авагч)', 'Бүртгэлтэй; сагслаж, захиалж, цуцалж, үнэлнэ', '99887766'],
  ['Борлуулагч', 'Дэлгүүр эзэмшигч; зөвхөн өөрийн бараа, захиалгыг хардаг', '99110000, 88001234'],
  ['Admin', 'Систем хариуцагч (Django `is_staff`); дэлгүүр баталгаажуулна', 'admin'],
]));
push(p('Байгууллагын бүтцийн хувьд Focus нь нэг компанийн дотоод систем биш — платформ дээр олон бие '
  + 'даасан, бие биенээсээ хараат бус жижиг дэлгүүр (борлуулагч) зэрэгцэн ажилладаг, олон түрээслэгчтэй '
  + '(multi-tenant) загвартай.'));

push(h2('2.11', 'Системийн хамрах хүрээ'));
push(p('Use case диаграмд үндэслэн систем **4 оролцогч (Зочин, Хэрэглэгч, Борлуулагч, Admin), 15 '
  + 'үндсэн use case, 3 «include»**-ийг хамаарна (доорх 3.1-д диаграм, 3.2-т бүрэн тодорхойлолт).'));
push(p('**Хамрагдаагүй (цар хүрээнээс гадуур):** жинхэнэ төлбөрийн gateway-тэй (жишээ QPay) бодит '
  + 'холболт (зөвхөн sandbox API судлагдсан), олон хэл дэмжлэг, бүтээгдэхүүн зөвлөх алгоритм, мобайл '
  + 'суурилуулдаг native апп (Flutter апп тусдаа төсөл бөгөөд энэ баримт бичиг голчлон Django веб '
  + 'системд хамаарна).'));

// 3. requirements -------------------------------------------------------------
push(h1('3', 'Шаардлагын загварчлал болон шинжилгээ'));

push(h2('3.1', 'Функцийн шаардлага'));
push(...table('Функцийн шаардлага (use case-тэй уялдсан)', [900, 8271], ['№', 'Шаардлага'], UC_LIST.map((u) => [`ФШ${u[0]}`, u[1]])));

push(h2('3.2', 'Функцийн бус шаардлага'));
push(...table('Функцийн бус шаардлага', [2400, 6771], ['Ангилал', 'Тодорхойлолт'], [
  ['Аюулгүй байдал', 'CSRF токен, HttpOnly session cookie, production-д HTTPS+HSTS, нэвтрэх оролдлогыг rate-limit хийх (Лаб 6/7)'],
  ['Гүйцэтгэл', 'Захиалга дээр `select_for_update` мөр түгжээгээр stock race condition-оос сэргийлнэ'],
  ['Найдвартай байдал', '363 автомат тест, CI хоолой (Лаб 8), ротацитай файл лог (Лаб 9)'],
  ['Хэрэглэгчийн ээлтэй байдал', 'Бүхэлдээ Монгол хэл дээр, ээлтэй 404/500 алдааны хуудас'],
  ['Дэд бүтэц', 'SQLite (dev), шаардвал PostgreSQL руу шилжих боломжтой; WhiteNoise-р статик файл серв хийнэ'],
]));

push(h2('3.3', 'Use Case диаграм'));
push(p('4 оролцогч, 15 use case, 3 «include» холбоостой диаграм (эх файл: `docs/focus-usecase-diagram.png`).'));
push(...figure('Use case диаграм — Focus', 'focus-usecase-diagram.png'));

push(h2('3.4', 'Use Case тодорхойлолт'));
push(...table('Use case жагсаалт ба оролцогч', [700, 5400, 3071], ['№', 'Use case', 'Оролцогч'], UC_LIST.map((u) => [String(u[0]), u[1], u[2]])));
push(p('Use case бүрийн дэлгэрэнгүй урсгал (main flow), дэлгэц, код, тест рүү хийсэн холбоосыг '
  + '[docs/use-case-spec.md](../use-case-spec.md)-с бүрэн олж болно (Хавсралт А).'));

push(h2('3.5', 'Үйл ажиллагааны диаграм (Activity)'));
push(p('Use case болон дэлгэцийн урсгалаас гаргасан swimlane бүхий activity диаграм; доор нэгдсэн '
  + 'ерөнхий урсгалыг харуулав (бусад актор тус бүрийн activity диаграм `docs/diagrams/`-д бий).'));
push(...figure('Үйл ажиллагааны диаграм — ерөнхий урсгал', 'diagrams/activity-overall-1.png'));

push(h2('3.6', 'Төлөвийн диаграм (State)'));
push(p('Захиалгын (Order) боломжит төлөв, шилжилтийг харуулсан диаграм.'));
push(...figure('Төлөвийн диаграм — Order', 'diagrams/state-order.png'));

push(h2('3.7', 'Дарааллын диаграм (Sequence)'));
push(p('«Бараа захиалах» use case-ийн Boundary → Control → Entity хоорондын дараалсан мессежийг '
  + 'харуулсан диаграм.'));
push(...figure('Дарааллын диаграм — Бараа захиалах (UC4)', 'diagrams/seq-uc04.png'));

push(h2('3.8', 'Хэрэглэгчийн интерфейс шилжилтийн диаграм'));
push(p('Дэлгэц хоорондын шилжилт (дараах, буцах, хадгалах, болих) болон тэдгээрийг удирддаг нийтлэг '
  + 'control-ийн диаграм.'));
push(...figure('Хэрэглэгчийн интерфейс шилжилтийн диаграм', 'diagrams/screens.png'));

push(h2('3.9', 'Хэрэглэгчийн интерфэйсүүд'));
push(p('Бодит ажиллаж буй системээс авсан жишээ дэлгэцүүд (17 дэлгэцийн бүрэн жагсаалт '
  + '`docs/mockups/`-д байна):'));
push(...figure('Нүүр хуудас (Зочин)', 'mockups/00-guest-home.png', 380));
push(...figure('Сагс (Хэрэглэгч)', 'mockups/05-customer-cart.png'));
push(...figure('Борлуулагчийн барааны удирдлага', 'mockups/13-seller-products.png'));
push(...figure('Админы хяналтын самбар', 'mockups/16a-admin-dashboard.png', 380));

// 4. architecture ---------------------------------------------------------------
push(h1('4', 'Архитектур зохиомж'));

push(h2('4.1', 'Бүрдэл хэсгүүдийн диаграм (Component)'));
push(p('Focus нь HTML-ийг сервер дээр угсардаг Django апп (MPA): нэвтрэлт нь session cookie + CSRF '
  + 'token-оор хийгддэг тул тусдаа REST API/JWT давхарга диаграмд ороогүй.'));
push(...figure('Бүрдэл хэсгүүдийн (архитектур) диаграм', 'diagrams/architecture.png'));

push(h2('4.2', 'Хамтын ажиллагааны диаграм (Collaboration)'));
push(note('Collaboration диаграм нь sequence диаграмтай ижил мэдээллийг (объектуудын хоорондын '
  + 'дугаарлагдсан мессеж) өөр тэмдэглэгээгээр (объект + дугаарласан холбоос) харуулдаг тул агуулгын хувьд '
  + '3.7-д буй sequence диаграмтай тэнцүү. Доор ижил урсгалыг (Бараа захиалах) хамтын ажиллагааны '
  + 'тэмдэглэгээнд ойролцоо хүснэгт хэлбэрээр үзүүлэв.'));
push(...table('Хамтын ажиллагаа — Бараа захиалах (UC4), объектын дараалсан мессеж', [700, 2400, 2400, 3471], ['№', 'Илгээгч объект', 'Хүлээн авагч объект', 'Мессеж (үйлдэл)'], [
  ['1', ':CheckoutPage (Boundary)', ':CheckoutController', 'placeOrder(хаяг, төлбөрийн арга)'],
  ['2', ':CheckoutController', ':Cart (Entity)', 'getItems()'],
  ['3', ':CheckoutController', ':Product (Entity)', 'select_for_update() — нөөц түгжих'],
  ['4', ':CheckoutController', ':Order (Entity)', 'create()'],
  ['5', ':CheckoutController', ':SubOrder (Entity)', 'create() — дэлгүүр тус бүрээр'],
  ['6', ':CheckoutController', ':Payment (Entity)', 'create()'],
  ['7', ':CheckoutController', ':CheckoutPage (Boundary)', 'redirect(захиалгын дугаар)'],
]));

// 5. design ---------------------------------------------------------------
push(h1('5', 'Програмын зохиомж'));

push(h2('5.1', 'Класс диаграм'));
push(p('Бараа, захиалгын модулиудыг багтаасан нийт класс диаграм (тайланд уншихад хялбар байлгах '
  + 'үүднээс `docs/diagrams/`-д `class-catalog.png`, `class-order.png` хэмээн хоёр хэсэгт мөн хуваасан).'));
push(...figure('Класс диаграм', 'diagrams/class.png'));

push(h2('5.2', 'Обьект диаграм'));
push(p('Нэг захиалга үүсэх үеийн объектуудын тодорхой утгатай агшин (snapshot).'));
push(...figure('Обьект диаграм — захиалга', 'diagrams/objects-order.png'));

push(h2('5.3', 'Дарааллын диаграм (хэрэгжилтийн түвшин)'));
push(p('ORM-ийн бодит дуудлага, хүснэгтийн нэрээр бичсэн backend sequence диаграм (3.7-гийн анализын '
  + 'түвшний sequence-ээс ялгаатай нь — энд жинхэнэ Django класс, метод нэрээр дүрслэв).'));
push(...figure('Дарааллын диаграм (backend) — Бараа захиалах', 'diagrams/seqb-order.png', 560));

// 6. testing ---------------------------------------------------------------
push(h1('6', 'Тестийн загвар'));
push(p('Тестийг Django-гийн `TestCase` (Python `unittest`-д суурилсан), дотоод HTTP test client '
  + 'ашиглан бичсэн. Тестийн 3 төрөл ашигласан: (1) **unit** — `market/services.py`-ийн тус бүрийн '
  + 'бизнес дүрмийг тусад нь шалгах, (2) **view/template** — хуудас зөв render хийгдэж буйг шалгах, '
  + '(3) **интеграци** — бүртгүүлэх→нэвтрэх→захиалах зэрэг олон алхамт бодит хэрэглэгчийн урсгалыг нэг '
  + 'тестээр эхнээс нь дуустал шалгах (жишээ нь Лаб 10-ын `test_login_history.py`). Use case бүрд дор '
  + 'хаяж нэг тест `market/tests/test_diagram.py`-д traceability байдлаар холбогдоно.'));
push(...table('Тестийн файл бүрийн ойролцоо тоо', [4400, 2400, 2371], ['Тестийн файл', 'Тест (ойролцоо)', 'Зориулалт'], [
  ['test_core_mode.py', '53', 'Үндсэн (core) горимын шалгалт'],
  ['test_views.py', '50', 'Нийтийн хуудаснуудын view'],
  ['test_trust_chat.py', '46', 'Итгэлцэл, чат горим'],
  ['test_planner.py', '39', 'Долоо хоногийн төлөвлөгч'],
  ['test_shop_ux.py', '38', 'Дэлгүүрийн UX'],
  ['test_diagram.py', '33', 'Use case ↔ тест traceability'],
  ['test_services.py', '32', 'Бизнес логик (unit)'],
  ['test_delivery_zones.py', '16', 'Хүргэлтийн бүс'],
  ['бусад (charts, copy, ops, profile_ui, login_history г.м.)', '~21', 'Статистик, бичвэр, админ, Лаб 10/11'],
  ['Нийт (Django test runner)', '363', 'Бүгд ногоон'],
]));
push(p('Чанарын бусад хэрэгсэл: `flake8` (код хэв маяг), `coverage` (тестийн хамрах хүрээ), `pip-audit` '
  + '(гуравдагч санд эмзэг байдал шалгах) — бүгд CI хоолойд автоматаар ажилладаг (Лаб 8).'));

// 7. references --------------------------------------------------------------
push(h1('7', 'Ашигласан материал, бүтээлийн жагсаалт'));
push(bullet('Django Software Foundation. Django 4.2 Documentation. docs.djangoproject.com'));
push(bullet('Tailwind Labs. Tailwind CSS v4 Documentation. tailwindcss.com'));
push(bullet('Програм хангамж хөгжүүлэлтийн процесс хичээлийн лекц, лабораторийн ажлын удирдамжууд (Лаб 1–11).'));
push(bullet('Van Rossum, G. et al. PEP 8 — Style Guide for Python Code.'));
push(bullet('OWASP Foundation. OWASP Top 10 (Лаб 7-д ашигласан).'));

// 8. appendices ----------------------------------------------------------------
push(h1('8', 'Хавсралтууд'));
push(bullet('Хавсралт А — Use case-ийн бүрэн тодорхойлолт: docs/use-case-spec.md'));
push(bullet('Хавсралт Б — Лабораторийн ажлын тайлангууд (Лаб 1–11): docs/lab-reports/'));
push(bullet('Хавсралт В — Диаграмын бүрэн жагсаалт, арга зүйн дараалал: docs/diagrams/README.md'));
push(bullet('Хавсралт Г — Бие даалтын ажил №1 (компанийн судалгаа): docs/bie-daalt/bie-daalt-1-smart-logic.docx'));

// ==================================================================== assemble
const tocSection = [
  h1('', 'Агуулга').children ? null : null,
];
const agenda = new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 0, after: 160 },
  children: [new TextRun({ text: 'Агуулга', font: FONT, size: 28, bold: true })],
});
const tocField = new TableOfContents('Агуулга', { hyperlink: true, headingStyleRange: '1-2' });

const figList = new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 0, after: 160 },
  children: [new TextRun({ text: 'Зургийн жагсаалт', font: FONT, size: 28, bold: true })],
});
const figListBody = figures.map((f) => p(f, { after: 80, size: 22 }));

const tabList = new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 0, after: 160 },
  children: [new TextRun({ text: 'Хүснэгтийн жагсаалт', font: FONT, size: 28, bold: true })],
});
const tabListBody = tables.map((t) => p(t, { after: 80, size: 22 }));

const doc = new Document({
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1418, bottom: 1418, left: 1701, right: 1134 } } },
    children: [
      ...titlePage,
      new Paragraph({ children: [], pageBreakBefore: true }),
      agenda, tocField,
      new Paragraph({ children: [], pageBreakBefore: true }),
      figList, ...figListBody,
      new Paragraph({ children: [], pageBreakBefore: true }),
      tabList, ...tabListBody,
      new Paragraph({ children: [], pageBreakBefore: true }),
      ...children,
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.writeFileSync(OUT, buf);
  console.log('wrote', OUT, buf.length, 'bytes, figures:', figures.length, 'tables:', tables.length);
});
