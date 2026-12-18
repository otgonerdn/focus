// Takes the screens of docs/focus-mockups.html from the running site, one per use case of the diagram.
//
//   DJANGO_DB_PATH=/tmp/focus-mock.sqlite3 .venv/bin/python manage.py seed_demo     (on a scratch database, not yours)
//   DJANGO_DB_PATH=/tmp/focus-mock.sqlite3 DJANGO_SERVE_MEDIA=1 .venv/bin/python manage.py runserver 8200
//   node scripts/capture_mockups.mjs
//
// Playwright is borrowed from the Bizflow app (`PLAYWRIGHT_PATH` to use another copy) and drives the installed Chrome.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || '/Users/user/Desktop/Start up/ifocus/node_modules/playwright');
const BASE = process.env.BASE || 'http://127.0.0.1:8200';
const OUT = fileURLToPath(new URL('../docs/mockups/', import.meta.url));
const PASSWORD = 'focus12345';
const SHIPPED_ORDER = process.env.SHIPPED_ORDER || 'FC-261102-G7JD';   // waiting for the buyer to confirm receipt

const browser = await chromium.launch({ channel: 'chrome' });
const log = [];

async function context(viewport = { width: 1280, height: 800 }, mobile = false) {
  return browser.newContext({ viewport, deviceScaleFactor: 2, locale: 'mn-MN', colorScheme: 'light', reducedMotion: 'reduce', ...(mobile ? { isMobile: true, hasTouch: true } : {}) });
}

async function login(page, username) {
  await page.goto(`${BASE}/login/`);
  await page.locator('input[name=phone]').fill(username);
  await page.locator('input[name=password]').fill(PASSWORD);
  await page.getByRole('button', { name: 'Нэвтрэх' }).last().click();
  await page.waitForLoadState('networkidle');
}

/** How much a page asks of its user, measured the same way on Shoppy.mn and AliExpress (docs/focus-ux.html):
 *  visible controls (links, buttons, fields), those in the first 900 px, typed fields, images, words and page elements. */
const METRICS = () => {
  // the inside of a closed <details> is not on the screen even though the browser still gives it a box
  const folded = (e) => { const d = e.closest('details:not([open])'); return d && !e.closest('summary'); };
  const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return !folded(e) && r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0'; };
  const q = (sel) => [...document.querySelectorAll(sel)].filter(vis);
  const controls = q('a[href],button,input:not([type=hidden]),select,textarea,[role=button]');
  const top = (e) => e.getBoundingClientRect().top + window.scrollY;
  return {
    controls: controls.length,
    aboveFold: controls.filter((e) => top(e) < 900).length,
    inputs: q('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea').length,
    images: q('img').length,
    words: (document.body.innerText || '').split(/\s+/).filter(Boolean).length,
    dom: document.getElementsByTagName('*').length,
  };
};

/** Makes the page look as it does when nobody is touching it: no flash message, no focus ring. */
async function tidy(page) {
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => {
    document.getElementById('toasts')?.remove();
    document.activeElement?.blur?.();
  });
  await page.waitForTimeout(400);
}

/** The page from the top, without the dark footer, and never taller than `maxHeight` (a long list should not make a poster). */
async function shot(page, file, { maxHeight = 1400, note = '' } = {}) {
  await tidy(page);
  const { height, footer } = await page.evaluate(() => ({
    height: document.documentElement.scrollHeight,
    footer: document.querySelector('body > footer, footer')?.getBoundingClientRect().top + window.scrollY || 0,
  }));
  const width = page.viewportSize().width;
  const shown = Math.min(footer > 300 ? footer : height, maxHeight);
  await page.screenshot({ path: `${OUT}${file}.png`, fullPage: true, clip: { x: 0, y: 0, width, height: shown } });
  log.push({ file, url: page.url().replace(BASE, ''), height: shown, note, metrics: await page.evaluate(METRICS) });
  console.log('ok', file, page.url().replace(BASE, ''));
}

/** One block of a page (a card, a table row), with a little air around it. */
async function block(page, locator, file, note = '') {
  await tidy(page);
  await locator.scrollIntoViewIfNeeded();
  await locator.screenshot({ path: `${OUT}${file}.png` });
  log.push({ file, url: page.url().replace(BASE, ''), note, metrics: await page.evaluate(METRICS) });
  console.log('ok', file, page.url().replace(BASE, ''));
}

