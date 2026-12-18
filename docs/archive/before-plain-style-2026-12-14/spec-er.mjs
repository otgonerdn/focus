// The data model of Focus, drawn two ways by er.mjs:
//   er             physical: crow's foot, the real tables and columns of the database (market/models.py)
//   focus-er-chen  conceptual: Chen, the objects, relationships and attributes
// Both sit on a 4 × 4 grid chosen so that no two lines cross.

export const DOMAINS = {
  account: { name: 'Бүртгэл', color: '#1E3A5F' },
  catalog: { name: 'Дэлгүүр, бараа, үнэлгээ', color: '#0E6978' },
  order: { name: 'Сагс, захиалга', color: '#1D4ED8' },
  pay: { name: 'Төлбөр, хүргэлт', color: '#475569' },
};

// ---------------------------------------------------------------- physical
// column = name:type:flags   (P primary key, F foreign key, U unique, N may be null)
const table = (domain, col, row, db, cols, o = {}) => ({
  domain, col, row, db, more: o.more ?? 0, unique: o.unique,
  cols: cols.split(';').map((c) => { const [name, type, flags = ''] = c.trim().split(':'); return { name, type, flags }; }),
});

const TABLES = {
  CUSTOMER: table('account', 0, 0, 'market_customer', 'id:bigint:P; user_id:int:FU; phone:varchar(8):U; full_name:varchar(120); city:varchar(60); district:varchar(60); khoroo:varchar(60); building:varchar(120); created_at:datetime'),
  AUTH_USER: table('account', 1, 0, 'auth_user', 'id:int:P; username:varchar(150):U; password:varchar(128); is_staff:boolean; is_active:boolean; date_joined:datetime', { more: 5 }),
  SELLER: table('account', 2, 0, 'market_seller', 'id:bigint:P; user_id:int:FU; phone:varchar(8):U; full_name:varchar(120); created_at:datetime'),
  STORE: table('catalog', 3, 0, 'market_store', 'id:bigint:P; seller_id:bigint:FU; name:varchar(80); slug:varchar(90):U; description:varchar(240); logo:varchar(100); phone:varchar(8); status:varchar(10); delivery_fee:int; delivery_time:smallint; created_at:datetime', { more: 7 }),

  CART: table('order', 0, 1, 'market_cart', 'id:bigint:P; customer_id:bigint:FU; created_at:datetime; updated_at:datetime'),
  CART_ITEM: table('order', 1, 1, 'market_cartitem', 'id:bigint:P; cart_id:bigint:F; product_id:bigint:F; quantity:int', { unique: 'cart_id, product_id' }),
  PRODUCT: table('catalog', 2, 1, 'market_product', 'id:bigint:P; store_id:bigint:F; category_id:bigint:F; name:varchar(140); description:text; price:int; stock:int; image:varchar(100); image_url:varchar(500); status:varchar(8); sold:int; created_at:datetime; updated_at:datetime'),
  STOCK_RECEIPT: table('catalog', 3, 1, 'market_stockreceipt', 'id:bigint:P; product_id:bigint:F; store_id:bigint:F; quantity:int; note:varchar(120); stock_after:int; created_at:datetime'),

  REVIEW: table('catalog', 1, 2, 'market_review', 'id:bigint:P; product_id:bigint:F; customer_id:bigint:F; order_id:bigint:F; rating:smallint; comment:varchar(500); created_at:datetime', { unique: 'product_id, order_id, customer_id' }),
  ORDER_ITEM: table('order', 2, 2, 'market_orderitem', 'id:bigint:P; sub_order_id:bigint:F; product_id:bigint:FN; name:varchar(140); quantity:int; unit_price:int'),
  CATEGORY: table('catalog', 3, 2, 'market_category', 'id:bigint:P; parent_id:bigint:FN; name:varchar(80); slug:varchar(90):U; emoji:varchar(4); sort:smallint'),

  PAYMENT: table('pay', 0, 3, 'market_payment', 'id:bigint:P; order_id:bigint:FU; method:varchar(12); amount:int; status:varchar(8); reference:varchar(60); paid_at:datetime:N; reported_at:datetime:N; payer_note:varchar(100)'),
  ORDER: table('order', 1, 3, 'market_order', 'id:bigint:P; customer_id:bigint:FN; order_number:varchar(20):U; phone:varchar(8); region:varchar(40); address:varchar(300); note:varchar(240); total_amount:int; payment_method:varchar(8); payment_status:varchar(8); created_at:datetime', { more: 4 }),
  SUB_ORDER: table('order', 2, 3, 'market_suborder', 'id:bigint:P; order_id:bigint:F; store_id:bigint:F; sub_total:int; delivery_fee:int; status:varchar(10)', { more: 2, unique: 'order_id, store_id' }),
  DELIVERY: table('pay', 3, 3, 'market_delivery', 'id:bigint:P; sub_order_id:bigint:FU; phone:varchar(8); address:varchar(300); note:varchar(240); fee:int; shipped_at:datetime:N; delivered_at:datetime:N'),
};

