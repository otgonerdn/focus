// Box-and-line diagrams: class, control (BCE), ER, state, architecture, deployment, screen flow, use case views.

// ---------------------------------------------------------------- domain class diagram
const K = (id, x, y, attrs, ops, o = {}) => ({ id, type: 'class', name: o.name ?? id, x, y, w: o.w ?? 250, attrs, ops, stereo: o.stereo });
const link = (a, b, ca, cb, o = {}) => ({ a, b, ca, cb, ...o });
const comp = (a, b, ca, cb, o = {}) => ({ a, b, ca, cb, tail: 'dia', ...o });

const CLASS = {
  kind: 'class', title: 'Focus · domain (entity) классууд', w: 1340,
  nodes: [
    K('Seller', 40, 70, ['full_name : str', 'phone : str {unique}'], []),
    K('User', 360, 70, ['username : str {unique}', 'password : hash', 'is_staff : bool'], [], { stereo: 'нэвтрэх эрх' }),
    K('Customer', 690, 70, ['full_name : str', 'phone : str {unique}', 'city, district : str', 'khoroo, building : str'], ['+ has_address() : bool']),
    K('Cart', 1020, 70, ['updated_at : datetime'], ['+ add(product, qty)', '+ setQuantity(item, qty)', '+ remove(item)', '+ clear()']),
    K('Store', 40, 270, ['name : str', 'slug : str {unique}', 'phone : str', 'delivery_fee : int', 'delivery_time : enum', 'status : StoreStatus'], ['+ open()', '+ approve()', '+ close()']),
    K('Category', 360, 270, ['name : str', 'slug : str {unique}', 'sort : int'], []),
    K('Review', 690, 270, ['rating : int {1..5}', 'comment : str', 'created_at : datetime'], []),
    K('CartItem', 1020, 270, ['quantity : int'], []),
    K('StockReceipt', 40, 560, ['quantity : int', 'note : str', 'stock_after : int', 'created_at : datetime'], []),
    K('Product', 360, 560, ['name : str', 'price : int', 'stock : int', 'sold : int', 'status : ProductStatus'], ['+ setPrice(price)', '+ receiveStock(qty)', '+ takeStock(qty)', '+ returnStock(qty)', '+ incrementSold(qty)', '+ hide()']),
    K('OrderItem', 690, 560, ['name : str', 'quantity : int', 'unit_price : int'], ['+ line_total() : int']),
    K('PlatformSettings', 1020, 560, ['bank_name : str', 'bank_account : str', 'bank_holder : str'], ['+ load()'], { stereo: 'singleton' }),
    K('Delivery', 40, 870, ['phone : str', 'address : str', 'fee : int', 'delivered_at : datetime [0..1]'], ['+ markReceived()']),
    K('SubOrder', 360, 870, ['sub_total : int', 'delivery_fee : int', 'status : SubStatus'], ['+ receive()', '+ cancel()']),
    K('Order', 690, 870, ['order_number : str {unique}', 'phone : str', 'address : str', 'total_amount : int', 'payment_method : PaymentMethod', 'payment_status : PaymentStatus'], ['+ place()', '+ reportTransfer()', '+ markPaid()', '+ cancel()']),
    K('Payment', 1020, 870, ['amount : int', 'status : PaymentStatus', 'reported_at : datetime [0..1]', 'paid_at : datetime [0..1]'], ['+ markPaid()', '+ cancel()']),
    K('StoreStatus', 40, 1170, ['PENDING', 'ACTIVE', 'BLOCKED'], [], { stereo: 'enumeration', w: 210 }),
    K('ProductStatus', 290, 1170, ['ACTIVE', 'HIDDEN'], [], { stereo: 'enumeration', w: 210 }),
    K('PaymentStatus', 540, 1170, ['PENDING', 'PAID', 'FAILED', 'COD'], [], { stereo: 'enumeration', w: 210 }),
    K('PaymentMethod', 790, 1170, ['TRANSFER', 'COD'], [], { stereo: 'enumeration', w: 210 }),
    K('SubStatus', 1040, 1170, ['PENDING', 'COMPLETED', 'CANCELLED'], [], { stereo: 'enumeration', w: 210 }),
  ],
  edges: [
    link('User', 'Seller', '1', '0..1', { as: 'l', bs: 'r' }),
    link('User', 'Customer', '1', '0..1', { as: 'r', bs: 'l' }),
    link('Customer', 'Cart', '1', '1'),
    comp('Cart', 'CartItem', '1', '0..*'),
    link('Seller', 'Store', '1', '1'),
    link('Store', 'Product', '1', '0..*', { as: 'r', ap: 0.75, bs: 'l', bp: 0.2, mid: 308 }),
    link('Category', 'Product', '1', '0..*', { as: 'b', bs: 't' }),
    link('Category', 'Category', '', 'parent 0..1', { as: 'r', ap: 0.6, bs: 't', bp: 0.75, via: [[645, null], [null, 244], [547.5, null]] }),
    link('Product', 'StockReceipt', '1', '0..*', { as: 'l', ap: 0.375, bs: 'r' }),
    link('Store', 'StockReceipt', '1', '0..*', { as: 'b', bs: 't' }),
    link('Customer', 'Review', '1', '0..*', { as: 'b', bs: 't' }),
    link('Review', 'Product', '0..*', '1', { as: 'l', ap: 0.7, bs: 'r', bp: 0.15, mid: 665 }),
    link('Product', 'OrderItem', '0..1', '0..*', { as: 'r', ap: 0.35, bs: 'l' }),
    link('CartItem', 'Product', '0..*', '1', { as: 'b', bs: 't', bp: 0.85, via: [[null, 505], [572.5, null]] }),
    link('Review', 'Order', '0..*', '1', { as: 'r', bs: 't', bp: 0.85, via: [[975, null], [null, 838], [902.5, null]] }),
    comp('SubOrder', 'OrderItem', '1', '1..*', { as: 't', ap: 0.7, bs: 'b', via: [[null, 826], [815, null]] }),
    link('Store', 'SubOrder', '1', '0..*', { as: 'r', ap: 0.92, bs: 't', bp: 0.15, via: [[324, null], [null, 848], [397.5, null]] }),
    comp('Order', 'SubOrder', '1', '1..*', { as: 'l', bs: 'r' }),
    comp('Order', 'Payment', '1', '1', { as: 'r', ap: 0.25, bs: 'l' }),
    comp('SubOrder', 'Delivery', '1', '1', { as: 'l', ap: 0.4, bs: 'r' }),
    link('Customer', 'Order', '0..1', '0..*', { as: 't', ap: 0.8, bs: 't', bp: 0.6, via: [[null, 50], [1305, null], [null, 856], [840, null]] }),
  ],
};

