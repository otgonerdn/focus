// Тайлангийн гарчиг, зураг, хүснэгт бүрийн хуудасны дугаарыг олж docs/report/thesis/pages.json-д бичнэ.
// docx -> PDF (LibreOffice), дараа нь PDF-ийн бичвэрээс хайна.  SOFFICE=<soffice> PDFJS=<pdfjs-dist> node scripts/thesis_pages.mjs
import { execFileSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

const ROOT = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/%20/g, ' ')), '..');
const DEPS = path.join(os.homedir(), '.cache/codex-runtimes/codex-primary-runtime/dependencies');
const SOFFICE = process.env.SOFFICE || path.join(DEPS, 'bin/override/soffice');
const PDFJS = process.env.PDFJS || path.join(DEPS, 'node/node_modules/pdfjs-dist');
const OUT = process.env.PDF_DIR || fs.mkdtempSync(path.join(os.tmpdir(), 'thesis-'));
const NAME = process.env.COURSE === 'csa350' ? 'focus-tailan-F.CSA350' : 'focus-diplom-tailan';
const DOCX = path.join(ROOT, `docs/report/${NAME}.docx`);

execFileSync(SOFFICE, ['--headless', '--convert-to', 'pdf', '--outdir', OUT, DOCX], { stdio: 'ignore' });
const pdfjs = await import(path.join(PDFJS, 'legacy/build/pdf.mjs'));
const pdf = await pdfjs.getDocument({ data: new Uint8Array(fs.readFileSync(path.join(OUT, `${NAME}.pdf`))), verbosity: 0 }).promise;
const norm = (s) => s.replace(/\s+/g, '');
const text = [];
for (let i = 1; i <= pdf.numPages; i++) {
  const content = await (await pdf.getPage(i)).getTextContent();
  text.push(norm(content.items.map((t) => t.str).join('')));
}
const { headings, figures, tables } = JSON.parse(fs.readFileSync(path.join(ROOT, 'docs/report/thesis/index.json'), 'utf8'));
// үндсэн хэсэг эхлэх хуудас: PDF-ийн хавчуурга дахь эхний гарчиг
const outline = await pdf.getOutline();
const dest = typeof outline[0].dest === 'string' ? await pdf.getDestination(outline[0].dest) : outline[0].dest;
const first = await pdf.getPageIndex(dest[0]);
const pages = {};
const missing = [];
const find = (list) => {
  let from = first;
  for (const e of list) {
    const needle = norm(e.title).slice(0, 34);
    let at = -1;
    for (let i = from; i < text.length; i++) if (text[i].includes(needle)) { at = i; break; }
    if (at < 0) { missing.push(e.title); continue; }
    pages[e.id] = at - first + 1;
    from = at;
  }
};
find(headings); find(figures); find(tables);
fs.writeFileSync(path.join(ROOT, 'docs/report/thesis/pages.json'), JSON.stringify(pages));
console.log(`PDF ${pdf.numPages} хуудас, үндсэн хэсэг ${first + 1}-р хуудаснаас; ${Object.keys(pages).length} дугаар, олдоогүй ${missing.length}`, missing.slice(0, 6));
console.log('pdf:', path.join(OUT, `${NAME}.pdf`));
