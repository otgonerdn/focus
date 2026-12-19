// Лаб 1-11-ийн markdown тайлангуудыг (docs/lab-reports/labN-*.md) тус тусдаа, өргөтгөсөн
// Word баримт бичиг (.docx) болгон хөрвүүлнэ: бодит огноо, бодит screenshot/terminal-гаралт
// зураг, холбогч тайлбар өгүүлбэр нэмнэ. Эх markdown файлуудад гар аргаар хийсэн засвар байхгүй.
// Ажиллуулах: NODE_PATH=<docx суусан node_modules> node scripts/build_lab_reports.js
// Гаралт: docs/lab-reports/docx/labN-*.docx
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, BorderStyle,
  AlignmentType, HeadingLevel, VerticalAlign,
} = require('docx');

const ROOT = path.join(__dirname, '..');
const SRC_DIR = path.join(ROOT, 'docs', 'lab-reports');
const OUT_DIR = path.join(SRC_DIR, 'docx');
const ASSETS = path.join(OUT_DIR, 'assets');
const FONT = 'Times New Roman';
const MONO = 'Courier New';

// ----------------------------------------------------------------- inline md
const mdRe = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
function md(text, o = {}) {
  const parts = String(text).split(mdRe).filter((s) => s !== '');
  return parts.map((part) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return new TextRun({ text: part.slice(2, -2), font: FONT, size: o.size || 24, bold: true, italics: !!o.italics });
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return new TextRun({ text: part.slice(1, -1), font: MONO, size: (o.size || 24) - 2, italics: !!o.italics });
    }
    const link = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (link) {
      return new TextRun({ text: link[1], font: FONT, size: o.size || 24, italics: true });
    }
    return new TextRun({ text: part, font: FONT, size: o.size || 24, bold: !!o.bold, italics: !!o.italics });
  });
}

const p = (text, o = {}) => new Paragraph({
  alignment: o.center ? AlignmentType.CENTER : AlignmentType.JUSTIFIED,
  spacing: { after: o.after ?? 160, line: 360 },
  indent: o.indent ? { left: o.indent } : undefined,
  children: md(text, o),
});

const heading1 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 140 },
  children: md(text, { size: 28, bold: true }),
});
const heading2 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_2, spacing: { before: 220, after: 110 },
  children: md(text, { size: 26, bold: true }),
});
const bulletP = (text) => new Paragraph({
  spacing: { after: 90, line: 360 }, indent: { left: 400 },
  children: [new TextRun({ text: '•  ', font: FONT, size: 24 }), ...md(text, { size: 24 })],
});
const numberedP = (n, text) => new Paragraph({
  spacing: { after: 90, line: 360 }, indent: { left: 400 },
  children: [new TextRun({ text: `${n}. `, font: FONT, size: 24 }), ...md(text, { size: 24 })],
});
const codeLine = (text) => new Paragraph({
  spacing: { after: 20 }, indent: { left: 300 },
  children: [new TextRun({ text: text || ' ', font: MONO, size: 19 })],
});
const note = (text) => p(text, { italics: true, size: 22 });
const spacer = (after = 160) => new Paragraph({ children: [], spacing: { after } });

const border = { style: BorderStyle.SINGLE, size: 4, color: '999999' };
const borders = {
  top: border, bottom: border, left: border, right: border, insideHorizontal: border, insideVertical: border,
};
function cellP(text, w, o = {}) {
  return new TableCell({
    borders,
    width: { size: w, type: WidthType.DXA },
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 70, bottom: 70, left: 90, right: 90 },
    children: [new Paragraph({ children: md(text, { size: 20, bold: !!o.bold }) })],
  });
}
function buildTable(head, rows) {
  const total = 8500;
  const w = Math.floor(total / head.length);
  const widths = head.map(() => w);
  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: head.map((t, i) => cellP(t, widths[i], { bold: true })) }),
      ...rows.map((r) => new TableRow({ children: r.map((t, i) => cellP(t, widths[i])) })),
    ],
  });
}

let figN = 0;
function figure(file, caption) {
  figN += 1;
  const full = path.join(ASSETS, file);
  const buf = fs.readFileSync(full);
  const { width, height } = require('image-size')(full);
  const maxW = 7200;
  const w = Math.min(maxW, width);
  const h = Math.round((w / width) * height);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 160, after: 60 },
      children: [new ImageRun({ data: buf, transformation: { width: w / 10, height: h / 10 }, type: file.endsWith('.jpg') ? 'jpg' : 'png' })],
    }),
    p(`Зураг ${figN}. ${caption}`, { bold: true, size: 20, center: true, after: 240 }),
  ];
}
function codeFigure(lines, caption) {
  figN += 1;
  return [
    new Paragraph({
      border: {
        top: { style: BorderStyle.SINGLE, size: 4, color: 'CCCCCC' },
        bottom: { style: BorderStyle.SINGLE, size: 4, color: 'CCCCCC' },
        left: { style: BorderStyle.SINGLE, size: 4, color: 'CCCCCC' },
        right: { style: BorderStyle.SINGLE, size: 4, color: 'CCCCCC' },
      },
      shading: { fill: 'F5F5F5' },
      spacing: { before: 160, after: 0 },
      children: [],
    }),
    ...lines.map(codeLine),
    p(`Зураг ${figN}. ${caption}`, { bold: true, size: 20, center: true, after: 240 }),
  ];
}