// ---------------------------------------------------------------- control classes (Boundary - Control - Entity)
function bce(title, rows) {
  const nodes = [], edges = [];
  let y = 70, i = 0;
  for (const row of rows) {
    const c = row.control;
    const ch = 42 + (c.attrs?.length ? c.attrs.length * 19 + 10 : 0) + c.ops.length * 19 + 10;
    const eh = row.entities.length * 62 - 10, bh = row.screens.length * 66 - 14;
    const h = Math.max(ch, eh, bh);
    i++;
    const cid = `c${i}`;
    nodes.push({ id: cid, type: 'class', name: c.name, stereo: `control · ${c.uc}`, x: 390, y: y + (h - ch) / 2, w: 330, attrs: c.attrs ?? [], ops: c.ops });
    row.screens.forEach((s, k) => {
      const id = `b${i}_${k}`;
      nodes.push({ id, type: 'box', stereo: 'boundary', name: s, x: 40, y: y + (h - bh) / 2 + k * 66, w: 260, h: 52 });
      edges.push({ a: id, b: cid, as: 'r', bs: 'l', head: 'arrow', mid: 345 });
    });
    row.entities.forEach((n, k) => {
      const id = `e${i}_${k}`;
      nodes.push({ id, type: 'box', stereo: 'entity', name: n, fill: '#DDF1F3', x: 820, y: y + (h - eh) / 2 + k * 62, w: 210, h: 52 });
      edges.push({ a: cid, b: id, as: 'r', bs: 'l', head: 'arrow', mid: 770 });
    });
    y += h + 36;
  }
  return { kind: 'class', title, w: 1070, h: y + 4, nodes, edges };
}

const sellerRows = [
    { screens: ['MOCK10 Борлуулагчийн самбар', 'MOCK12 Дэлгүүрийн тохиргоо'], control: { name: 'ShopController', uc: 'UC7', attrs: ['- store : Store'], ops: ['+ showRegisterForm()', '+ registerSeller(name, phone, password, storeName)', '+ openStore(name)', '+ updateSettings(data)', '+ showDashboard()'] }, entities: ['Seller', 'Store'] },
    { screens: ['MOCK11 Бараа', 'MOCK13 Бараа нэмэх, засах'], control: { name: 'ProductController', uc: 'UC8', attrs: ['- products : Product[*]'], ops: ['+ listProducts()', '+ addProduct(data)', '+ editProduct(product, data)', '+ removeProduct(product)'] }, entities: ['Product', 'Category'] },
    { screens: ['MOCK11 Бараа'], control: { name: 'PriceController', uc: 'UC9', ops: ['+ setPrice(product, price)'] }, entities: ['Product'] },
    { screens: ['MOCK11 Бараа'], control: { name: 'StockController', uc: 'UC10', ops: ['+ receiveStock(product, qty, note)', '+ listReceipts()'] }, entities: ['StockReceipt', 'Product'] },
    { screens: ['MOCK16 Захиалга'], control: { name: 'SellerOrderController', uc: 'UC14', ops: ['+ listOrders(tab)'] }, entities: ['SubOrder', 'OrderItem', 'Delivery'] },
];

