// Django системийн lucide дүрс, логог апп-ын зураг болгон гаргана: node tool/assets.mjs icons.json logo.html
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const require = createRequire(path.join(process.env.NODE_MODULES, 'x.js'));
const sharp = require('sharp'); const { chromium } = require('playwright');
const [iconsFile, logoPage] = process.argv.slice(2);
const icons = JSON.parse(fs.readFileSync(iconsFile, 'utf8'));
const svg = (body, fill) => Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 24 24" fill="${fill}" stroke="#000" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`);
for (const [name, body] of Object.entries(icons)) await sharp(svg(body, 'none')).png().toFile(`assets/icons/${name}.png`);
await sharp(svg(icons.star, '#000')).png().toFile('assets/icons/star-fill.png');
const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 4 });
const css = fs.readFileSync('../market/static/market/css/focus.css', 'utf8');
const html = fs.readFileSync(logoPage, 'utf8').replace(/<link[^>]+focus\.css[^>]*>/, () => `<style>${css} html,body{background:transparent!important} header,main{background:transparent!important;border:0!important;box-shadow:none!important;backdrop-filter:none!important}</style>`).replace(/<script[\s\S]*?<\/script>/g, '');
await page.setContent(html);
const logo = page.locator('[aria-label="Focus"]').first();
const box = await logo.boundingBox();
await page.screenshot({ path: 'assets/logo.png', omitBackground: true, clip: { x: box.x - 8, y: box.y - 4, width: box.width + 16, height: box.height + 8 } });
console.log(Object.keys(icons).length, 'icons, logo', Math.round(box.width), 'x', Math.round(box.height));
await browser.close();