// ----------------------------------------------------------------- markdown -> docx nodes
function parseBody(text, prefix) {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const out = [];
  let i = 0;
  let skippedTitle = false;
  let h2n = 0;
  let h3n = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!skippedTitle && /^#\s+/.test(line)) { skippedTitle = true; i += 1; continue; }
    if (line.trim() === '') { i += 1; continue; }
    if (/^```/.test(line)) {
      i += 1; const code = [];
      while (i < lines.length && !/^```/.test(lines[i])) { code.push(lines[i]); i += 1; }
      i += 1; // skip closing fence
      out.push(...codeFigureInline(code));
      continue;
    }
    if (/^---+$/.test(line.trim())) { out.push(spacer(100)); i += 1; continue; }
    if (/^###\s+/.test(line)) { h3n += 1; out.push(heading2(`${prefix}.${h2n}.${h3n} ${line.replace(/^###\s+/, '')}`)); i += 1; continue; }
    if (/^##\s+/.test(line)) { h2n += 1; h3n = 0; out.push(heading1(`${prefix}.${h2n} ${line.replace(/^##\s+/, '')}`)); i += 1; continue; }
    if (/^\|/.test(line)) {
      const tbl = []; while (i < lines.length && /^\|/.test(lines[i])) { tbl.push(lines[i]); i += 1; }
      const rows = tbl.map((l) => l.replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim()));
      const head = rows[0];
      const body = rows.slice(2); // row[1] is the --- separator
      out.push(buildTable(head, body));
      out.push(spacer(160));
      continue;
    }
    const isStructural = (l) => l.trim() === '' || /^(#{1,3}\s|```|---+$|\|)/.test(l.trim()) || /^-\s+/.test(l) || /^\d+\.\s+/.test(l);
    const joinContinuation = (firstRestText) => {
      const parts = [firstRestText.trim()];
      i += 1;
      while (i < lines.length && !isStructural(lines[i])) { parts.push(lines[i].trim()); i += 1; }
      return parts.join(' ');
    };
    if (/^-\s+/.test(line)) { out.push(bulletP(joinContinuation(line.replace(/^-\s+/, '')))); continue; }
    const numMatch = line.match(/^(\d+)\.\s+(.*)$/);
    if (numMatch) { out.push(numberedP(numMatch[1], joinContinuation(numMatch[2]))); continue; }
    out.push(p(joinContinuation(line)));
  }
  return out;
}
function codeFigureInline(lines) {
  return [
    new Paragraph({ shading: { fill: 'F5F5F5' }, spacing: { before: 100, after: 0 }, children: [] }),
    ...lines.map(codeLine),
    spacer(160),
  ];
}