const CONTROL = {
  'control-guest': bce('Control ба Entity: Зочин (UC1, UC2)', [
    { screens: ['MOCK01 Нүүр хуудас', 'MOCK02 Жагсаалт, хайлт', 'MOCK03 Барааны дэлгэрэнгүй'], control: { name: 'CatalogController', uc: 'UC1', attrs: ['- categories : Category[*]', '- products : Product[*]', '- searchText : str'], ops: ['+ showHome()', '+ listCategories()', '+ browseProducts(category, sort)', '+ searchProducts(text)', '+ showProduct(id)'] }, entities: ['Category', 'Product', 'Review'] },
    { screens: ['MOCK04 Бүртгүүлэх'], control: { name: 'RegisterController', uc: 'UC2', attrs: ['- newCustomer : Customer'], ops: ['+ showForm()', '+ register(fullName, phone, password)'] }, entities: ['Customer'] },
  ]),
  'control-customer-order': bce('Control ба Entity: сагс, захиалга (UC3, UC4)', [
    { screens: ['MOCK03 Барааны дэлгэрэнгүй', 'MOCK05 Сагс'], control: { name: 'CartController', uc: 'UC3', attrs: ['- cart : Cart'], ops: ['+ showCart()', '+ addToCart(product, qty)', '+ updateQuantity(item, qty)', '+ removeFromCart(item)'] }, entities: ['Cart', 'CartItem', 'Product'] },
    { screens: ['MOCK06 Бараа захиалах', 'MOCK17 Дансаар шилжүүлэх'], control: { name: 'CheckoutController', uc: 'UC4', attrs: ['- cart : Cart', '- order : Order'], ops: ['+ showCheckout()', '+ enterAddress(phone, address)  «4a»', '+ choosePayment(method)  «4b»', '+ placeOrder()', '+ showPayment(order)', '+ reportTransfer(order, note)'] }, entities: ['Order', 'SubOrder', 'OrderItem', 'Payment', 'Delivery', 'Product'] },
  ]),
  'control-customer-after': bce('Control ба Entity: цуцлах, хүлээн авах, үнэлэх (UC5, UC6, UC6a)', [
    { screens: ['MOCK07 Миний захиалга', 'MOCK08 Захиалгын дэлгэрэнгүй'], control: { name: 'CancelOrderController', uc: 'UC5', attrs: ['- order : Order'], ops: ['+ showOrder(number)', '+ cancelOrder(order)'] }, entities: ['Order', 'SubOrder', 'Product', 'Payment'] },
    { screens: ['MOCK08 Захиалгын дэлгэрэнгүй'], control: { name: 'ReceiptController', uc: 'UC6', attrs: ['- subOrder : SubOrder'], ops: ['+ confirmReceived(subOrder)'] }, entities: ['SubOrder', 'Delivery', 'Payment'] },
    { screens: ['MOCK09 Бараа үнэлэх'], control: { name: 'ReviewController', uc: 'UC6a', attrs: ['- order : Order'], ops: ['+ showReviewForm(order)', '+ rateProduct(order, product, rating, comment)'] }, entities: ['Review', 'OrderItem'] },
  ]),
  'control-seller': bce('Control ба Entity: Борлуулагч (UC7–UC10, UC14)', sellerRows),
  'control-admin': bce('Control ба Entity: Admin (UC11–UC13, UC15)', [
    { screens: ['MOCK14 Admin-ы самбар'], control: { name: 'StoreApprovalController', uc: 'UC11', ops: ['+ listStores(status)', '+ approveStore(store)', '+ closeStore(store)'] }, entities: ['Store'] },
    { screens: ['MOCK14 Admin-ы самбар', 'MOCK17 Төлбөр баталгаажуулах'], control: { name: 'PaymentController', uc: 'UC15', ops: ['+ listTransfers()', '+ confirmTransfer(order)', '+ cancelOrder(order)'] }, entities: ['Order', 'Payment', 'Product'] },
    { screens: ['MOCK14 Admin-ы самбар'], control: { name: 'StatisticsController', uc: 'UC13', ops: ['+ showDashboard()', '+ platformTotals()', '+ salesByDay()', '+ salesByCategory()', '+ salesByStore()'] }, entities: ['Order', 'SubOrder', 'Category'] },
    { screens: ['MOCK15 Ангилал'], control: { name: 'CategoryController', uc: 'UC12', ops: ['+ listCategories()', '+ saveCategory(name, parent, sort)'] }, entities: ['Category'] },
  ]),
};

// ---------------------------------------------------------------- state machines
const st = (id, x, y, w, name, lines, o = {}) => ({ id, type: 'state', name, lines, x, y, w, ...o });
const ini = (id, x, y) => ({ id, type: 'init', x, y });
const fin = (id, x, y) => ({ id, type: 'final', x, y });
const go = (a, b, label, o = {}) => ({ a, b, label, head: 'arrow', ...o });