// ------------------------------------------------------------------ Зочин
{
  const ctx = await context();
  const page = await ctx.newPage();
  await page.goto(`${BASE}/`);
  await shot(page, '00-guest-home', { maxHeight: 1600 });
  await page.goto(`${BASE}/categories/`);
  await shot(page, '00b-guest-categories');
  await page.goto(`${BASE}/products/`);
  await shot(page, '01-guest-browse');
  await page.goto(`${BASE}/products/?q=iphone`);
  await shot(page, '02-guest-search');
  await page.goto(`${BASE}/p/1/`);
  await shot(page, '03-guest-product');
  await page.goto(`${BASE}/register/`);
  await shot(page, '04-guest-register');
  await page.goto(`${BASE}/seller/register/`);
  await shot(page, '12-seller-register');
  await ctx.close();
}

// ------------------------------------------------------------------ Хэрэглэгч
{
  const ctx = await context();
  const page = await ctx.newPage();
  await login(page, '99887766');

  for (const id of [1, 4]) {
    await page.goto(`${BASE}/p/${id}/`);
    await page.locator(`form[action*="/cart/add/${id}/"] button[type=submit]:not([name=buy_now])`).first().click();
    await page.waitForLoadState('networkidle');
  }
  await page.goto(`${BASE}/cart/`);
  await shot(page, '05-customer-cart');

  await page.goto(`${BASE}/checkout/`);
  await page.locator('input[name=phone]').fill('99887766');
  await page.locator('input[name=district]').fill('Баянзүрх');
  await page.locator('input[name=khoroo]').fill('13-р хороо');
  await page.locator('input[name=details]').fill('Нарны зам 24-р байр, 3-р орц, 45 тоот');
  await page.locator('input[name=payment_method][value=transfer]').check();   // «include» Төлбөр сонгох: the customer picks it
  await shot(page, '06-customer-checkout-address');   // address + delivery zone + payment choice on one page, filled in

  await page.getByRole('button', { name: /Захиалга баталгаажуулах/ }).click();
  await page.waitForURL(/\/pay\//);
  await shot(page, '07-customer-payment');
  const orderNo = page.url().split('/pay/')[1].replace(/\/.*/, '');

  await page.goto(`${BASE}/orders/${orderNo}/`);
  await shot(page, '08-customer-order-cancel', { note: orderNo });

  await page.goto(`${BASE}/orders/${SHIPPED_ORDER}/`);
  await shot(page, '09-customer-confirm-receipt');
  await page.getByRole('button', { name: 'Хүлээн авснаа баталгаажуулах' }).click();
  await page.waitForLoadState('networkidle');
  await page.locator('[role=radio][data-v="5"]').first().click();
  await shot(page, '10-customer-rate-goods');
  await ctx.close();
}

// ------------------------------------------------------------------ Борлуулагч
{
  const ctx = await context();
  const page = await ctx.newPage();
  await login(page, '99110000');
  await page.goto(`${BASE}/seller/`);
  await shot(page, '11a-seller-dashboard');
  await page.goto(`${BASE}/seller/shop/`);
  await shot(page, '11-seller-shop-settings');
  await page.goto(`${BASE}/seller/products/`);
  await shot(page, '13-seller-products', { maxHeight: 1500 });
  const priceRow = page.locator('tbody tr').filter({ hasText: 'iPhone 15 Pro Max' }).first();
  await priceRow.locator('details[data-price] summary').click();
  await tidy(page);
  {
    const r = await priceRow.boundingBox();
    const f = await priceRow.locator('details[data-price] form').boundingBox();
    const clip = { x: 240, y: Math.max(0, r.y - 16), width: 1040, height: Math.max(f.y + f.height - r.y, r.height) + 48 };
    await page.screenshot({ path: `${OUT}13b-seller-update-price.png`, fullPage: true, clip });
    log.push({ file: '13b-seller-update-price', url: '/seller/products/', note: 'a click on the price opens the field, saved with the tick beside it' });
    console.log('ok 13b-seller-update-price');
  }
  await priceRow.locator('details[data-price] summary').click();
  // the receipt form opens under the product: type a quantity and a note, then take the row together with the open form
  const row = page.locator('tbody tr').filter({ hasText: 'iPhone 15 Pro Max' }).first();
  await row.locator('details[data-receipt] summary').click();
  await row.locator('input[name=add]').fill('20');
  await row.locator('input[name=note]').fill('нийлүүлэгч А');
  await tidy(page);
  const r = await row.boundingBox();
  const f = await row.locator('details[data-receipt] form').boundingBox();
  const clip = { x: 240, y: Math.max(0, r.y - 16), width: 1040, height: Math.max(f.y + f.height - r.y, r.height) + 48 };
  await page.screenshot({ path: `${OUT}13c-seller-receive-goods.png`, fullPage: true, clip });
  log.push({ file: '13c-seller-receive-goods', url: '/seller/products/', note: 'the receipt form opened under the product' });
  console.log('ok 13c-seller-receive-goods');
  await page.goto(`${BASE}/seller/products/new/`);
  await shot(page, '14-seller-product-form');
  await page.goto(`${BASE}/seller/stock/`);
  await shot(page, '15-seller-receive-history');
  await ctx.close();
}

// ------------------------------------------------------------------ Admin
{
  const ctx = await context();
  const page = await ctx.newPage();
  // The administrator signs in on the shop's own admin page (/manage/login/), with a user name.
  await page.goto(`${BASE}/manage/login/`);
  await page.locator('input[name=username]').fill('admin');
  await page.locator('input[name=password]').fill(PASSWORD);
  await page.getByRole('button', { name: 'Нэвтрэх' }).click();
  await page.waitForURL(/\/manage\/$/);
  // the sidebar is as tall as the window, so the window is made as tall as the page before a long screenshot
  const fit = async () => { await tidy(page); const h = await page.evaluate(() => document.documentElement.scrollHeight); await page.setViewportSize({ width: 1280, height: h }); await page.waitForTimeout(300); };
  await fit();
  await shot(page, '16a-admin-dashboard', { maxHeight: 1600 });
  await tidy(page);
  const y = (sel) => page.locator(sel).first().evaluate((el) => { const r = el.getBoundingClientRect(); return { top: r.top + window.scrollY, bottom: r.bottom + window.scrollY }; });
  // the waiting shop (left card) and the shops table beside it: «Дэлгүүр баталгаажуулж, хаах»
  const wait = await y('section[aria-labelledby="pending-title"]');
  const shops = await y('#shops');
  const rowTop = Math.min(wait.top, shops.top) - 16;
  await page.screenshot({ path: `${OUT}16-admin-approve-and-close-shops.png`, fullPage: true, clip: { x: 256, y: rowTop, width: 1024, height: Math.max(wait.bottom, shops.bottom) - rowTop + 16 } });
  log.push({ file: '16-admin-approve-and-close-shops', url: '/manage/', metrics: await page.evaluate(METRICS) });
  // statistics: the four figures and the two charts (the week, the share of each category)
  const figs = await y('ul[aria-label="Статистик"]');
  const charts = await y('section[aria-labelledby="cat-title"]');
  await page.screenshot({ path: `${OUT}16b-admin-statistics-totals.png`, fullPage: true, clip: { x: 0, y: 0, width: 1280, height: Math.max(figs.bottom, charts.bottom) + 16 } });
  log.push({ file: '16b-admin-statistics-totals', url: '/manage/', height: Math.max(figs.bottom, charts.bottom) + 16, metrics: await page.evaluate(METRICS) });
  // the sales of each shop sit inside the shops table
  await block(page, page.locator('#shops'), '16c-admin-statistics-per-shop');
  await page.goto(`${BASE}/manage/categories/`);
  await fit();
  await shot(page, '17-admin-categories', { maxHeight: 1600 });
  await ctx.close();
}

// ------------------------------------------------------------------ A few screens on a phone
{
  const ctx = await context({ width: 390, height: 844 }, true);
  const page = await ctx.newPage();
  await page.goto(`${BASE}/products/`);
  await shot(page, 'mobile/m1-browse', { maxHeight: 1500 });
  await page.goto(`${BASE}/p/1/`);
  await shot(page, 'mobile/m2-product', { maxHeight: 1500 });
  await page.goto(`${BASE}/categories/?c=electronics`);
  await shot(page, 'mobile/m5-categories');
  // the filter opens as a sheet from the bottom
  await page.goto(`${BASE}/products/?category=electronics`);
  await page.locator('[data-filters-open]').first().click();
  await tidy(page);
  await page.screenshot({ path: `${OUT}mobile/m6-filters.png` });
  log.push({ file: 'mobile/m6-filters', url: '/products/?category=electronics', note: 'the filter sheet' });
  console.log('ok mobile/m6-filters');
  await login(page, '99887766');
  await page.goto(`${BASE}/p/1/`);
  await page.getByRole('button', { name: 'Сагсанд нэмэх', exact: true }).click();
  await page.waitForLoadState('networkidle');
  await page.goto(`${BASE}/cart/`);
  await shot(page, 'mobile/m3-cart');
  await page.goto(`${BASE}/checkout/`);
  await shot(page, 'mobile/m7-checkout', { maxHeight: 2200 });
  await page.goto(`${BASE}/orders/`);
  await shot(page, 'mobile/m4-orders');
  await page.goto(`${BASE}/orders/${SHIPPED_ORDER}/`);
  await shot(page, 'mobile/m8-order', { maxHeight: 2000 });
  await ctx.close();
}

await browser.close();
import('node:fs').then((fs) => fs.writeFileSync(`${OUT}manifest.json`, JSON.stringify(log, null, 1)));