// one foreign key: from the table that holds it (a) to the table it points at (b)
// side l/r: `at` is the column the line leaves from ('head': the table as a whole); side t/b: the place along the edge (0..1)
const fk = (a, as, aat, b, bs, bat, ea, eb, o = {}) => ({ a: [a, as, aat], b: [b, bs, bat], ea, eb, ...o });
const LINKS = [
  fk('CUSTOMER', 'r', 'user_id', 'AUTH_USER', 'l', 'id', 'zone', 'one'),
  fk('SELLER', 'l', 'user_id', 'AUTH_USER', 'r', 'id', 'zone', 'one'),
  fk('STORE', 'l', 'seller_id', 'SELLER', 'r', 'id', 'zone', 'one'),
  fk('PRODUCT', 't', 0.7, 'STORE', 'b', 0.25, 'zmany', 'one', { via: (g, p, q) => [[p[0], g.above(1)], [q[0], g.above(1)]] }),
  fk('STOCK_RECEIPT', 't', 0.7, 'STORE', 'b', 0.7, 'zmany', 'one'),
  fk('PRODUCT', 'r', 'category_id', 'CATEGORY', 'l', 'id', 'zmany', 'one', { mid: (g) => g.gap(2) - 16 }),
  fk('STOCK_RECEIPT', 'l', 'product_id', 'PRODUCT', 'r', 'id', 'zmany', 'one', { mid: (g) => g.gap(2) + 16 }),
  fk('CATEGORY', 'b', 0.75, 'CATEGORY', 'b', 0.25, 'zmany', 'zone', { via: (g, p, q) => [[p[0], p[1] + 34], [q[0], p[1] + 34]] }),
  fk('CART', 't', 0.5, 'CUSTOMER', 'b', 0.5, 'zone', 'one'),
  fk('CART_ITEM', 'l', 'cart_id', 'CART', 'r', 'id', 'zmany', 'one'),
  fk('CART_ITEM', 'r', 'product_id', 'PRODUCT', 'l', 'id', 'zmany', 'one', { mid: (g) => g.gap(1) + 16 }),
  fk('REVIEW', 'r', 'product_id', 'PRODUCT', 'b', 0.08, 'zmany', 'one', { via: (g, p, q) => [[g.gap(1), p[1]], [g.gap(1), g.above(2)], [q[0], g.above(2)]] }),
  fk('REVIEW', 'l', 'customer_id', 'CUSTOMER', 'l', 'id', 'zmany', 'one', { via: (g, p, q) => [[g.L1, p[1]], [g.L1, q[1]]] }),
  fk('ORDER', 't', 0.25, 'CUSTOMER', 'l', 'head', 'zmany', 'zone', { via: (g, p, q) => [[p[0], g.above(3)], [g.L0, g.above(3)], [g.L0, q[1]]] }),
  fk('REVIEW', 'b', 0.7, 'ORDER', 't', 0.7, 'zmany', 'one'),
  fk('ORDER_ITEM', 't', 0.3, 'PRODUCT', 'b', 0.3, 'zmany', 'zone'),
  fk('ORDER_ITEM', 'b', 0.3, 'SUB_ORDER', 't', 0.3, 'omany', 'one'),
  fk('SUB_ORDER', 'l', 'order_id', 'ORDER', 'r', 'id', 'omany', 'one'),
  fk('SUB_ORDER', 't', 0.75, 'STORE', 'r', 'id', 'zmany', 'one', { via: (g, p, q) => [[p[0], g.above(3)], [g.R, g.above(3)], [g.R, q[1]]] }),
  fk('PAYMENT', 'r', 'order_id', 'ORDER', 'l', 'id', 'zone', 'one'),
  fk('DELIVERY', 'l', 'sub_order_id', 'SUB_ORDER', 'r', 'id', 'zone', 'one'),
];