const STATE = {
  'state-order': {
    kind: 'stm', title: 'Захиалгын төлбөрийн төлөв (ORDER)', w: 1120, h: 610,
    nodes: [
      ini('i', 551, 118),
      st('p', 100, 100, 240, 'PENDING', ['Төлбөр хүлээгдэж байна', 'шилжүүлэг мэдэгдээгүй']),
      st('c', 780, 100, 240, 'COD', ['Хүлээн авахдаа бэлнээр төлнө']),
      st('r', 100, 330, 240, 'PENDING · мэдэгдсэн', ['Шилжүүлгийн мэдэгдэл бичигдсэн', 'Admin хуулгаа шалгана']),
      st('no', 440, 330, 240, 'FAILED', ['entry / үлдэгдэл буцаах', 'дэд захиалгууд цуцлагдана']),
      st('ok', 780, 330, 240, 'PAID', ['entry / борлуулалт бичих']),
      fin('f1', 548, 470), fin('f2', 1062, 345),
    ],
    edges: [
      go('i', 'p', 'placeOrder()\n[дансаар]', { as: 'l', bs: 'r', at: [445, 96] }),
      go('i', 'c', 'placeOrder()\n[бэлнээр]', { as: 'r', bs: 'l', at: [672, 96] }),
      go('p', 'r', 'reportTransfer()', { as: 'b', bs: 't' }),
      go('p', 'no', 'cancelOrder()\nexpireUnpaid() [24ц]', { as: 'r', ap: 0.8, bs: 't', bp: 0.2, via: [[488, null]], at: [496, 232, 'start'] }),
      go('c', 'no', 'cancelOrder()\n[SubOrder бүр PENDING]', { as: 'l', ap: 0.8, bs: 't', bp: 0.8, via: [[632, null]], at: [640, 232, 'start'] }),
      go('c', 'ok', 'confirmReceived()\n[бүх SubOrder дууссан]', { as: 'b', ap: 0.65, bs: 't', bp: 0.65, at: [944, 232, 'start'] }),
      go('r', 'no', 'cancelOrder()', { as: 'r', bs: 'l' }),
      go('r', 'ok', 'confirmTransfer()\n[Admin: мөнгө орсон]', { as: 'b', bs: 'b', bp: 0.35, via: [[null, 540], [864, null]], at: [540, 560] }),
      go('no', 'f1', '', { as: 'b', bs: 't' }),
      go('ok', 'f2', '', { as: 'r', bs: 'l' }),
    ],
  },
  'state-suborder': {
    kind: 'stm', title: 'Дэд захиалгын төлөв (SUB_ORDER): дэлгүүр тус бүрийн хүргэлт', w: 1020, h: 340,
    nodes: [
      ini('i', 40, 108), st('p', 160, 90, 250, 'PENDING', ['Дэлгүүрт ирсэн дэд захиалга']),
      st('ok', 650, 55, 250, 'COMPLETED', ['entry / хүлээн авсан огноо тэмдэглэх']), st('no', 650, 200, 250, 'CANCELLED', ['entry / үлдэгдэл буцаах']),
      fin('f1', 950, 70), fin('f2', 950, 215),
      { id: 'n', type: 'text', x: 40, y: 310, text: 'PACKED, SHIPPED төлөв нь зөвхөн нэмэлт горимд хэрэглэгдэнэ (use case диаграмд байхгүй).', italic: true },
    ],
    edges: [
      go('i', 'p', 'placeOrder()', { at: [102, 78] }),
      go('p', 'ok', 'confirmReceived()\n[Order PAID эсвэл COD]', { as: 'r', ap: 0.3, bs: 'l', mid: 450, at: [552, 52] }),
      go('p', 'no', 'cancelOrder()', { as: 'r', ap: 0.7, bs: 'l', mid: 450, at: [552, 220] }),
      go('ok', 'f1'), go('no', 'f2'),
    ],
  },
  'state-store': {
    kind: 'stm', title: 'Дэлгүүрийн төлөв (STORE)', w: 1200, h: 300,
    nodes: [
      ini('i', 40, 111), st('p', 180, 90, 200, 'PENDING', ['Сайтад харагдахгүй']), st('a', 520, 90, 220, 'ACTIVE', ['Бараа нь харагдаж, зарагдана']),
      st('b', 880, 90, 200, 'BLOCKED', ['Бараа нь нуугдана']), fin('f', 1130, 108),
    ],
    edges: [
      go('i', 'p', 'openStore()', { at: [116, 108] }),
      go('p', 'a', 'approveStore()', { at: [450, 110] }),
      go('a', 'b', 'closeStore()', { at: [810, 110] }),
      go('p', 'b', 'closeStore()  [татгалзсан]', { as: 'b', bs: 'b', via: [[null, 230], [980, null]] }),
      go('b', 'f'),
    ],
  },
  'state-product': {
    kind: 'stm', title: 'Барааны төлөв (PRODUCT)', w: 1040, h: 370,
    nodes: [
      ini('i', 40, 122), st('a', 180, 80, 300, 'ACTIVE', ['setPrice() / үнэ шинэчлэх', 'receiveStock() / үлдэгдэл нэмэгдэнэ', 'placeOrder() / үлдэгдэл хасагдана', 'cancelOrder() / үлдэгдэл нэмэгдэнэ']),
      st('h', 750, 80, 240, 'HIDDEN', ['Сайтад харагдахгүй', 'захиалгын түүхэд үлдэнэ']), fin('f', 318, 290),
    ],
    edges: [
      go('i', 'a', 'addProduct()', { at: [112, 122] }),
      go('a', 'h', 'removeProduct() [захиалгад орсон]\neditProduct() [нуух]', { as: 'r', ap: 0.25, bs: 'l', bp: 0.36, at: [615, 80] }),
      go('h', 'a', 'editProduct() [дахин харуулах]', { as: 'l', ap: 0.8, bs: 'r', bp: 0.549, at: [615, 152] }),
      go('a', 'f', 'removeProduct() [захиалгад ороогүй]', { as: 'b', bs: 't' }),
    ],
  },
};

// ---------------------------------------------------------------- architecture, deployment, screen flow
const box = (id, x, y, w, name, lines = [], o = {}) => ({ id, type: 'box', name, lines, x, y, w, ...o });
const pkg = (id, x, y, w, h, name, o = {}) => ({ id, type: 'pkg', x, y, w, h, name, ...o });

