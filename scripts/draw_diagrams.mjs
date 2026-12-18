// Every diagram except the use case diagram: scripts/diagrams/spec-*.mjs -> docs/diagrams/*.svg + *.png (no network).
//   node scripts/draw_diagrams.mjs            all
//   node scripts/draw_diagrams.mjs seq-order  one (or several) by name
// Playwright is borrowed from the ifocus app next to this project.
import { writeFileSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { setMetrics } from './diagrams/kit.mjs';
import { renderActivity } from './diagrams/activity.mjs';
import { renderSequence } from './diagrams/sequence.mjs';
import { renderGraph } from './diagrams/graph.mjs';
import { renderEr } from './diagrams/er.mjs';
import { ACTIVITY } from './diagrams/spec-activity.mjs';
import { SEQUENCE } from './diagrams/spec-sequence.mjs';
import { GRAPH } from './diagrams/spec-graph.mjs';
import { ER } from './diagrams/spec-er.mjs';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(path.join(root, '..', 'ifocus', 'package.json'));
const { chromium } = require('playwright');

const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage();

const widths = await page.evaluate(() => {
  const c = document.createElement('canvas').getContext('2d');
  const chars = [];
  for (let i = 32; i < 127; i++) chars.push(String.fromCharCode(i));
  for (let i = 0x410; i <= 0x44f; i++) chars.push(String.fromCharCode(i));
  chars.push('Ё', 'ё', 'Ө', 'ө', 'Ү', 'ү', '«', '»', '·', '–', '—', '…', '₮', '→', '←', '−', '‹', '★', '≈');
  return ['100px Helvetica, Arial, sans-serif', 'bold 100px Helvetica, Arial, sans-serif'].map((font) => {
    c.font = font;
    return Object.fromEntries(chars.map((ch) => [ch, c.measureText(ch).width]));
  });
});
setMetrics(...widths);

const all = [
  ...Object.entries(ACTIVITY).map(([n, s]) => [n, s, renderActivity, 'docs/diagrams']),
  ...Object.entries(SEQUENCE).map(([n, s]) => [n, s, renderSequence, 'docs/diagrams']),
  ...Object.entries(GRAPH).map(([n, s]) => [n, s, renderGraph, n.startsWith('focus-uc') ? 'docs/appendix' : 'docs/diagrams']),
  ...Object.entries(ER).map(([n, s]) => [n, s, renderEr, n === 'er' ? 'docs/diagrams' : 'docs']),
];
const only = process.argv.slice(2);
let problems = 0;
for (const [name, spec, render, dir] of all) {
  if (only.length && !only.includes(name)) continue;
  const warnings = [];
  const svg = render(spec, (w) => warnings.push(w));
  const [, W, H] = svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/);
  const shot = await browser.newPage({ viewport: { width: Math.ceil(W), height: Math.ceil(H) }, deviceScaleFactor: 2 });
  await shot.setContent(`<style>body{margin:0}svg{display:block}</style>${svg}`);
  // texts that do not fit their box, or that run off the sheet
  const wide = await shot.evaluate(([w, h]) => [...document.querySelectorAll('text')].flatMap((t) => {
    const b = t.getBBox(), max = +t.getAttribute('data-max') || 0, out = [];
    if (max && b.width > max) out.push(`text too wide for its box: ${t.textContent}`);
    if (b.x < 4 || b.x + b.width > w - 4 || b.y + b.height > h - 2) out.push(`text off the sheet: ${t.textContent}`);
    return out;
  }), [+W, +H]);
  warnings.push(...wide);
  mkdirSync(path.join(root, dir), { recursive: true });
  writeFileSync(path.join(root, dir, `${name}.svg`), svg);
  await shot.screenshot({ path: path.join(root, dir, `${name}.png`) });
  await shot.close();
  problems += warnings.length;
  console.log(`${name}  ${Math.round(W)}×${Math.round(H)}${warnings.length ? '\n  ! ' + warnings.join('\n  ! ') : ''}`);
}
await browser.close();
console.log(problems ? `${problems} warning(s)` : 'clean');