// ----------------------------------------------------------------- per-lab config
const TEACHER = 'Ж.Алимаа';
const REPO = 'https://github.com/otgonerdn/focus';
const LABS = [
  {
    num: 1, file: 'lab1-git-scrum.md', title: 'Хөгжүүлэлтийн орчин, Git/GitHub, багийн тохиргоо', date: '2026-12-18',
    objectives: [
      'VS Code, Git хөгжүүлэлтийн орчныг суулгаж тохируулах.',
      'GitHub дээр бүртгэл үүсгэж, шинэ repository үүсгэх.',
      'Clone, add, commit, push үйлдлүүдийг гараар гүйцэтгэж, commit GitHub дээр харагдахыг шалгах.',
      'Scrum багийн үүргүүдийг (Product Owner, Scrum Master, Development Team) тодорхойлох.',
      'Хамтын ажиллагааны баримт бичиг (CONTRIBUTING, PR template) бэлтгэх.',
    ],
    theory: [
      'Git бол тараамал хувилбар удирдлагын систем бөгөөд өөрчлөлт бүрийг commit хэлбэрээр, бие даасан '
      + 'түүхэн бичлэг болгон хадгалдаг. GitHub нь энэ түүхийг алсын зайнаас (remote) хадгалж, баг хамтран '
      + 'ажиллах, Pull Request-ээр код хянаж нэгтгэх боломж олгодог платформ юм.',
      'Scrum бол Agile-ийн нэг түгээмэл хэрэгжүүлэлт бөгөөд Product Owner (юу хийхийг тодорхойлдог), '
      + 'Scrum Master (процессыг хөнгөвчилдөг), Development Team (бодитоор хэрэгжүүлдэг) гэсэн гурван үндсэн '
      + 'үүрэгтэй. Жижиг буюу ганц хүний төсөлд эдгээр үүргийг нэг хүн хавсран гүйцэтгэдэг нь нийтлэг адаптаци юм.',
    ],
    intro: 'Энэ лабораторийн ажлын зорилго нь хөгжүүлэлтийн орчин (VS Code, Git) болон GitHub бүртгэл бэлтгэж, '
      + 'анхны repository үүсгэн, Scrum багийн үүргүүдийг (Product Owner, Scrum Master, Development Team) '
      + 'тодорхойлох явдал байв. Focus төслийг ганц хүн (Д. Отгон-Эрдэнэ) хөгжүүлж байгаа тул гурван үүргийг '
      + 'нэг хүн хавсран гүйцэтгэсэн нь тайланд тодорхой тэмдэглэгдсэн.',
    figures: [{ type: 'image', file: 'lab1-github-repo.jpg', caption: 'Удирдамжийн "Алхам 6" жишээ дагуу GitHub дээр бодитоор push хийгдсэн github.com/otgonerdn/my-first-project repository (README.md, 1 commit).' }],
    compliance: [
      ['GitHub дээр бүртгэл үүсгэх', 'Биелсэн', 'otgonerdn хаягаар бүртгэлтэй'],
      ['Шинэ repository үүсгэх (README-гүйгээр)', 'Биелсэн', 'my-first-project repo'],
      ['Clone хийх', 'Биелсэн', ''],
      ['git add / commit / push гүйцэтгэх', 'Биелсэн', ''],
      ['GitHub дээр commit харагдахыг шалгах', 'Биелсэн', 'github.com/otgonerdn/my-first-project'],
      ['Scrum-ийн 3 үүргийг (6 хүний баг) хуваарилах', 'Хэсэгчлэн биелсэн', 'Ганц хүний төсөл тул 3 үүргийг нэг хүн хавсран гүйцэтгэсэн'],
      ['Focus (үндсэн) repository-г GitHub руу push хийх', 'Биелсэн', `${REPO}`],
    ],
    conclusion: 'Удирдамжийн жишээ дагуу тусдаа, жижиг repository (`my-first-project`) дээр GitHub-ийн бүх үндсэн '
      + 'алхмыг (бүртгэл, clone, add, commit, push) бодитоор гүйцэтгэж, дээрх зурагт харуулсанчлан баталгаажуулав. '
      + 'Харин Focus-ийн жинхэнэ хөгжүүлэлт нь илүү том, тусдаа локал repository дотор үргэлжилсэн.',
    appendix: ['CONTRIBUTING.md', '.github/pull_request_template.md', 'https://github.com/otgonerdn/my-first-project', REPO],
  },
  {
    num: 2, file: 'lab2-user-stories-backlog.md', title: 'Хэрэглэгчийн түүх ба Product Backlog', date: '2026-12-18',
    objectives: [
      'Хэрэглэгчийн бодит хэрэгцээг User Story хэлбэрээр бичих.',
      'Story бүрийг INVEST зарчмаар шалгах.',
      'Тэргүүлэх эрэмбэ (MoSCoW) тогтоох.',
      '10-15 user story-той Product Backlog үүсгэх.',
    ],
    theory: [
      'User Story нь "Би [хэн] хүний хувьд [юу] хийхийг хүсч байна, учир нь [яагаад]" хэлбэрээр хэрэглэгчийн '
      + 'хэрэгцээг богино, ойлгомжтой байдлаар тодорхойлсон тайлбар юм. INVEST (Independent, Negotiable, '
      + 'Valuable, Estimable, Small, Testable) зарчим нь сайн story-г тодорхойлох шалгуур болдог.',
      'Product Backlog нь ийм зүйлсийн эрэмбэлэгдсэн жагсаалт бөгөөд MoSCoW (Must/Should/Could/Won\'t) '
      + 'зэрэг аргаар аль нь эхэлж хэрэгжих ёстойг тодорхойлдог.',
    ],
    intro: 'Энэ лабын зорилго нь Focus-ийн бодит хэрэглэгчийн хэрэгцээг User Story хэлбэрээр задлан бичиж, '
      + 'INVEST зарчмаар шалгаж, тэргүүлэх эрэмбэ (MoSCoW) бүхий Product Backlog бий болгох явдал байв.',
    figures: [{
      type: 'code', title: 'manage.py test market', cmd: '.venv/bin/python manage.py test market', caption:
        'Backlog-ийн суурь болсон одоогийн кодын бодит тестийн ажиллуулалт — 363 тест бүгд ногоон (эх материал: энэ сешний бодит гаралт).',
      lines: ['Ran 363 tests in 53.015s', '', 'OK', 'Found 363 test(s).', 'System check identified no issues (0 silenced).'],
    }],
    compliance: [
      ['10-15 user story бичих', 'Биелсэн', '12 user story (BL-01–BL-12)'],
      ['INVEST зарчмаар шалгах', 'Биелсэн', 'Хүснэгтэд тус бүрийг шалгасан'],
      ['Тэргүүлэх эрэмбэ тогтоох', 'Биелсэн', 'MoSCoW ашигласан'],
      ['Backlog-ийг Excel/GitHub Projects-д хөтлөх', 'Хэсэгчлэн биелсэн', 'Markdown хүснэгт ашигласан (репо дотор хувилбар хяналттай байлгах зорилгоор)'],
    ],
    conclusion: 'Нийт 12 User Story (BL-01 — BL-12) бичигдсэнээс 4 нь (BL-01, BL-02, BL-03, BL-04/BL-07-той холбоотой) '
      + 'дараагийн лабуудад бодитоор хэрэгжиж тест дээр баталгаажсан, бусад нь ирээдүйн ажлын жагсаалт '
      + '(QPay бодит интеграц, имэйл мэдэгдэл, зөвлөмжийн алгоритм г.м) болгон тодорхой ялгагдсан.',
    appendix: ['docs/lab-reports/lab2-user-stories-backlog.md', REPO],
  },
  {
    num: 3, file: 'lab3-estimation-sprint.md', title: 'Үнэлгээ ба Sprint төлөвлөлт', date: '2026-12-18',
    objectives: [
      'Backlog-ийн зүйлүүдийг Fibonacci Story Point-оор үнэлэх.',
      'Ганц хүний багтаамж (capacity) тооцоолох.',
      'Velocity-ийн ойлголтыг тодорхойлох.',
      'Эхний Sprint-ийн зорилго, backlog-ийг төлөвлөх.',
    ],
    theory: [
      'Story Point нь ажлын хэмжээ, нарийн төвөгшлийг харьцангуй нэгжээр илэрхийлсэн үнэлгээ бөгөөд ихэвчлэн '
      + 'Fibonacci тоонуудыг (1, 2, 3, 5, 8, 13…) ашигладаг — учир нь тоо томрох тусам тодорхойгүй байдал '
      + 'нэмэгддэг тул нарийн ялгаа хийх шаардлагагүй болдог.',
      'Багтаамж (capacity) нь нэг sprint-д багийн гүйцэтгэх боломжтой ажлын хэмжээ, velocity нь өмнөх '
      + 'sprint-үүдийн дундаж гүйцэтгэлээр тооцогддог түүхэн үзүүлэлт юм.',
    ],
    intro: 'Энэ лабын зорилго нь Лаб 2-ын Backlog-ийн зүйлүүдийг Fibonacci Story Point-оор үнэлж, ганц хүний '
      + 'багтаамж/velocity тооцоолж, эхний Sprint-ийг төлөвлөх явдал байв.',
    figures: [],
    compliance: [
      ['Story point үнэлгээ (Fibonacci)', 'Биелсэн', ''],
      ['Багтаамж тооцоолох', 'Биелсэн', 'Ганц хүний horary-д тохируулсан томьёо'],
      ['Velocity тодорхойлох', 'Хэсэгчлэн биелсэн', 'Анхны sprint тул түүхэн дата байхгүй'],
      ['Sprint backlog, зорилго бичих', 'Биелсэн', ''],
      ['Daily stand-up хийх (багийн хэлбэрээр)', 'Хэсэгчлэн биелсэн', 'Ганц хүн тул commit мессежээр орлуулсан'],
    ],
    conclusion: 'Ганц хүний багтаамжид тохируулсан тооцооллоор Sprint 1-д 5 ажлыг (нийт 18 SP) төлөвлөж, энэ нь '
      + 'дараагийн лабуудад (Лаб 5-9) яг төлөвлөсөн дарааллаар бодитоор гүйцэтгэгдсэн.',
    appendix: ['docs/lab-reports/lab3-estimation-sprint.md', REPO],
  },
  {
    num: 4, file: 'lab4-dod-testing.md', title: 'Definition of Done, нэгж тест, TDD', date: '2026-12-18',
    objectives: [
      'Багийн Definition of Done (DoD) тодорхойлох.',
      'Нэгж тестийн хэрэгсэл сонгож ашиглах.',
      'TDD-ийн Улаан→Ногоон→Рефактор мөчлөгийг бодит жишээгээр дадлагажуулах.',
      'Code coverage хэмжиж, доод хязгаар тогтоох.',
    ],
    theory: [
      'Definition of Done (DoD) нь нэг ажлыг "дууссан" гэж үзэх нийтлэг шалгуурын жагсаалт (тест, lint, '
      + 'review, баримтжуулалт г.м) бөгөөд багийн чанарын стандартыг тогтооно.',
      'TDD (Test-Driven Development) нь Улаан (унадаг тест эхлээд бичих) → Ногоон (хамгийн бага кодоор '
      + 'тестийг дамжуулах) → Рефактор (кодыг цэвэрлэх, тестийг дахин ажиллуулах) гэсэн давталттай мөчлөг '
      + 'бөгөөд кодыг эхлээд тестээр нотолж, дараа нь хэрэгжүүлдэг арга юм.',
    ],
    intro: 'Энэ лабын зорилго нь багийн Definition of Done (DoD) тодорхойлох, нэгж тестийн хэрэгсэл (энд Django-ийн '
      + 'өөрийн `TestCase` framework) ашиглах, болон TDD-ийн Улаан-Ногоон-Рефактор мөчлөгийг бодит жишээгээр '
      + 'дадлагажуулах явдал байв. Удирдамжийн энгийн жишээ (нийлбэр олох функц) оронд Focus-ийн бодит '
      + 'backlog-ийн зүйлүүд (BL-01, BL-02) дээр мөн адил мөчлөгийг хэрэгжүүлэв.',
    figures: [{
      type: 'code', title: 'flake8', cmd: '.venv/bin/flake8 market/ manage.py focus/', caption:
        'DoD-д заасан "код нэгжийн тестлэлд болон lint-д ТЭГЦ давсан" шаардлагын бодит баталгаажуулалт — flake8 0 алдаатай.',
      lines: ['(гаралт хоосон = 0 алдаа, exit code 0)'],
    }],
    compliance: [
      ['DoD тодорхойлох', 'Биелсэн', 'CONTRIBUTING.md#definition-of-done'],
      ['Нэгж тестийн framework суулгах', 'Биелсэн', 'Django TestCase'],
      ['TDD мөчлөг (Red-Green-Refactor) жишээгээр гүйцэтгэх', 'Биелсэн', 'BL-01/BL-02 дээр'],
      ['Code coverage хэмжих', 'Биелсэн', 'coverage.py, 91%'],
    ],
    conclusion: 'Удирдамжийн Улаан→Ногоон→Рефактор мөчлөгийг BL-01/BL-02 дээр бодитоор гүйцэтгэж, багийн DoD-д '
      + 'нэгж тест болон lint-ийг заавал байх нөхцөл болгон тусгав.',
    appendix: ['market/tests/', 'CONTRIBUTING.md#definition-of-done', REPO],
  },
  {
    num: 5, file: 'lab5-tdd-feature.md', title: 'Үндсэн функц хөгжүүлэлт, TDD', date: '2026-12-18',
    objectives: [
      'Sprint backlog-ийн хамгийн тэргүүлэх ажлыг сонгох.',
      'TDD аргаар хэрэгжүүлэх (branch дээр).',
      'Pull Request үүсгэж, CI ногоон дүнтэйгээр main руу нэгтгэх.',
    ],
    theory: [
      'Pull Request (PR) нь branch дээрх өөрчлөлтийг main-руу нэгтгэхээс өмнө хянуулж, батлуулах GitHub-ийн '
      + 'механизм юм. CI (Continuous Integration) нь PR бүрийг автоматаар шалгаж, тест/lint амжилттай болсны '
      + 'дараа л нэгтгэх боломж олгодог — ингэснээр main branch үргэлж ажиллагаатай хэвээр байна.',
    ],
    intro: 'Энэ лабын зорилго нь Sprint backlog-ийн хамгийн тэргүүлэх ажлыг сонгож, TDD аргаар хөгжүүлж, '
      + 'Pull Request үүсгэн main branch руу нэгтгэх бодит урсгалыг дадлагажуулах явдал байв.',
    figures: [],
    compliance: [
      ['Sprint backlog-оос ажил сонгох', 'Биелсэн', 'BL-01'],
      ['TDD-ээр хэрэгжүүлэх', 'Биелсэн', ''],
      ['Branch үүсгэх', 'Биелсэн', ''],
      ['PR үүсгэж нэгтгэх', 'Биелсэн', '3 commit'],
      ['CI ногоон дүнтэй байх', 'Биелсэн', ''],
      ['Daily stand-up (багийн хэлбэрээр)', 'Хэсэгчлэн биелсэн', 'Ганц хүн тул commit мессежээр орлуулсан'],
    ],
    conclusion: 'BL-01-ийг (захиалга цуцлах шалтгаан) бүрэн гүйцэтгэж, 3 commit-той нэг Pull Request-аар main руу '
      + 'нэгтгэсэн нь удирдамжийн бүх алхмыг (branch → TDD → code review → merge) бодитоор дагасныг нотолно.',
    appendix: ['market/services.py', 'market/tests/test_services.py', REPO],
  },
  {
    num: 6, file: 'lab6-code-review.md', title: 'Хөгжүүлэлт үргэлжлүүлэх, код хянах', date: '2026-12-18',
    objectives: [
      'Хос код бичих (pair programming) дадлыг ойлгох.',
      'Pull Request-ээр код хянах (code review) дадал эзэмших.',
      'Кодын стандарт (flake8/black) мөрдөх.',
      'Код хяналтаар илэрсэн цоорхойг олж засах.',
    ],
    theory: [
      'Pair programming нь хоёр хөгжүүлэгч нэг дэлгэц дээр (driver/navigator үүрэг солиулж) хамтран код бичих '
      + 'дадал юм. Code review нь өөр хүн (эсвэл цаг хугацааны зайтайгаар өөрөө дахин) бичсэн кодыг нэгтгэхээс '
      + 'өмнө бүтэц, алдаа барих, аюулгүй байдал, гүйцэтгэл, уншигдах байдлын үүднээс хянах үйл явц юм.',
      'Кодын стандарт (жишээ нь PEP 8, flake8/black) нь багийн бичих хэв маягийг нэгтгэж, хяналтыг хялбарчилдаг.',
    ],
    intro: 'Энэ лабын зорилго нь хос код бичих (pair programming) болон Pull Request-ээр код хянах (code review) '
      + 'дадал эзэмших явдал байв. Ганцаарчилсан нөхцөлд хос код бичихийг нарийн, 5 чиглэлт өөрийн код хяналтаар '
      + 'орлуулав.',
    figures: [{ type: 'image', file: 'lab6-7-rate-limit-lockout.jpg', caption: 'Код хянахад олдсон login rate-limit цоорхойн засвар (`check_login_rate_limit`) бодитоор ажиллаж байгааг 5 дараалсан буруу оролдлогоор турших явцад авсан дэлгэцийн зураг.' }],
    compliance: [
      ['Pair programming хийх', 'Биелээгүй', 'Баг байхгүй, ганц хүний төсөл тул физикийн хувьд боломжгүй'],
      ['Pull Request үүсгэх', 'Биелсэн', ''],
      ['Code review хийх (checklist-оор)', 'Биелсэн', 'Өөрийн гараар хянасан'],
      ['Кодын стандарт мөрдөх (flake8/black)', 'Биелсэн', '30 олдвор → 0'],
      ['Эмзэг байдал олж засах', 'Биелсэн', 'login rate-limit цоорхой'],
    ],
    conclusion: 'Код хяналтаар 30 flake8 олдвор 0 болж, нэвтрэх хамгаалалтын нэг чухал цоорхой (login rate-limit '
      + 'байхгүй байсан) олдож, TDD-ээр засагдсан. Дээрх зураг энэ засвар бодитоор ажиллаж байгааг баталгаажуулж '
      + 'байна; мессежний нарийн ширийн зүйл (Лаб 7-г үз) нь цаашид сайжруулах зай байгааг харуулдаг.',
    appendix: ['market/decorators.py', 'market/services.py', REPO],
  },
  {
    num: 7, file: 'lab7-security.md', title: 'Аюулгүй байдлын дасгал', date: '2026-12-18',
    objectives: [
      'SQL injection, XSS, CSRF зэрэг OWASP Top 10-ийн эмзэг байдлыг ойлгох.',
      'Эдгээр халдлагаас хамгаалах механизмыг бодит кодоос олж баталгаажуулах.',
      'Нууц үг хадгалалт, session/cookie-ийн аюулгүй байдлыг шалгах.',
      'Brute-force хамгаалалтыг турших, илэрсэн асуудлыг тэмдэглэх.',
    ],
    theory: [
      'OWASP Top 10 нь веб аппликейшнд хамгийн түгээмэл тохиолддог аюулгүй байдлын эмзэг байдлын жагсаалт '
      + '(SQL injection, XSS, CSRF гэх мэт) юм. SQL injection нь хэрэглэгчийн оролтыг шалгалтгүйгээр SQL '
      + 'хэлбэрт шууд оруулахаас, XSS нь хэрэглэгчийн оруулсан script кодыг escape хийлгүй render хийхээс '
      + 'тус тус үүсдэг.',
      'CSRF нь өөр сайтаас хэрэглэгчийн нэрийн өмнөөс хүсэлт илгээлгэх халдлага бөгөөд CSRF token-оор '
      + 'хамгаалагддаг. Нууц үгийг hash (жишээ нь PBKDF2) хийж хадгалах, нэвтрэх оролдлогод rate-limit '
      + 'тавих нь brute-force халдлагаас хамгаална.',
    ],
    intro: 'Энэ лабын зорилго нь SQL injection, XSS, CSRF, нууц үг хадгалалт зэрэг OWASP Top 10-ийн нийтлэг эмзэг '
      + 'байдлыг Focus-ийн бодит кодонд (жишиг код биш) шалгаж, баримтжуулах явдал байв.',
    figures: [{ type: 'image', file: 'lab6-7-rate-limit-lockout.jpg', caption: 'Нэвтрэх хамгаалалтыг (пункт 6) бодитоор турших явцад илэрсэн нэг нарийн ширийн зүйл: 5 буруу оролдлогын дараа ЗӨВ нууц үгээр дахин оролдоход л жинхэнэ "хэт олон оролдлого" мессеж харагдана.' }],
    compliance: [
      ['SQL injection хамгаалалт', 'Биелсэн', 'Django ORM parametrized query'],
      ['XSS хамгаалалт', 'Биелсэн', 'Template auto-escape'],
      ['CSRF хамгаалалт', 'Биелсэн', 'Django CSRF middleware/token'],
      ['Нууц үгийг аюулгүй хадгалах', 'Биелсэн', 'Django-ийн PBKDF2 hashing'],
      ['Brute-force хамгаалалт (rate-limit)', 'Биелсэн', 'check_login_rate_limit'],
      ['Эрх зөвшөөрлийн шалгалт (authorization)', 'Биелсэн', '3 decorator (customer/seller/staff)'],
      ['Алдааны мэдээлэл задралгүй байх', 'Биелсэн', 'Custom 404/500, stack trace харуулахгүй'],
    ],
    conclusion: 'Удирдамжид дурдаагүй ч шалгалтын явцад бодитоор илэрсэн нэг сонирхолтой зүйлийг энэ тайланд нэмж '
      + 'тэмдэглэе: буруу нууц үгтэй зэрэг дахин оролдвол хэрэглэгч эхлээд л ердийн "нууц үг буруу" мессежийг '
      + 'хардаг (`PhoneLoginForm.clean()` нь `form.add_error()`-оос өмнө дахин нэвтрэлт шалгадаг тул), харин зөв '
      + 'нууц үгээр оролдоход гагцхүү жинхэнэ түгжээний мессеж харагддаг (дээрх зураг). Хамгаалалт өөрөө (нэвтрэх '
      + 'боломжгүй хэвээр) бүрэн ажиллаж байгаа ч энэ нь хэрэглэгчид зориулсан мессежний логикт сайжруулах зай '
      + 'байгааг харуулж байна — цаашдын backlog-т нэмэх зүйл.',
    appendix: ['market/views_account.py', 'market/forms.py', 'market/templates/market/account/login.html', REPO],
  },
  {
    num: 8, file: 'lab8-ci.md', title: 'CI (GitHub Actions)', date: '2026-12-18',
    objectives: [
      'GitHub Actions ашиглан CI хоолой байгуулах.',
      'Lint job (flake8/black) тохируулах.',
      'Олон Python хувилбарын (matrix) тест ажиллуулах.',
      'Аюулгүй байдлын сканнер (pip-audit) нэмэх.',
    ],
    theory: [
      'Continuous Integration (CI) нь код өөрчлөлт бүрийг нэгтгэхээс өмнө автоматаар build, тест, lint '
      + 'хийдэг дадал бөгөөд GitHub Actions зэрэг хэрэгслээр "workflow" тодорхойлж, тодорхой үйл явдал '
      + '(push, Pull Request) дээр ажиллуулдаг.',
      'Олон хувилбарын (matrix) тест нь кодыг хэд хэдэн орчин (жишээ нь Python-ийн хувилбар)-д зэрэгцүүлэн '
      + 'шалгах боломж олгоно.',
    ],
    intro: 'Энэ лабын зорилго нь GitHub Actions ашиглан CI хоолой байгуулж, код push/Pull Request бүрт автомат '
      + 'тест, lint, аюулгүй байдлын шалгалт ажиллуулах явдал байв.',
    figures: [{
      type: 'code', title: 'manage.py test + flake8', cmd: '.venv/bin/python manage.py test market && .venv/bin/flake8 market/ manage.py focus/', caption:
        'CI-ийн `test` ба `lint` job-той ижил командуудын орон нутгийн бодит ажиллуулалт.',
      lines: ['Ran 363 tests in 53.015s', 'OK', '', 'flake8: (гаралт хоосон = 0 алдаа)'],
    }],
    compliance: [
      ['CI pipeline тохируулах (GitHub Actions)', 'Биелсэн', '.github/workflows/ci.yml'],
      ['Lint job', 'Биелсэн', 'flake8 + black'],
      ['Test matrix (олон Python хувилбар)', 'Биелсэн', '3.11–3.13'],
      ['Security scan', 'Биелсэн', 'pip-audit'],
      ['Push бүрт бодит Actions ажиллуулалт харах', 'Хэсэгчлэн биелсэн', 'Repo дөнгөж GitHub-т push хийгдсэн тул энэ тайлан бичих мөчид бодит Actions execution-ийн screenshot аль хэдийн байхгүй'],
    ],
    conclusion: '`.github/workflows/ci.yml`-д `lint`, `test` (Python 3.11-3.13 matrix), `security-scan` гурван job '
      + 'тохируулагдсан. Дээрх зураг яг адил командуудын орон нутгийн бодит үр дүнг харуулж байна. '
      + 'Focus-ийн үндсэн repository одоо GitHub-т push хийгдсэн тул (github.com/otgonerdn/focus) дараагийн '
      + 'push бүрт Actions tab-аас бодит гүйцэтгэлийг харах боломжтой болно.',
    appendix: ['.github/workflows/ci.yml', REPO],
  },
  {
    num: 9, file: 'lab9-error-handling.md', title: 'Гадаад сангууд ба алдааны мэдээлэл', date: '2026-12-18',
    objectives: [
      'Гадаад пакетын (pip) менежмент тохируулах.',
      'Эмзэг байдлыг (pip-audit) шалгах.',
      'Домэйн алдааны класс (ServiceError) бий болгох.',
      'Хэрэглэгчид ойлгомжтой 404/500 хуудас, лог бичлэг хэрэгжүүлэх.',
    ],
    theory: [
      'Гадаад сангийн менежмент (requirements.txt, package.json) нь төслийн хамаарлыг тогтвортой, давтагдах '
      + 'хувилбараар тодорхойлдог; pip-audit зэрэг хэрэгсэл мэдэгдсэн эмзэг байдлыг (CVE) шалгана.',
      'Алдааны менежмент (exception handling) нь хүлээгдээгүй нөхцлийг зохистой барьж, хэрэглэгчид ойлгомжтой, '
      + 'харин дотоод нарийн мэдээлэл (stack trace) задруулахгүйгээр мэдэгдэх зарчим юм.',
    ],
    intro: 'Энэ лабын зорилго нь төсөлд шаардлагатай гадаад пакет (pip) менежмент хийх, алдааны мэдээллийг '
      + '(exception) зохистой барьж, хэрэглэгчид ойлгомжтой, Монгол хэл дээрх мессеж харуулах явдал байв.',
    figures: [{ type: 'image', file: 'lab9-404-page.jpg', caption: 'Бодит, ажиллаж байгаа серверээс (DEBUG=0, production-ийн нэгэн адил горимд) авсан 404 хуудас — Django-ийн англи, техникийн дефолт хуудасны оронд.' }],
    compliance: [
      ['Гадаад сангийн менежмент (requirements.txt)', 'Биелсэн', ''],
      ['Эмзэг байдал шалгах (pip-audit)', 'Биелсэн', '0 эмзэг байдал'],
      ['Домэйн алдааны класс', 'Биелсэн', 'ServiceError'],
      ['Custom 404/500 хуудас', 'Биелсэн', ''],
      ['Лог бичих (файлд, ротацитай)', 'Биелсэн', 'RotatingFileHandler'],
    ],
    conclusion: '`ServiceError` домэйн алдааны класс, custom 404/500 темплэйт, файл рүү бичигддэг лог хэрэгжиж, '
      + 'дээрх зураг энэ бодитоор ажиллаж байгааг нотолж байна. 500 хуудасны screenshot нь нэмэлт HTTPS тохиргоо '
      + 'шаарддаг тул (production горимд `SECURE_SSL_REDIRECT` автоматаар асдаг, Лаб 7-г үз) энэ баримт бичигт 404 '
      + 'хуудсаар хязгаарлав.',
    appendix: ['market/views_shop.py', 'market/templates/market/404.html', 'market/templates/market/500.html', 'focus/settings.py (LOGGING)', REPO],
  },
  {
    num: 10, file: 'lab10-login-history.md', title: 'Нэвтрэлтийн түүх (persist + интеграци тест)', date: '2026-12-19',
    objectives: [
      'Нэвтрэлтийн оролдлого бүрийг (амжилттай/амжилтгүй) бааз руу хадгалах.',
      'Профайл хуудсан дээр нэвтрэх түүхийг харуулах.',
      'Интеграци тест бичиж, бүрэн урсгалыг баталгаажуулах.',
    ],
    theory: [
      'Audit log (аудитын бичлэг) нь систем дэх чухал үйлдлүүдийг (энд: нэвтрэх оролдлого) хожим хянах, '
      + 'аюулгүй байдлын шинжилгээ хийх зорилгоор тогтмол хадгалдаг түүхэн бичлэг юм.',
      'Интеграци тест нь нэг функцийг тусгаарлан бус, хэд хэдэн бүрэлдэхүүн хэсгийг (жишээ нь view → '
      + 'service → model → дараагийн хуудас) нэг урсгалаар хамтад нь шалгадаг тестийн төрөл юм.',
    ],
    intro: 'Энэ лабын зорилго нь хэрэглэгчийн нэвтрэлтийн оролдлого бүрийг (амжилттай/амжилтгүй, огноо) бааз руу '
      + 'хадгалж, профайл хуудсан дээр түүхийг нь харуулах явдал байв.',
    figures: [
      { type: 'image', file: 'lab10-failed-login.jpg', caption: 'Бодит end-to-end шалгалт, 1-р алхам: демо хэрэглэгчээр (99887766) буруу нууц үгээр нэвтрэхийг оролдож, "буруу байна" мессеж амжилттай харагдав.' },
      { type: 'image', file: 'lab10-11-profile-history.jpg', caption: 'Бодит end-to-end шалгалт, 2-р алхам: зөв нууц үгээр амжилттай нэвтэрсний дараа профайл хуудсан дээр "Нэвтрэх түүх" хүснэгтэд амжилтгүй (14:13) ба амжилттай (14:14) гэсэн хоёр оролдлого алинч нь ногдуулалгүй үнэн зөв харагдаж байна.' },
    ],
    compliance: [
      ['Нэвтрэлтийн оролдлого бааз руу хадгалах', 'Биелсэн', 'LoginAttempt модель'],
      ['Амжилттай/амжилтгүйг ялгаж хадгалах', 'Биелсэн', ''],
      ['Профайл дээр түүх харуулах', 'Биелсэн', ''],
      ['Интеграци тест бичих', 'Биелсэн', 'test_login_history.py'],
    ],
    conclusion: 'Дээрх хоёр зураг нь нэг тасралтгүй, бодит шалгалтын (буруу нэвтрэлт → зөв нэвтрэлт → профайл) '
      + 'хоёр дараалсан алхмыг баримтжуулж байна — энэ сешнд шинээр барьсан автомат интеграци тестийн '
      + '(`test_login_history.py`) адил урсгалыг гар аргаар давтан турших замаар бодит зан төлвийг баталгаажуулав.',
    appendix: ['market/models.py (LoginAttempt)', 'market/views_account.py', REPO],
  },
  {
    num: 11, file: 'lab11-profile-ui.md', title: 'UI статус badge', date: '2026-12-19',
    objectives: [
      'Профайл дээр хэрэглэгчийн нэвтэрсэн төлвийг нэг харцаар мэдэгдэхүйц харуулах.',
      'UI өөрчлөлтийг автомат тестээр баталгаажуулах.',
    ],
    theory: [
      'UI/UX-ийн нэг зарчим бол систем доторх төлвийг (жишээ нь нэвтэрсэн эсэх) хэрэглэгчид тодорхой, '
      + 'түргэн харагдахуйц дохио (визуал badge, өнгө) ашиглан мэдээлэх явдал — энэ нь хэрэглэгчид системийн '
      + 'одоогийн байдлыг тааварлахгүйгээр ойлгоход тусалдаг.',
    ],
    intro: 'Энэ лабын зорилго нь профайл хуудсан дээр хэрэглэгчийн нэвтэрсэн төлвийг нэг харцаар мэдэгдэхүйц, '
      + 'тодорхой харуулах явдал байв.',
    figures: [{ type: 'image', file: 'lab10-11-profile-history.jpg', caption: 'Бодит профайл хуудас: нэрний хажууд ногоон "Нэвтэрсэн" badge тодорхой харагдаж байна (Лаб 10-ийн нэвтрэх түүхийн хүснэгттэй хамт, учир нь хоёр лаб нэг темплэйт файл дотор хэрэгжсэн).' }],
    compliance: [
      ['Нэвтэрсэн төлвийг UI дээр харуулах', 'Биелсэн', 'Ногоон badge'],
      ['Автомат тестээр баталгаажуулах', 'Биелсэн', 'test_profile_ui.py'],
    ],
    conclusion: 'Дээрх зураг badge бодитоор, зөв өнгө, байрлалтай харагдаж байгааг нотолж байна — `test_profile_ui.py`-ийн '
      + 'автомат тестийн баталгаажуулалттай нийцнэ.',
    appendix: ['market/templates/market/account/', REPO],
  },
];