const ARCH = {
  'architecture': {
    kind: 'cmp', title: 'Focus · давхаргат архитектур (Django 4.2, сервер талын HTML)', w: 1100, h: 900,
    nodes: [
      pkg('pf', 40, 60, 1020, 160, 'Front end · Browser'),
      box('ui', 70, 100, 320, 'Дэлгэцүүд MOCK01–MOCK17', ['Django template-ээс үүссэн HTML', 'гар утас, компьютерт нийцнэ'], { stereo: 'boundary', h: 92 }),
      box('js', 440, 100, 260, 'focus.js', ['нэмэлт сайжруулалт', 'хайлтын санал (fetch, JSON)'], { h: 92 }),
      box('css', 760, 100, 270, 'focus.css', ['Tailwind CSS v4 build'], { h: 92 }),
      pkg('pb', 40, 300, 1020, 420, 'Back end · Django'),
      box('url', 70, 340, 240, 'urls.py', ['хаяг → view'], { h: 76 }),
      box('dec', 390, 340, 280, 'decorators.py', ['customer_required, seller_required', 'staff_required, extras_only'], { h: 76 }),
      box('view', 750, 340, 280, 'views_*.py', ['shop · account · seller · manage'], { stereo: 'control', h: 76 }),
      box('form', 70, 480, 240, 'forms.py', ['оролтын шалгалт'], { h: 76 }),
      box('svc', 390, 480, 280, 'services.py', ['бизнес дүрэм, transaction.atomic', 'place_order, cancel_unpaid, …'], { stereo: 'service', h: 92 }),
      box('tpl', 750, 480, 280, 'templates/', ['HTML-ийг сервер дээр угсарна'], { h: 76 }),
      box('mdl', 390, 610, 280, 'models.py', ['Django ORM: Order, Product, …'], { stereo: 'entity', h: 80, fill: '#DDF1F3' }),
      box('cmd', 750, 610, 280, 'management commands', ['expire_unpaid, backup_db, seed_demo'], { h: 80 }),
      pkg('pd', 40, 760, 1020, 110, 'Өгөгдөл'),
      box('db', 390, 792, 280, 'SQLite', ['db.sqlite3'], { stereo: 'database', h: 66 }),
      box('media', 750, 792, 280, 'Media файл', ['барааны зураг, лого'], { h: 66 }),
    ],
    edges: [
      { a: 'ui', b: 'url', as: 'b', bs: 't', ap: 0.55, bp: 0.733, head: 'arrow', label: 'HTTP(S): HTML form GET/POST\nsession cookie + CSRF token', at: [256, 250, 'start'] },
      { a: 'js', b: 'url', as: 'b', bs: 't', bp: 0.9, head: 'arrow', via: [[null, 278], [286, null]], label: 'GET хайлтын санал (JSON)', at: [580, 266, 'start'] },
      { a: 'url', b: 'dec', head: 'arrow' }, { a: 'dec', b: 'view', head: 'arrow' },
      { a: 'view', b: 'tpl', as: 'b', bs: 't', ap: 0.7, bp: 0.7, head: 'arrow', label: 'render()' },
      { a: 'view', b: 'svc', as: 'b', bs: 't', ap: 0.3, head: 'arrow', via: [[null, 462], [530, null]] },
      { a: 'view', b: 'form', as: 'b', bs: 't', ap: 0.1, head: 'arrow', via: [[null, 446], [190, null]] },
      { a: 'svc', b: 'mdl', as: 'b', bs: 't', head: 'arrow' },
      { a: 'form', b: 'mdl', as: 'b', bs: 'l', head: 'arrow', label: 'ModelForm', at: [200, 642, 'start'] },
      { a: 'cmd', b: 'svc', as: 'l', ap: 0.3, bs: 'r', head: 'arrow', mid: 710 },
      { a: 'mdl', b: 'db', as: 'b', bs: 't', head: 'arrow', label: 'SQL' },
      { a: 'mdl', b: 'media', as: 'b', ap: 0.8, bs: 't', head: 'arrow', via: [[null, 738], [890, null]], label: 'ImageField', at: [760, 732] },
    ],
  },
  'deployment': {
    kind: 'dep', title: 'Focus · байршуулалт (Docker Compose)', w: 1100, h: 540,
    nodes: [
      pkg('dev', 40, 60, 260, 170, '«device» Хэрэглэгчийн төхөөрөмж'),
      box('br', 70, 110, 200, 'Web browser', ['компьютер, гар утас'], { h: 80 }),
      pkg('srv', 380, 60, 680, 440, '«node» Сервер · Docker Compose'),
      box('caddy', 410, 110, 260, 'caddy', ['caddy:2-alpine · порт 80, 443', 'автомат HTTPS, /media/* өгнө'], { stereo: 'container', h: 100 }),
      box('web', 770, 110, 260, 'web', ['gunicorn + Django · порт 8000', 'static файл: WhiteNoise'], { stereo: 'container', h: 100 }),
      box('cron', 770, 270, 260, 'cron', ['expire_unpaid: 10 мин тутам', 'backup_db: өдөрт нэг удаа'], { stereo: 'container', h: 100 }),
      box('vol', 410, 420, 620, 'data: /data', ['db.sqlite3 · media · backup'], { stereo: 'volume', h: 66, fill: '#DDF1F3' }),
    ],
    edges: [
      { a: 'br', b: 'caddy', head: 'arrow', label: 'HTTPS' },
      { a: 'caddy', b: 'web', head: 'arrow', label: ':8000' },
      { a: 'caddy', b: 'vol', as: 'b', bs: 't', bp: 0.21, head: 'arrow', label: 'media (унших)' },
      { a: 'web', b: 'vol', as: 'l', ap: 0.8, bs: 't', bp: 0.5, head: 'arrow', via: [[720, null]], label: 'унших, бичих', at: [712, 250, 'end'] },
      { a: 'cron', b: 'vol', as: 'b', bs: 't', bp: 0.79, head: 'arrow' },
    ],
  },
  'screens': {
    kind: 'ui', title: 'Олон дэлгэц, нэг control: дараах, буцах, хадгалах, болих', w: 1230, h: 620,
    nodes: [
      pkg('pc', 40, 60, 230, 210, '«control» CartController'),
      box('cart', 55, 130, 200, 'Сагс', ['MOCK05'], { h: 80 }),
      pkg('pk', 400, 60, 525, 210, '«control» CheckoutController'),
      box('co', 425, 130, 195, 'Бараа захиалах', ['MOCK06', '4a хаяг · 4b төлбөр'], { h: 80 }),
      box('pay', 715, 130, 190, 'Дансаар шилжүүлэх', ['MOCK17'], { h: 80 }),
      box('det', 990, 70, 200, 'Захиалгын дэлгэрэнгүй', ['MOCK08'], { h: 60 }),
      box('mine', 990, 200, 200, 'Миний захиалга', ['MOCK07'], { h: 60 }),
      pkg('pp', 400, 360, 525, 210, '«control» ProductController'),
      box('list', 425, 430, 160, 'Бараа', ['MOCK11'], { h: 80 }),
      box('pform', 730, 430, 175, 'Бараа нэмэх, засах', ['MOCK13'], { h: 80 }),
    ],
    edges: [
      { a: 'cart', b: 'co', as: 'r', ap: 0.3, bs: 'l', bp: 0.3, head: 'arrow', label: 'дараах: «Захиалах»', at: [336, 146] },
      { a: 'co', b: 'cart', as: 'l', ap: 0.75, bs: 'r', bp: 0.75, head: 'arrow', label: 'буцах: «‹ Сагс»', at: [336, 206] },
      { a: 'co', b: 'pay', as: 'r', bs: 'l', head: 'arrow', label: 'дансаар', at: [667, 162] },
      { a: 'co', b: 'det', as: 't', ap: 0.7, bs: 'l', head: 'arrow', via: [[null, 100]], label: 'хадгалах: «Захиалга баталгаажуулах» [бэлнээр]', at: [764, 93] },
      { a: 'pay', b: 'pay', as: 'b', ap: 0.15, bs: 'b', bp: 0.55, head: 'arrow', via: [[null, 232], [820, null]], label: 'хадгалах: «Би шилжүүлсэн»', at: [789, 248] },
      { a: 'pay', b: 'mine', as: 'b', ap: 0.85, bs: 'b', head: 'arrow', via: [[null, 300], [1090, null]], label: 'болих: «Захиалгыг цуцлах»', at: [985, 293] },
      { a: 'list', b: 'pform', as: 'r', ap: 0.2, bs: 'l', bp: 0.2, head: 'arrow', label: '«Бараа нэмэх», засах', at: [657, 438] },
      { a: 'pform', b: 'list', as: 'l', ap: 0.55, bs: 'r', bp: 0.55, head: 'arrow', label: '«Хадгалах»', at: [657, 468] },
      { a: 'pform', b: 'list', as: 'l', ap: 0.88, bs: 'r', bp: 0.88, head: 'arrow', label: '«Болих»', at: [657, 494] },
    ],
  },
};

