// Swimlane activity diagrams (scripts/diagrams/specs.mjs) -> docs/diagrams/*.svg + *.png
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { renderSwimlane } from './diagrams/swimlane.mjs';
import { SPECS } from './diagrams/specs.mjs';
import { renderClass } from './diagrams/classdiagram.mjs';
import { CLASS_SPEC } from './diagrams/classspec.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || '/Users/user/Desktop/Start up/ifocus/node_modules/playwright');
const DIR = fileURLToPath(new URL('../docs/diagrams/', import.meta.url));
const only = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'chrome' });
const JOBS = [...Object.entries(SPECS).map(([n, sp]) => [n, () => renderSwimlane(sp)]), ['class', () => renderClass(CLASS_SPEC)]];
for (const [name, make] of JOBS) {
  if (only.length && !only.includes(name)) continue;
  const svg = make();
  writeFileSync(`${DIR}${name}.svg`, svg);
  const [, w, h] = svg.match(/ width="(\d+)" height="(\d+)"/).map(Number);
  const ctx = await browser.newContext({ deviceScaleFactor: 2, viewport: { width: w, height: h } });
  const page = await ctx.newPage();
  await page.setContent(`<body style="margin:0;background:#fff">${svg}</body>`);
  await page.locator('svg').screenshot({ path: `${DIR}${name}.png` });
  await ctx.close();
  console.log('ok', name, w, h);
}
await browser.close();