// ---------------------------------------------------------------- conceptual (Chen)
const entity = (domain, col, row, attrs) => ({ domain, col, row, attrs: attrs.split(';').map((s) => s.trim()) });
const ENTITIES = {
  CUSTOMER: entity('account', 0, 0, 'id; нэр; утас; нууц үг; хот; дүүрэг; хороо; байр, тоот'),
  STOCK_RECEIPT: entity('catalog', 1, 0, 'id; тоо ширхэг; тэмдэглэл; үлдэгдэл; огноо'),
  SELLER: entity('account', 2, 0, 'id; нэр; утас; нууц үг'),
  STORE: entity('catalog', 3, 0, 'id; нэр; тайлбар; утас; төлөв; хүргэлтийн үнэ; лого; хүргэх хугацаа'),

  CART: entity('order', 0, 1, 'id; үүссэн огноо'),
  CART_ITEM: entity('order', 1, 1, 'id; тоо ширхэг'),
  PRODUCT: entity('catalog', 2, 1, 'id; нэр; тайлбар; үнэ; үлдэгдэл; зураг; төлөв'),
  ADMIN: entity('account', 3, 1, 'id; нэвтрэх нэр; нууц үг'),

  REVIEW: entity('catalog', 1, 2, 'id; үнэлгээ (1–5); сэтгэгдэл; огноо'),
  ORDER_ITEM: entity('order', 2, 2, 'id; нэр; тоо; нэгж үнэ'),
  CATEGORY: entity('catalog', 3, 2, 'id; нэр; эрэмбэ'),

  PAYMENT: entity('pay', 0, 3, 'id; арга; дүн; төлөв; огноо; мэдэгдсэн огноо; тэмдэглэл'),
  ORDER: entity('order', 1, 3, 'id; дугаар; утас; хаяг; нийт дүн; огноо; төлбөрийн хэлбэр; төлбөрийн төлөв'),
  SUB_ORDER: entity('order', 2, 3, 'id; барааны дүн; хүргэлтийн төлбөр; төлөв'),
  DELIVERY: entity('pay', 3, 3, 'id; утас; хаяг; хүргэгдсэн огноо'),
};