// ---------------------------------------------------------------- use case views per actor
const uc = (id, x, y, name, w = 290) => ({ id, type: 'usecase', name, x, y, w, h: 50 });
const act = (id, x, y, name) => ({ id, type: 'actor', name, x, y });
const uses = (a, b, o = {}) => ({ a, b, straight: true, as: 'r', bs: 'l', ...o });
const inc = (a, b, o = {}) => ({ a, b, straight: true, dash: true, head: 'arrow', label: '«include»', as: 'r', bs: 'l', ...o });

const UC = {
  'focus-uc-1-buyer': {
    kind: 'uc', title: 'Зочин ба Хэрэглэгчийн use case', w: 860, h: 700,
    nodes: [
      act('g', 50, 110, 'Зочин'), act('c', 50, 430, 'Хэрэглэгч'), pkg('s', 180, 60, 640, 610, 'Focus'),
      uc('u1', 220, 100, '1. Бараа хайж үзэх'), uc('u2', 220, 180, '2. Бүртгүүлэх'),
      uc('u3', 220, 290, '3. Сагсанд бараа нэмж, хасах'), uc('u4', 220, 370, '4. Бараа захиалах'),
      uc('u5', 220, 470, '5. Захиалга цуцлах'), uc('u6', 220, 560, '6. Хүлээн авсныг баталгаажуулах'),
      uc('a', 570, 330, '4a. Хаяг оруулах', 220), uc('b', 570, 415, '4b. Төлбөр сонгох', 220), uc('r', 570, 560, '6a. Бараа үнэлэх', 220),
    ],
    edges: [
      { a: 'c', b: 'g', as: 't', bs: 'b', head: 'tri' },
      uses('g', 'u1'), uses('g', 'u2'), uses('c', 'u3'), uses('c', 'u4'), uses('c', 'u5'), uses('c', 'u6'),
      inc('u4', 'a'), inc('u4', 'b'), inc('u6', 'r'),
    ],
  },
  'focus-uc-2-seller': {
    kind: 'uc', title: 'Борлуулагчийн use case', w: 640, h: 520,
    nodes: [
      act('s', 50, 230, 'Борлуулагч'), pkg('b', 200, 60, 400, 430, 'Focus'),
      uc('u7', 240, 100, '7. Дэлгүүр нээж тохируулах', 320), uc('u8', 240, 180, '8. Бараа нэмж, хасах, засах', 320), uc('u9', 240, 260, '9. Үнэ шинэчлэх', 320),
      uc('u10', 240, 340, '10. Бараа орлого авах', 320), uc('u14', 240, 420, '14. Захиалга харах', 320),
    ],
    edges: ['u7', 'u8', 'u9', 'u10', 'u14'].map((id) => uses('s', id)),
  },
  'focus-uc-3-admin': {
    kind: 'uc', title: 'Admin-ы use case', w: 640, h: 450,
    nodes: [
      act('a', 50, 190, 'Admin'), pkg('b', 200, 60, 400, 360, 'Focus'),
      uc('u11', 240, 100, '11. Дэлгүүр баталгаажуулж, хаах', 320), uc('u12', 240, 180, '12. Ангилал нэмж, засах', 320), uc('u13', 240, 260, '13. Борлуулалтын статистик харах', 320),
      uc('u15', 240, 340, '15. Төлбөр баталгаажуулах', 320),
    ],
    edges: ['u11', 'u12', 'u13', 'u15'].map((id) => uses('a', id)),
  },
};

