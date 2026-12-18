// Веб build-ийг Chrome дээр утасны хэмжээгээр ажиллуулж, дэлгэц бүрийн зургийг docs_screens/ руу авна.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require(path.join(process.env.NODE_MODULES, 'playwright'));
const root = path.resolve('build/web');
const out = path.resolve('docs_screens');
const seed = JSON.parse(fs.readFileSync('assets/seed.json', 'utf8'));
const types = { '.js': 'text/javascript', '.wasm': 'application/wasm', '.html': 'text/html', '.json': 'application/json', '.ttf': 'font/ttf', '.otf': 'font/otf', '.png': 'image/png' };
const server = http.createServer((q, r) => {
  let f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) f = path.join(root, 'index.html');
  r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
}).listen(0);

const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForSelector('flt-semantics-placeholder', { state: 'attached', timeout: 60000 });
await page.evaluate(() => document.querySelector('flt-semantics-placeholder').click());

const wait = (ms = 900) => page.waitForTimeout(ms);
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const shot = async (name, height = 844) => {
  await page.mouse.move(2, 2);
  if (height !== 844) await page.setViewportSize({ width: 390, height });
  await wait(4500);
  await page.screenshot({ path: path.join(out, `${name}.png`) });
  if (height !== 844) { await page.setViewportSize({ width: 390, height: 844 }); await wait(); }
  console.log('shot', name);
};
const button = (name) => page.getByRole('button', { name }).first();
const press = async (name) => { await button(name).click(); await wait(); };
const nav = async (label) => press(`${label} цэс`);
const fill = async (label, value) => { const i = page.getByRole('textbox', { name: label }).first(); await i.click(); await wait(250); await page.keyboard.press('Meta+A'); await page.keyboard.type(value); await wait(250); };
const back = async () => press('Буцах');
const scroll = async (dy) => { await page.mouse.move(195, 420); await page.mouse.wheel(0, dy); await wait(); };

async function login(phone) {
  await nav('Нэвтрэх');
  await press('Нэвтрэх / Бүртгүүлэх');
  await fill('Утасны дугаар', phone);
  await fill('Нууц үг', seed.demo_password);
  await press(/^Нэвтрэх$/);
  await wait(3000);
}
const logoutBuyer = async () => { await nav('Профайл'); await press('Гарах'); await wait(1500); };

const active = new Set(seed.stores.filter((s) => s.status === 'active').map((s) => s.id));
const newest = seed.products.filter((p) => p.status === 'active' && active.has(p.store_id) && p.stock > 0).sort((a, b) => b.created_at.localeCompare(a.created_at) || b.id - a.id);
const first = newest[0];
const second = newest.find((p) => p.store_id !== first.store_id);
const openFromCatalog = async (p) => { await press('Хайх'); await fill('Бараа, дэлгүүр хайх', p.name); await page.keyboard.press('Enter'); await wait(2500); };

