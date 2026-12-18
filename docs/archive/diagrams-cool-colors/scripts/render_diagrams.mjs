// docs/diagrams/*.mmd (ER + sequence diagrams) -> .svg + .png. Mermaid 11 + ELK layout from the CDN (needs network).
// Activity and class diagrams are hand-laid-out: see scripts/draw_diagrams.mjs. Playwright is borrowed from the ifocus app
// (`PLAYWRIGHT_PATH` to use another copy) and drives the installed Chrome.
import { createRequire } from 'node:module';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || '/Users/user/Desktop/Start up/ifocus/node_modules/playwright');
const DIR = fileURLToPath(new URL('../docs/diagrams/', import.meta.url));
const only = process.argv.slice(2);

const browser = await chromium.launch({ channel: 'chrome' });
const page = await (await browser.newContext({ viewport: { width: 1800, height: 1200 }, deviceScaleFactor: 2 })).newPage();
await page.goto('about:blank');
await page.setContent('<body style="margin:0;background:#fff"><div id="out" style="display:inline-block;padding:24px;background:#fff"></div></body>');
await page.evaluate(async () => {
  const m = (await import('https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs')).default;
  const elk = (await import('https://cdn.jsdelivr.net/npm/@mermaid-js/layout-elk@0/dist/mermaid-layout-elk.esm.min.mjs')).default;
  m.registerLayoutLoaders(elk);
  m.initialize({ startOnLoad: false, theme: 'base', securityLevel: 'loose', fontFamily: 'Inter, Helvetica, Arial, sans-serif',
    themeVariables: { primaryColor: '#EEF2FF', primaryBorderColor: '#6366F1', lineColor: '#475569', noteBkgColor: '#E0F2FE', noteBorderColor: '#0284C7', signalColor: '#334155', actorBkg: '#DBEAFE', actorBorder: '#3B82F6' },
    er: { useMaxWidth: false }, class: { useMaxWidth: false }, sequence: { useMaxWidth: false, width: 190, messageFontSize: 14, noteFontSize: 14, actorFontSize: 14, boxMargin: 8 } });
  window.__m = m;
});

for (const f of readdirSync(DIR).filter((n) => n.endsWith('.mmd')).sort()) {
  const name = f.replace('.mmd', '');
  if (only.length && !only.includes(name)) continue;
  const code = readFileSync(DIR + f, 'utf8');
  const svg = await page.evaluate(async ([id, src]) => {
    let { svg } = await window.__m.render('d-' + id, src);
    // class diagrams come out as width="100%" with max-width: give them their real size so the PNG is sharp
    const vb = svg.match(/viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"/);
    if (vb && /width="100%"/.test(svg)) svg = svg.replace('width="100%"', `width="${vb[1]}" height="${vb[2]}"`).replace(/style="max-width: [\d.]+px;"/, '');
    document.getElementById('out').innerHTML = svg;
    return svg;
  }, [name, code]);
  writeFileSync(`${DIR}${name}.svg`, svg);
  await page.locator('#out').screenshot({ path: `${DIR}${name}.png` });
  console.log('ok', name);
}
await browser.close();