// ---------------------------------------------------------------- views sized for a printed report page
// the entity classes in two halves, each small enough to stay legible on one landscape page
const E = (id, x, y, attrs, ops, o) => K(id, x, y, attrs, ops, { w: 230, ...o });
const VIEWS = {
  'class-catalog': {
    kind: 'class', title: 'Entity класс: бүртгэл, дэлгүүр, бараа (UC1, UC2, UC7–UC12)', w: 1130,
    nodes: [
      E('Seller', 40, 70, ['full_name : str', 'phone : str {unique}'], []),
      E('User', 320, 70, ['username : str {unique}', 'password : hash', 'is_staff : bool'], [], { stereo: 'нэвтрэх эрх' }),
      E('Customer', 600, 70, ['full_name : str', 'phone : str {unique}', 'city, district : str', 'khoroo, building : str'], ['+ has_address() : bool']),
      E('Store', 40, 250, ['name : str', 'slug : str {unique}', 'phone : str', 'delivery_fee : int', 'delivery_time : enum', 'status : StoreStatus'], ['+ open()', '+ approve()', '+ close()']),
      E('Category', 320, 250, ['name : str', 'slug : str {unique}', 'sort : int'], []),
      E('StockReceipt', 320, 430, ['quantity : int', 'note : str', 'stock_after : int', 'created_at : datetime'], []),
      E('Product', 600, 390, ['name : str', 'price : int', 'stock : int', 'sold : int', 'status : ProductStatus'], ['+ setPrice(price)', '+ receiveStock(qty)', '+ takeStock(qty)', '+ returnStock(qty)', '+ incrementSold(qty)', '+ hide()']),
      E('Review', 880, 390, ['rating : int {1..5}', 'comment : str', 'created_at : datetime'], []),
      E('StoreStatus', 320, 595, ['PENDING', 'ACTIVE', 'BLOCKED'], [], { stereo: 'enumeration', w: 210 }),
      E('ProductStatus', 880, 560, ['ACTIVE', 'HIDDEN'], [], { stereo: 'enumeration', w: 210 }),
    ],
    edges: [
      link('User', 'Seller', '1', '0..1', { as: 'l', bs: 'r' }),
      link('User', 'Customer', '1', '0..1', { as: 'r', bs: 'l' }),
      link('Seller', 'Store', '1', '1', { as: 'b', bs: 't', bp: 0.5 }),
      link('Store', 'StockReceipt', '1', '0..*', { as: 'r', ap: 0.85, bs: 'l' }),
      link('Store', 'Product', '1', '0..*', { as: 'b', bs: 'l', bp: 0.75, via: [[null, 584]] }),
      link('Product', 'StockReceipt', '1', '0..*', { as: 'l', ap: 0.4, bs: 'r' }),
      link('Category', 'Product', '1', '0..*', { as: 'r', ap: 0.75, bs: 't', via: [[715, null]] }),
      link('Category', 'Category', '', 'parent 0..1', { as: 't', ap: 0.7, bs: 'r', bp: 0.3, via: [[null, 232], [575, null], [null, 279]] }),
      link('Customer', 'Review', '1', '0..*', { as: 'r', ap: 0.7, bs: 't', via: [[995, null]] }),
      link('Review', 'Product', '0..*', '1', { as: 'l', bs: 'r', bp: 0.22 }),
    ],
  },
  'class-order': {
    kind: 'class', title: 'Entity класс: сагс, захиалга, төлбөр (UC3–UC6, UC13–UC15)', w: 1150,
    nodes: [
      E('Customer', 40, 70, ['full_name : str', 'phone : str {unique}'], []),
      E('Cart', 320, 70, ['updated_at : datetime'], ['+ add(product, qty)', '+ setQuantity(item, qty)', '+ remove(item)', '+ clear()']),
      E('CartItem', 610, 70, ['quantity : int'], []),
      E('Product', 890, 70, ['name : str', 'price : int', 'stock : int'], []),
      E('Payment', 40, 300, ['amount : int', 'status : PaymentStatus', 'reported_at : datetime [0..1]', 'paid_at : datetime [0..1]'], ['+ markPaid()', '+ cancel()']),
      E('Order', 320, 260, ['order_number : str {unique}', 'phone : str', 'address : str', 'total_amount : int', 'payment_method : PaymentMethod', 'payment_status : PaymentStatus'], ['+ place()', '+ reportTransfer()', '+ markPaid()', '+ cancel()']),
      E('SubOrder', 610, 270, ['sub_total : int', 'delivery_fee : int', 'status : SubStatus'], ['+ receive()', '+ cancel()']),
      E('OrderItem', 890, 270, ['name : str', 'quantity : int', 'unit_price : int'], ['+ line_total() : int']),
      E('Delivery', 610, 475, ['phone : str', 'address : str', 'fee : int', 'delivered_at : datetime [0..1]'], ['+ markReceived()']),
      E('PaymentStatus', 40, 540, ['PENDING', 'PAID', 'FAILED', 'COD'], [], { stereo: 'enumeration', w: 210 }),
      E('PaymentMethod', 320, 540, ['TRANSFER', 'COD'], [], { stereo: 'enumeration', w: 210 }),
      E('SubStatus', 890, 590, ['PENDING', 'COMPLETED', 'CANCELLED'], [], { stereo: 'enumeration', w: 210 }),
    ],
    edges: [
      link('Customer', 'Cart', '1', '1'),
      comp('Cart', 'CartItem', '1', '0..*'),
      link('CartItem', 'Product', '0..*', '1'),
      link('Customer', 'Order', '0..1', '0..*', { as: 'b', bs: 't', bp: 0.25, via: [[null, 220], [377.5, null]] }),
      comp('Order', 'Payment', '1', '1', { as: 'l', ap: 0.3, bs: 'r' }),
      comp('Order', 'SubOrder', '1', '1..*', { as: 'r', ap: 0.3, bs: 'l' }),
      comp('SubOrder', 'OrderItem', '1', '1..*', { as: 'r', ap: 0.4, bs: 'l' }),
      comp('SubOrder', 'Delivery', '1', '1', { as: 'b', bs: 't' }),
      link('Product', 'OrderItem', '0..1', '0..*', { as: 'b', bs: 't' }),
    ],
  },
  'control-seller-1': bce('Control ба Entity: дэлгүүр, бараа, үнэ (UC7–UC9)', sellerRows.slice(0, 3)),
  'control-seller-2': bce('Control ба Entity: бараа орлого, захиалга (UC10, UC14)', sellerRows.slice(3)),
  // all fifteen use cases on one landscape page: buyers on the left, seller and Admin on the right
  'focus-uc-all': {
    kind: 'uc', title: 'Focus: use case диаграм (UC1–UC15)', w: 1200, h: 760,
    nodes: [
      act('g', 40, 90, 'Зочин'), act('c', 40, 430, 'Хэрэглэгч'), act('s', 1110, 230, 'Борлуулагч'), act('a', 1110, 540, 'Admin'),
      pkg('p', 160, 56, 900, 680, 'Focus'),
      uc('u1', 190, 90, '1. Бараа хайж үзэх'), uc('u2', 190, 160, '2. Бүртгүүлэх'),
      uc('u3', 190, 300, '3. Сагсанд бараа нэмж, хасах'), uc('u4', 190, 390, '4. Бараа захиалах'), uc('u5', 190, 480, '5. Захиалга цуцлах'), uc('u6', 190, 590, '6. Хүлээн авсныг баталгаажуулах'),
      uc('a4', 520, 340, '4a. Хаяг оруулах', 200), uc('b4', 520, 420, '4b. Төлбөр сонгох', 200), uc('r6', 520, 590, '6a. Бараа үнэлэх', 200),
      ...['7. Дэлгүүр нээж тохируулах', '8. Бараа нэмж, хасах, засах', '9. Үнэ шинэчлэх', '10. Бараа орлого авах', '14. Захиалга харах'].map((t, i) => uc(`s${i}`, 750, 90 + i * 66, t)),
      ...['11. Дэлгүүр баталгаажуулж, хаах', '12. Ангилал нэмж, засах', '13. Борлуулалтын статистик харах', '15. Төлбөр баталгаажуулах'].map((t, i) => uc(`m${i}`, 750, 450 + i * 70, t)),
    ],
    edges: [
      { a: 'c', b: 'g', as: 't', bs: 'b', head: 'tri' },
      uses('g', 'u1'), uses('g', 'u2'), uses('c', 'u3'), uses('c', 'u4'), uses('c', 'u5'), uses('c', 'u6'),
      inc('u4', 'a4'), inc('u4', 'b4'), inc('u6', 'r6'),
      ...[0, 1, 2, 3, 4].map((i) => uses('s', `s${i}`, { as: 'l', bs: 'r' })),
      ...[0, 1, 2, 3].map((i) => uses('a', `m${i}`, { as: 'l', bs: 'r' })),
    ],
  },
};

export const GRAPH = { class: CLASS, ...CONTROL, ...STATE, ...ARCH, ...UC, ...VIEWS };
