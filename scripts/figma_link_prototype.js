// Focus UI (Figma fileKey 6kz9xpECdLkQ3m18455p2f), "Screens" page.
// Wires the prototype links of the screens added on 2026-12-06.
// Run it through the Figma MCP `use_figma` tool (or paste into a Figma plugin console) once the
// MCP call limit of the plan resets. Every screen id below is the node id in that file.
const pg = figma.root.children.find(p => p.name === 'Screens');
await figma.setCurrentPageAsync(pg);
const S = {
  home: '10:252', list: '10:380', pdp: '10:524', cart: '12:462', checkout: '12:580', orders: '6:30',
  detail: '6:131', review: '6:214', reg: '10:588', sdash: '7:129', sprod: '7:236', sshop: '12:674',
  sadd: '12:770', adm: '23:648', admcat: '12:859',
  cat: '29:1025', profile: '29:1198', login: '29:1351', pay: '30:754', open: '30:823',
  cancel: '30:892', price: '30:969', restock: '30:1044', alogin: '31:938', close: '31:958',
};
const fr = {}; for (const k in S) fr[k] = await figma.getNodeByIdAsync(S[k]);
const log = [];
const react = async (n, dest, label) => {
  if (!n) { log.push('MISS ' + label); return; }
  await n.setReactionsAsync([{ trigger: { type: 'ON_CLICK' }, actions: [{ type: 'NODE', destinationId: S[dest], navigation: 'NAVIGATE',
    transition: { type: 'SMART_ANIMATE', easing: { type: 'EASE_IN_AND_OUT' }, duration: 0.25 }, resetVideoPosition: false }] }]);
  log.push('OK ' + label + '->' + dest);
};
const T = (f, t) => fr[f].findAll(n => n.type === 'TEXT' && n.characters === t);
const inst = t => { let n = t; while (n && n.type !== 'INSTANCE') n = n.parent; return n; };
const link = async (from, t, dest, mode = 'inst', nth = 0) => {
  if (from === dest) return;
  const a = T(from, t); const x = nth === -1 ? a[a.length - 1] : a[nth];
  if (!x) { log.push('MISS ' + from + ':' + t); return; }
  await react(mode === 'inst' ? inst(x) : x.parent, dest, from + ':' + t);
};
// customer tab bars (also on the new Ангилал and Профайл screens)
for (const k of ['home', 'list', 'cart', 'orders', 'cat', 'profile']) {
  await link(k, 'Нүүр', 'home', 'tab', -1); await link(k, 'Ангилал', 'cat', 'tab', -1);
  await link(k, 'Сагс', 'cart', 'tab', -1); await link(k, 'Захиалга', 'orders', 'tab', -1);
  await link(k, 'Профайл', 'profile', 'tab', -1);
}
for (const n of ['Хувцас', 'Гутал', 'Цүнх', 'Гоо сайхан', 'Электроник', 'Гэр ахуй']) {
  let c = T('cat', n)[0]; while (c && !/^Cat · /.test(c.name)) c = c.parent; await react(c, 'list', 'cat:' + n);
}
for (const [n, d] of [['Миний захиалга', 'orders'], ['Дэлгүүр нээх', 'open'], ['Гарах', 'login']]) await react(T('profile', n)[0].parent, d, 'profile:' + n);
// auth
await link('login', 'Бүртгүүлэх', 'reg', 'tab', 0);
const lt = T('login', 'Бүртгүүлэх'); await react(lt[lt.length - 1], 'reg', 'login:footer');
await link('login', 'Нэвтрэх', 'home', 'inst', -1);
await link('reg', 'Нэвтрэх', 'login', 'tab', 0);
await link('reg', 'Бүртгүүлэх', 'home', 'inst', -1);
await link('reg', 'Дэлгүүр нээх', 'open', 'tab');
await link('open', 'Профайл', 'profile', 'back'); await link('open', 'Дэлгүүр нээх', 'sdash', 'inst', -1);
// payment and cancel
await link('checkout', 'Захиалга баталгаажуулах · 194,000₮', 'pay');
await link('pay', 'Захиалга', 'orders', 'back'); await link('pay', 'Төлсөн', 'orders');
await link('orders', 'Төлөх', 'pay', 'inst', -1);
await link('detail', 'Захиалга цуцлах', 'cancel');
await link('cancel', 'Болих', 'detail'); await link('cancel', 'Захиалга цуцлах', 'orders', 'inst', -1);
// seller sheets
await react(await figma.getNodeByIdAsync('7:191'), 'price', 'sdash:Үнэ шинэчлэх');
await react(await figma.getNodeByIdAsync('7:198'), 'restock', 'sdash:Бараа орлого авах');
for (const t of T('sdash', 'Орлого авах')) await react(inst(t), 'restock', 'sdash:Орлого авах');
const pr = T('sprod', 'Wireless Earbuds')[0]; await react(pr.parent.parent || pr.parent, 'price', 'sprod:row');
await link('price', 'Хадгалах', 'sprod'); await link('price', 'Болих', 'sprod', 'inst', -1);
await link('restock', 'Орлого авах', 'sprod', 'inst', 0); await link('restock', 'Болих', 'sprod', 'inst', -1);
// admin
await link('alogin', 'Нэвтрэх', 'adm', 'inst', -1);
for (const k of ['adm', 'admcat']) await react(T(k, 'Гарах')[0].parent, 'alogin', k + ':Гарах');
for (const t of T('adm', 'Хаах')) await react(t.parent.type === 'INSTANCE' ? t.parent : t, 'close', 'adm:Хаах');
await link('close', 'Болих', 'adm'); await link('close', 'Хаах', 'adm', 'inst', -1);
pg.flowStartingPoints = [
  { nodeId: S.home, name: 'Зочин / Хэрэглэгч' }, { nodeId: S.login, name: 'Нэвтрэх' },
  { nodeId: S.sdash, name: 'Борлуулагч' }, { nodeId: S.alogin, name: 'Админ' }];
return log;