// a relationship: label, the two ends [object, side, where], the numbers on them, and where its diamond sits
// side l/r: `where` is the distance down the object's box; side t/b: the distance from the left of its cell
const rel = (label, a, b, ca, cb, d, via) => ({ label, a, b, ca, cb, d, via });
const down = (a, b) => (g, p, q) => [p[0], (p[1] + q[1]) / 2];           // half way along an upright line
const at = (col, dx, row, dy) => (g) => [g.x(col) + dx, g.y(row) + dy];  // a fixed place on the grid
const RELATIONS = [
  rel('эзэмшинэ', ['SELLER', 'r', 12], ['STORE', 'l', 12], '1', '1', at(2, 490, 0, 12)),
  rel('баталгаажуулна', ['STORE', 'b', 80], ['ADMIN', 't', 80], 'N', '1', down()),
  rel('хариуцна', ['ADMIN', 'b', 80], ['CATEGORY', 't', 80], '1', 'N', down()),
  rel('дэд ангилал', ['CATEGORY', 't', 170], ['CATEGORY', 't', 320], '1', 'N', at(3, 245, 2, -52),
    (g, p, q) => [[p[0], g.y(2) - 52], [q[0], g.y(2) - 52]]),
  rel('хамаарна', ['PRODUCT', 'r', 23], ['CATEGORY', 'l', 23], 'N', '1', at(2, 530, 1, 172),
    (g, p, q) => [[g.x(2) + 530, p[1]], [g.x(2) + 530, q[1]]]),
  rel('байршуулна', ['STORE', 'l', 34], ['PRODUCT', 't', 280], '1', 'N', at(2, 430, 1, -42),
    (g, p, q) => [[g.x(2) + 580, p[1]], [g.x(2) + 580, g.above(1)], [q[0], g.above(1)]]),
  rel('орлогодно', ['STOCK_RECEIPT', 'r', 34], ['PRODUCT', 't', 100], 'N', '1', at(1, 580, 0, 150),
    (g, p, q) => [[g.x(1) + 580, p[1]], [g.x(1) + 580, g.above(1)], [q[0], g.above(1)]]),
  rel('бүртгэнэ', ['STOCK_RECEIPT', 't', 280], ['STORE', 't', 280], 'N', '1', at(2, 190, 0, -48),
    (g, p, q) => [[p[0], g.above(0)], [q[0], g.above(0)]]),
  rel('гүйцэтгэнэ', ['STORE', 'r', 23], ['SUB_ORDER', 't', 280], '1', 'N', (g) => [g.R, g.y(1) + 23],
    (g, p, q) => [[g.R, p[1]], [g.R, g.above(3)], [q[0], g.above(3)]]),
  rel('эзэмшинэ', ['CUSTOMER', 'b', 80], ['CART', 't', 80], '1', '1', down()),
  rel('агуулна', ['CART', 'r', 12], ['CART_ITEM', 'l', 12], '1', 'N', at(0, 490, 1, 12)),
  rel('багтана', ['CART_ITEM', 'r', 12], ['PRODUCT', 'l', 12], 'N', '1', at(1, 490, 1, 12)),
  rel('үнэлэгдэнэ', ['PRODUCT', 'l', 34], ['REVIEW', 'r', 23], '1', 'N', at(1, 580, 1, 132),
    (g, p, q) => [[g.x(1) + 580, p[1]], [g.x(1) + 580, q[1]]]),
  rel('бичнэ', ['CUSTOMER', 'l', 34], ['REVIEW', 'l', 23], '1', 'N', at(0, 330, 2, 23),
    (g, p, q) => [[g.L1, p[1]], [g.L1, q[1]]]),
  rel('захиална', ['CUSTOMER', 'l', 12], ['ORDER', 't', 45], '1', 'N', at(0, 330, 3, -42),
    (g, p, q) => [[g.L0, p[1]], [g.L0, g.above(3)], [q[0], g.above(3)]]),
  rel('холбогдоно', ['REVIEW', 'b', 80], ['ORDER', 't', 80], 'N', '1', at(1, 80, 2, 170)),
  rel('орно', ['PRODUCT', 'b', 80], ['ORDER_ITEM', 't', 80], '1', 'N', at(2, 80, 1, 250)),
  rel('агуулна', ['SUB_ORDER', 't', 80], ['ORDER_ITEM', 'b', 80], '1', 'N', down()),
  rel('төлөгдөнө', ['PAYMENT', 'r', 23], ['ORDER', 'l', 23], '1', '1', at(0, 490, 3, 23)),
  rel('хуваагдана', ['ORDER', 'r', 23], ['SUB_ORDER', 'l', 23], '1', 'N', at(1, 490, 3, 23)),
  rel('хүргэгдэнэ', ['SUB_ORDER', 'r', 23], ['DELIVERY', 'l', 23], '1', '1', at(2, 490, 3, 23)),
];

export const ER = {
  er: { kind: 'physical', title: 'Focus · өгөгдлийн сангийн физик загвар (crow\'s foot, 15 хүснэгт)', tables: TABLES, links: LINKS },
  'focus-er-chen': { kind: 'chen', title: 'Focus · өгөгдлийн концепцийн загвар (Chen, 15 объект)', entities: ENTITIES, relations: RELATIONS },
};
