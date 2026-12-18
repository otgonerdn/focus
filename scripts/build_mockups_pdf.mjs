// docs/<name>.html -> docs/<name>.pdf (A4 landscape). Default name: focus-mockups; `node scripts/build_mockups_pdf.mjs focus-ux` for the UX study.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || '/Users/user/Desktop/Start up/ifocus/node_modules/playwright');
const docs = fileURLToPath(new URL('../docs/', import.meta.url));
const name = process.argv[2] || 'focus-mockups';

const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage();
await page.goto(`file://${docs}${name}.html`);
await page.emulateMedia({ media: 'print' });
await page.evaluate(() => Promise.all([...document.images].map((i) => (i.loading = 'eager', i.decode().catch(() => {})))));
await page.pdf({ path: `${docs}${name}.pdf`, format: 'A4', landscape: true, printBackground: true, preferCSSPageSize: true });
await browser.close();
console.log(`written docs/${name}.pdf`);