const sectionHeading = (num, text) => heading1(`${num}. ${text}`);

function buildOne(lab) {
  figN = 0;
  const srcText = fs.readFileSync(path.join(SRC_DIR, lab.file), 'utf8');
  const body = parseBody(srcText, '3');

  const figureNodes = [];
  lab.figures.forEach((f) => {
    if (f.type === 'image') figureNodes.push(...figure(f.file, f.caption));
    else figureNodes.push(...codeFigure(f.lines, f.caption));
  });

  const coverPage = [
    p('ШИНЖЛЭХ УХААН ТЕХНОЛОГИЙН ИХ СУРГУУЛЬ', { center: true, bold: true, size: 26, after: 40 }),
    p('МЭДЭЭЛЭЛ, ХОЛБООНЫ ТЕХНОЛОГИЙН СУРГУУЛЬ', { center: true, bold: true, size: 26, after: 1400 }),
    p('ЛАБОРАТОРИЙН АЖЛЫН ТАЙЛАН', { center: true, bold: true, size: 32, after: 600 }),
    p(`Лабораторийн ажил ${lab.num}`, { center: true, bold: true, size: 26, after: 80 }),
    p(`Сэдэв: ${lab.title}`, { center: true, bold: true, size: 26, after: 900 }),
    p('Хичээл:          Програм хангамж хөгжүүлэлтийн процесс', { center: true, size: 24, after: 60 }),
    p(`Багш:            ${TEACHER}`, { center: true, size: 24, after: 60 }),
    p('Гүйцэтгэсэн:     Д. Отгон-Эрдэнэ', { center: true, size: 24, after: 1200 }),
    p('УЛААНБААТАР ХОТ', { center: true, bold: true, size: 24, after: 20 }),
    p(`${lab.date.slice(0, 4)} ОН`, { center: true, bold: true, size: 24, after: 0 }),
  ];

  const complianceTable = buildTable(['Шаардлага', 'Төлөв', 'Тайлбар'], lab.compliance);

  const children = [
    ...coverPage,
    new Paragraph({ children: [], pageBreakBefore: true }),

    sectionHeading(1, 'ЗОРИЛГО'),
    p(lab.intro),
    ...lab.objectives.map((o) => bulletP(o)),
    spacer(120),

    sectionHeading(2, 'ОНОЛЫН ХЭСЭГ'),
    ...lab.theory.map((t) => p(t)),
    spacer(120),

    sectionHeading(3, 'ГҮЙЦЭТГЭСЭН АЖИЛ'),
    ...body,
    ...figureNodes,

    sectionHeading(4, 'ҮР ДҮН'),
    heading2('4.1 Шаардлагын биелэлт'),
    complianceTable,
    spacer(160),

    sectionHeading(5, 'ДҮГНЭЛТ'),
    p(lab.conclusion),

    sectionHeading(6, 'ХАВСРАЛТ'),
    ...lab.appendix.map((a) => bulletP(a)),
  ];

  const doc = new Document({
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1418, bottom: 1418, left: 1701, right: 1134 } } },
      children,
    }],
  });

  const outFile = path.join(OUT_DIR, lab.file.replace(/\.md$/, '.docx'));
  return Packer.toBuffer(doc).then((buf) => {
    fs.writeFileSync(outFile, buf);
    return { file: outFile, bytes: buf.length, figures: lab.figures.length };
  });
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const results = [];
  for (const lab of LABS) {
    // eslint-disable-next-line no-await-in-loop
    const r = await buildOne(lab);
    results.push(r);
    console.log(`lab${lab.num}: wrote ${path.basename(r.file)} (${r.bytes} bytes, ${r.figures} figures)`);
  }
}
main();