try {
  await wait(6000);
  await shot('01-home');
  await shot('01b-home-long', 2600);
  await nav('Ангилал');
  await shot('02-categories');
  await press('Хайх');
  await shot('03-catalog');
  await press('Шүүлт');
  await shot('03b-filter');
  await page.mouse.click(195, 100); await wait();
  await back();
  await openFromCatalog(first);
  await press(new RegExp(esc(first.name)));
  await shot('04-product');
  await shot('04b-product-long', 1900);
  await press(new RegExp(esc(seed.stores.find((s) => s.id === first.store_id).name)));
  await shot('05-store');
  await back(); await back(); await back();
  await nav('Нэвтрэх');
  await shot('06-profile-guest');
  await press('Нэвтрэх / Бүртгүүлэх');
  await shot('07-login');
  await press('Дэлгүүр нээх');
  await shot('09-seller-register', 1000);
  await press('Бүртгэлтэй юу? Нэвтрэх');
  await press('Бүртгүүлэх таб');
  await fill('Нэр', 'Отгоо');
  await fill('Утасны дугаар', '88112233');
  await fill('Нууц үг', seed.demo_password);
  await shot('08-register');
  await press(/^Бүртгүүлэх$/);
  await wait(3000);
  for (const p of [first, second]) {
    await openFromCatalog(p);
    await press(`Сагсанд нэмэх: ${p.name}`);
    await back();
  }
  await nav('Сагс');
  await shot('10-cart', 1000);
  await scroll(900);
  await press(/^Захиалах$/);
  await wait(1500);
  await scroll(520);
  await page.getByText('Дүүрэг сонгоно уу').first().click({ force: true }).catch(async () => press(/Дүүрэг/));
  await wait(1200);
  await page.getByRole('menuitem', { name: 'Сүхбаатар' }).click();
  await wait();
  await fill('Хороо / баг', '1-р хороо');
  await fill('Байр, орц, тоот, дэлгэрэнгүй хаяг', '5-р байр 12 тоот');
  await shot('11-checkout', 1900);
  await scroll(2000);
  await press(/Захиалга баталгаажуулах/);
  await wait(2500);
  await shot('12-pay', 1200);
  await press('Би шилжүүлсэн');
  await nav('Захиалга');
  await shot('13-orders-new');
  await logoutBuyer();

  const counts = {};
  for (const o of seed.orders) counts[o.customer_id] = (counts[o.customer_id] || 0) + 1;
  const regular = seed.customers.find((c) => c.id === Number(Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0]));
  await login(regular.phone);
  await nav('Захиалга');
  await shot('14-orders', 1700);
  await press(/Үнэлэх/);
  await wait();
  await page.getByRole('button', { name: /^Захиалга FC/ }).first().click(); await wait(2500);
  await shot('15-order-detail', 1700);
  await scroll(2000);
  await press(/^Үнэлэх$/);
  await press('5 од');
  await shot('16-review');
  await logoutBuyer();

  const store = seed.stores.find((s) => s.name === 'Алимны хальс') ?? seed.stores[0];
  const seller = seed.sellers.find((s) => s.id === store.seller_id);
  await login(seller.phone);
  await shot('17-seller-home', 1400);
  await nav('Бараа');
  await shot('18-seller-products');
  await press('Бараа нэмэх');
  await shot('19-product-form', 1300);
  await back();
  await press('Орлогын түүх');
  await shot('20-receipts');
  await back();
  await nav('Захиалга');
  await shot('21-seller-orders');
  await nav('Тохиргоо');
  await shot('22-seller-shop', 1300);
  await nav('Цэс');
  await shot('23-seller-menu');
  await press(/Профайл$/);
  await shot('24-seller-profile', 1100);
  await back();
  await press('Гарах');
  await wait(1500);

  await nav('Нэвтрэх');
  await press('Нэвтрэх / Бүртгүүлэх');
  await scroll(900);
  await press('Админ нэвтрэх');
  await shot('25-admin-login');
  await fill('Нэвтрэх нэр', 'admin');
  await fill('Нууц үг', seed.demo_password);
  await press(/^Нэвтрэх$/);
  await wait(3000);
  await shot('26-admin-home', 2500);
  await press('Ангилал таб');
  await shot('27-admin-categories', 1300);
} catch (e) {
  console.log('FAILED:', e.message.split('\n').slice(0, 3).join(' | '));
  await page.screenshot({ path: path.join(out, 'zz-failed.png') });
  console.log(await page.evaluate(() => [...document.querySelectorAll('flt-semantics')].map((e) => `${e.getAttribute('role') || '-'}:${(e.getAttribute('aria-label') || e.innerText || '').replace(/\n/g, ' | ').slice(0, 50)}`).filter((x) => x.length > 3).slice(-45).join('\n')));
}
console.log('page errors:', errors.slice(0, 5));
await browser.close();
server.close();
