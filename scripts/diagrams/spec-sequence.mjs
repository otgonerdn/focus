// Sequence diagrams. seq-*: analysis level (Actor, Boundary, Control, Entity) following each use case's main flow.
// seqb-*: backend level, the real code: view -> service -> Django ORM -> database.
const m = (a, b, t) => ['m', a, b, t];
const r = (a, b, t) => ['r', a, b, t];
const s = (a, t) => ['s', a, t];
const div = (t) => ['div', t];
const alt = (...parts) => ['alt', ...parts];
const opt = (c, items) => ['opt', c, items];
const loop = (c, items) => ['loop', c, items];
const tx = (c, items) => ['critical', c, items];

export const SEQUENCE = {
  'seq-guest': {
    title: 'UC1 Бараа хайж үзэх, UC2 Бүртгүүлэх',
    ps: [['g', 'actor', 'Зочин'], ['cp', 'boundary', 'CatalogScreen'], ['cc', 'control', 'CatalogController'], ['cat', 'entity', 'Category'], ['pr', 'entity', 'Product'],
      ['rp', 'boundary', 'RegisterScreen'], ['rc', 'control', 'RegisterController'], ['cu', 'entity', 'Customer']],
    items: [
      div('UC1 · Бараа хайж үзэх'),
      m('g', 'cp', 'нүүр хуудсыг нээх'), m('cp', 'cc', 'showHome()'), m('cc', 'cat', 'listCategories()'), r('cat', 'cc', 'ангиллууд'), r('cc', 'cp', 'ангилал, бараа'),
      m('g', 'cp', 'үг бичиж хайх'), m('cp', 'cc', 'searchProducts(text)'), m('cc', 'pr', 'filter(ACTIVE, text)'), r('pr', 'cc', 'бараанууд'),
      alt(['олдсон', [r('cc', 'cp', 'барааны жагсаалт')]], ['олдоогүй', [r('cc', 'cp', '«Олдсонгүй»')]]),
      m('g', 'cp', 'бараа сонгох'), m('cp', 'cc', 'showProduct(id)'), r('cc', 'cp', 'дэлгэрэнгүй, үнэлгээ'),
      div('UC2 · Бүртгүүлэх'),
      m('g', 'rp', 'нэр, утас, нууц үг'), m('rp', 'rc', 'register(fullName, phone, password)'),
      alt(['утас буруу эсвэл бүртгэлтэй', [r('rc', 'rp', 'алдааны тайлбар')]],
        ['утга зөв', [m('rc', 'cu', 'create()'), r('cu', 'rc', 'customer'), r('rc', 'rp', 'нэвтрүүлж, нүүр рүү шилжих')]]),
    ],
  },

  'seq-order': {
    title: 'UC3 Сагс, UC4 Бараа захиалах («include» 4a, 4b)',
    ps: [['c', 'actor', 'Хэрэглэгч'], ['kp', 'boundary', 'CartScreen'], ['kc', 'control', 'CartController'], ['cart', 'entity', 'Cart'],
      ['hp', 'boundary', 'CheckoutScreen'], ['hc', 'control', 'CheckoutController'], ['pr', 'entity', 'Product'], ['o', 'entity', 'Order'], ['so', 'entity', 'SubOrder']],
    items: [
      div('UC3 · Сагсанд бараа нэмж, хасах'),
      m('c', 'kp', '«Сагсанд нэмэх»'), m('kp', 'kc', 'addToCart(product, qty)'), m('kc', 'cart', 'add(product, qty)'), r('kc', 'kp', 'шинэчилсэн сагс'),
      opt('тоо өөрчлөх эсвэл хасах', [m('c', 'kp', 'тоог өөрчлөх'), m('kp', 'kc', 'updateQuantity(item, qty)'), m('kc', 'cart', 'setQuantity(item, qty)')]),
      div('UC4 · Бараа захиалах'),
      m('c', 'hp', '«Захиалах»'), m('hp', 'hc', 'showCheckout()'), r('hc', 'hp', 'хаяг, төлбөрийн форм'),
      m('c', 'hp', 'утас, хаяг (4a), төлбөрийн хэлбэр (4b)'), m('hp', 'hc', 'placeOrder()'),
      tx('бүгд хамт биелнэ', [
        loop('сагсны бараа бүр', [m('hc', 'pr', 'takeStock(qty)')]),
        alt(['үлдэгдэл хүрэлцэхгүй', [r('hc', 'hp', 'алдаа, захиалга үүсэхгүй')]],
          ['хүрэлцэнэ', [m('hc', 'o', 'place()'), loop('дэлгүүр бүр', [m('o', 'so', 'create(items, delivery)')]), m('hc', 'cart', 'clear()')]]),
      ]),
      div('UC4b · Төлбөрийн хэлбэрээр үргэлжлэх'),
      alt(['дансаар шилжүүлэх', [r('hc', 'hp', 'банкны данс, дүн'), m('c', 'hp', '«Би шилжүүлсэн»'), m('hp', 'hc', 'reportTransfer(order, note)'), m('hc', 'o', 'reportTransfer()')]],
        ['бэлнээр төлөх', [r('hc', 'hp', 'захиалгын дэлгэрэнгүй [COD]')]]),
    ],
  },

  'seq-cancel': {
    title: 'UC5 Захиалга цуцлах',
    ps: [['c', 'actor', 'Хэрэглэгч'], ['op', 'boundary', 'OrderScreen'], ['cc', 'control', 'CancelOrderController'], ['o', 'entity', 'Order'], ['so', 'entity', 'SubOrder'], ['pr', 'entity', 'Product'], ['pay', 'entity', 'Payment']],
    items: [
      m('c', 'op', 'захиалгаа нээх'), m('op', 'cc', 'showOrder(number)'), m('cc', 'o', 'findOwn(number)'), r('o', 'cc', 'order'), r('cc', 'op', 'дэлгэрэнгүй, «Цуцлах» товч'),
      m('c', 'op', '«Цуцлах», баталгаажуулах'), m('op', 'cc', 'cancelOrder(order)'),
      alt(['PAID, эсвэл COD-ийн дэд захиалга хүлээн авагдсан', [r('cc', 'op', 'цуцлах боломжгүй')]],
        ['цуцлах боломжтой', [
          tx('бүгд хамт биелнэ', [
            loop('захиалгын бараа бүр', [m('cc', 'pr', 'returnStock(qty)')]),
            m('cc', 'o', 'cancel()'), m('o', 'so', 'cancel()'), m('cc', 'pay', 'cancel()'),
          ]),
          r('cc', 'op', '«Цуцлагдсан»'),
        ]]),
    ],
  },

  'seq-receive-rate': {
    title: 'UC6 Хүлээн авсныг баталгаажуулах («include» 6a Бараа үнэлэх)',
    ps: [['c', 'actor', 'Хэрэглэгч'], ['op', 'boundary', 'OrderScreen'], ['rc', 'control', 'ReceiptController'], ['so', 'entity', 'SubOrder'], ['dl', 'entity', 'Delivery'], ['o', 'entity', 'Order'], ['vc', 'control', 'ReviewController'], ['rv', 'entity', 'Review']],
    items: [
      m('c', 'op', '«Хүлээн авлаа»'), m('op', 'rc', 'confirmReceived(subOrder)'),
      alt(['төлбөр хүлээгдэж буй эсвэл цуцлагдсан', [r('rc', 'op', 'боломжгүй')]],
        ['PAID эсвэл COD', [
          m('rc', 'so', 'receive()'), m('rc', 'dl', 'markReceived()'),
          opt('COD, бүх SubOrder дууссан', [m('rc', 'o', 'markPaid()')]),
          r('rc', 'op', 'үнэлгээний форм'),
        ]]),
      opt('UC6a · үнэлгээ бичвэл', [
        m('c', 'op', 'од, сэтгэгдэл'), m('op', 'vc', 'rateProduct(order, product, rating, comment)'),
        m('vc', 'rv', 'create()'), r('vc', 'op', 'үнэлгээ хадгалагдлаа'),
      ]),
    ],
  },

  'seq-seller-shop': {
    title: 'UC7 Дэлгүүр нээж тохируулах, UC8 Бараа нэмж, хасах, засах',
    ps: [['s', 'actor', 'Борлуулагч'], ['sp', 'boundary', 'StoreScreen'], ['sc', 'control', 'ShopController'], ['se', 'entity', 'Seller'], ['st', 'entity', 'Store'],
      ['pf', 'boundary', 'ProductScreen'], ['pc', 'control', 'ProductController'], ['pr', 'entity', 'Product']],
    items: [
      div('UC7 · Дэлгүүр нээж тохируулах'),
      m('s', 'sp', 'нэр, утас, нууц үг, дэлгүүрийн нэр'), m('sp', 'sc', 'registerSeller(name, phone, password, storeName)'),
      m('sc', 'se', 'create()'), m('sc', 'st', 'open()'), r('sc', 'sp', 'самбар, дэлгүүр [PENDING]'),
      m('s', 'sp', 'тайлбар, утас, хүргэлт'), m('sp', 'sc', 'updateSettings(data)'), m('sc', 'st', 'save()'),
      div('UC8 · Бараа нэмж, хасах, засах'),
      m('s', 'pf', 'нэр, ангилал, үнэ, үлдэгдэл, зураг'), m('pf', 'pc', 'addProduct(data)'),
      alt(['утга буруу', [r('pc', 'pf', 'алдааны тайлбар')]], ['утга зөв', [m('pc', 'pr', 'create()'), r('pc', 'pf', 'барааны жагсаалт')]]),
      opt('засах', [m('s', 'pf', 'талбар засах'), m('pf', 'pc', 'editProduct(product, data)'), m('pc', 'pr', 'save()')]),
      opt('хасах', [
        m('s', 'pf', '«Устгах»'), m('pf', 'pc', 'removeProduct(product)'),
        alt(['захиалгад орсон', [m('pc', 'pr', 'hide()')]], ['захиалгад ороогүй', [m('pc', 'pr', 'delete()')]]),
      ]),
    ],
  },

  'seq-seller-price-stock': {
    title: 'UC9 Үнэ шинэчлэх, UC10 Бараа орлого авах',
    ps: [['s', 'actor', 'Борлуулагч'], ['lp', 'boundary', 'ProductScreen'], ['pc', 'control', 'PriceController'], ['sc', 'control', 'StockController'], ['pr', 'entity', 'Product'], ['rc', 'entity', 'StockReceipt']],
    items: [
      div('UC9 · Үнэ шинэчлэх'),
      m('s', 'lp', 'шинэ үнэ бичих'), m('lp', 'pc', 'setPrice(product, price)'),
      alt(['1 ₮-өөс бага эсвэл хэт их', [r('pc', 'lp', 'алдааны мэдэгдэл')]],
        ['зөв үнэ', [m('pc', 'pr', 'setPrice(price)'), r('pc', 'lp', 'шинэ үнэ (шинэ захиалгад)')]]),
      div('UC10 · Бараа орлого авах'),
      m('s', 'lp', 'орсон тоо, тэмдэглэл'), m('lp', 'sc', 'receiveStock(product, qty, note)'),
      alt(['тоо 1–100 000 биш', [r('sc', 'lp', 'алдааны мэдэгдэл')]],
        ['зөв тоо', [tx('бүгд хамт биелнэ', [m('sc', 'pr', 'receiveStock(qty)'), m('sc', 'rc', 'create(qty, stock_after)')]), r('sc', 'lp', 'шинэ үлдэгдэл')]]),
      opt('орлогын түүх үзэх', [m('s', 'lp', '«Орлогын түүх»'), m('lp', 'sc', 'listReceipts()'), m('sc', 'rc', 'filter(store)'), r('sc', 'lp', 'түүх')]),
    ],
  },

  'seq-seller-orders': {
    title: 'UC14 Захиалга харах',
    ps: [['s', 'actor', 'Борлуулагч'], ['op', 'boundary', 'SellerOrderScreen'], ['oc', 'control', 'SellerOrderController'], ['so', 'entity', 'SubOrder'], ['it', 'entity', 'OrderItem'], ['dl', 'entity', 'Delivery']],
    items: [
      m('s', 'op', '«Захиалга» нээх'), m('op', 'oc', 'listOrders(open)'),
      m('oc', 'so', 'filter(store, status IN [PAID, COD])'), r('so', 'oc', 'дэд захиалгууд'),
      loop('дэд захиалга бүр', [m('oc', 'it', 'listItems()'), r('it', 'oc', 'бараа, тоо, үнэ'), m('oc', 'dl', 'getAddress()'), r('dl', 'oc', 'утас, хаяг')]),
      r('oc', 'op', 'жагсаалт: утас, хаяг, бараа, дүн'),
      opt('«Хүлээн авсан» эсвэл «Бүгд» таб', [m('s', 'op', 'таб солих'), m('op', 'oc', 'listOrders(tab)'), r('oc', 'op', 'жагсаалт')]),
    ],
  },

  'seq-confirm-payment': {
    title: 'UC15 Төлбөр баталгаажуулах: мөнгө орсон',
    ps: [['a', 'actor', 'Admin'], ['dp', 'boundary', 'AdminDashboard'], ['pc', 'control', 'PaymentController'], ['pay', 'entity', 'Payment'], ['o', 'entity', 'Order'], ['pr', 'entity', 'Product']],
    items: [
      m('a', 'dp', 'самбар нээх'), m('dp', 'pc', 'listTransfers()'), m('pc', 'pay', 'filter(reported, PENDING)'), r('pay', 'pc', 'мэдэгдсэн шилжүүлгүүд'), r('pc', 'dp', 'жагсаалт: дугаар, дүн, утас'),
      s('a', 'банкны хуулгатай тулгах'),
      opt('мөнгө орсон', [
        m('a', 'dp', '«Баталгаажуулах»'), m('dp', 'pc', 'confirmTransfer(order)'),
        tx('бүгд хамт биелнэ, дахин дуудахад өөрчлөлтгүй', [m('pc', 'o', 'markPaid()'), m('pc', 'pay', 'markPaid()'), m('pc', 'pr', 'incrementSold(qty)')]),
        r('pc', 'dp', 'төлөгдсөн'),
      ]),
    ],
  },

  'seq-uc15b': {
    title: 'UC15 Төлбөр баталгаажуулах: мөнгө ороогүй',
    ps: [['a', 'actor', 'Admin'], ['dp', 'boundary', 'AdminDashboard'], ['pc', 'control', 'PaymentController'], ['pay', 'entity', 'Payment'], ['o', 'entity', 'Order'], ['so', 'entity', 'SubOrder'], ['pr', 'entity', 'Product']],
    items: [
      m('a', 'dp', '«Цуцлах»'), m('dp', 'pc', 'cancelOrder(order)'),
      tx('бүгд хамт биелнэ', [loop('захиалгын бараа бүр', [m('pc', 'pr', 'returnStock(qty)')]), m('pc', 'o', 'cancel()'), m('o', 'so', 'cancel()'), m('pc', 'pay', 'cancel()')]),
      r('pc', 'dp', 'цуцлагдсан'),
    ],
  },

  'seq-admin': {
    title: 'UC13 Статистик, UC11 Дэлгүүр баталгаажуулах, UC12 Ангилал',
    ps: [['a', 'actor', 'Admin'], ['dp', 'boundary', 'AdminDashboard'], ['sc', 'control', 'StatisticsController'], ['o', 'entity', 'Order'], ['ac', 'control', 'StoreApprovalController'], ['st', 'entity', 'Store'],
      ['cp', 'boundary', 'CategoryScreen'], ['cc', 'control', 'CategoryController'], ['cat', 'entity', 'Category']],
    items: [
      div('UC13 · Борлуулалтын статистик харах'),
      m('a', 'dp', 'самбар нээх'), m('dp', 'sc', 'showDashboard()'), m('sc', 'o', 'aggregate(PAID)'), r('o', 'sc', 'нийт дүн, захиалга'), r('sc', 'dp', 'үзүүлэлт, график, дэлгүүрээр'),
      div('UC11 · Дэлгүүр баталгаажуулж, хаах'),
      alt(['баталгаажуулах', [m('a', 'dp', '«Баталгаажуулах»'), m('dp', 'ac', 'approveStore(store)'), m('ac', 'st', 'approve()')]],
        ['хаах', [m('a', 'dp', '«Хаах», зөвшөөрөх'), m('dp', 'ac', 'closeStore(store)'), m('ac', 'st', 'close()')]]),
      r('ac', 'dp', 'дэлгүүрийн шинэ төлөв'),
      div('UC12 · Ангилал нэмж, засах'),
      m('a', 'cp', 'нэр, эцэг ангилал, эрэмбэ'), m('cp', 'cc', 'saveCategory(name, parent, sort)'),
      alt(['нэр хоосон, 3 дахь түвшин, бараатай эцэг', [r('cc', 'cp', 'алдааны мэдэгдэл')]],
        ['дүрэмд нийцсэн', [m('cc', 'cat', 'save()'), r('cc', 'cp', 'ангиллын мод')]]),
    ],
  },

  // ---------------------------------------------------------------- backend (Django + ORM)
  'seqb-order': {
    title: 'Backend: POST /checkout/ (UC4)',
    ps: [['br', 'boundary', 'Browser'], ['v', 'control', 'views_shop.checkout'], ['cs', 'service', 'CartService'], ['sv', 'service', 'services.place_order'],
      ['pm', 'entity', 'Product.objects'], ['om', 'entity', 'Order.objects'], ['lm', 'entity', 'SubOrder, OrderItem, Delivery'], ['db', 'database', 'SQLite']],
    items: [
      m('br', 'v', 'POST /checkout/ (session cookie, CSRF)'), s('v', '@customer_required, CheckoutForm.is_valid()'),
      m('v', 'cs', 'groups()'), m('cs', 'db', 'SELECT Cart, CartItem, Product'), r('cs', 'v', 'дэлгүүрээр бүлэглэсэн сагс'),
      m('v', 'sv', 'place_order(customer, wanted, phone, address, …)'),
      tx('transaction.atomic()', [
        m('sv', 'pm', 'select_for_update().filter(pk__in=…)'), m('pm', 'db', 'SELECT'),
        alt(['үлдэгдэл хүрэлцэхгүй', [r('sv', 'v', 'ServiceError (rollback)')]],
          ['хүрэлцэнэ', [
            m('sv', 'om', 'create(customer, phone, address, …)'), m('om', 'db', 'INSERT order'),
            loop('дэлгүүр бүр', [
              m('sv', 'lm', 'create(sub_order, delivery, items)'), m('lm', 'db', 'INSERT'),
              m('sv', 'pm', 'save(update_fields=[stock])'), m('pm', 'db', 'UPDATE product'),
            ]),
            s('sv', 'Payment.objects.create(order, method, amount)'),
            r('sv', 'v', 'order'),
          ]]),
      ]),
      s('v', 'хаягийг Customer-д хадгалах, cart.clear()'),
      alt(['COD', [r('v', 'br', '302 → /orders/<дугаар>/')]], ['TRANSFER', [r('v', 'br', '302 → /pay/<дугаар>/')]]),
    ],
  },

  'seqb-payment': {
    title: 'Backend: шилжүүлгийг мэдэгдэх ба баталгаажуулах (UC4, UC15)',
    ps: [['br', 'boundary', 'Browser'], ['v1', 'control', 'views_shop.pay_report'], ['v2', 'control', 'views_manage.confirm_transfer_view'], ['sv', 'service', 'services'],
      ['om', 'entity', 'Order, Payment (ORM)'], ['lm', 'entity', 'Product, Income (ORM)'], ['db', 'database', 'SQLite']],
    items: [
      div('Хэрэглэгч: «Би шилжүүлсэн»'),
      m('br', 'v1', 'POST /pay/<дугаар>/report/'), m('v1', 'sv', 'report_transfer(order, note)'),
      tx('transaction.atomic()', [m('sv', 'om', 'select_for_update().get(pk)'), m('sv', 'om', 'payment.save(reported_at, payer_note)'), m('om', 'db', 'UPDATE payment')]),
      r('v1', 'br', '302 → /pay/<дугаар>/'),
      div('Admin: «Баталгаажуулах»'),
      m('br', 'v2', 'POST /manage/orders/<id>/confirm/'), s('v2', '@staff_required'), m('v2', 'sv', 'confirm_transfer(order)'),
      tx('mark_paid: transaction.atomic()', [
        m('sv', 'om', 'select_for_update().get(pk)'),
        opt('төлөв PAID биш', [m('sv', 'om', 'order, payment = PAID'), m('om', 'db', 'UPDATE order, payment'),
          m('sv', 'lm', '_book_sale(sub_order)'), m('lm', 'db', 'UPDATE product.sold, INSERT income')]),
      ]),
      r('v2', 'br', '302 → /manage/'),
    ],
  },

  'seqb-cancel': {
    title: 'Backend: захиалга цуцлах (UC5, UC15)',
    ps: [['br', 'boundary', 'Browser'], ['v', 'control', 'order_cancel / cancel_order_view'], ['sv', 'service', 'services.cancel_unpaid'], ['om', 'entity', 'Order, Payment, SubOrder (ORM)'], ['pm', 'entity', 'Product.objects'], ['db', 'database', 'SQLite']],
    items: [
      m('br', 'v', 'POST …/cancel/ (session, CSRF)'), s('v', '@customer_required эсвэл @staff_required'), m('v', 'sv', 'cancel_unpaid(order)'),
      tx('transaction.atomic()', [
        m('sv', 'om', 'select_for_update().get(pk)'), m('om', 'db', 'SELECT order'),
        alt(['PAID, эсвэл дэд захиалга нь хүлээн авагдсан COD', [r('sv', 'v', 'ServiceError')]],
          ['цуцлах боломжтой', [
            loop('захиалгын бараа бүр', [m('sv', 'pm', 'update(stock = F(stock) + qty)'), m('pm', 'db', 'UPDATE product')]),
            m('sv', 'om', 'order = FAILED, payment = FAILED, sub_orders = CANCELLED'), m('om', 'db', 'UPDATE'),
            r('sv', 'v', 'order'),
          ]]),
      ]),
      r('v', 'br', '302 → захиалга эсвэл самбар, мэдэгдэлтэй'),
    ],
  },

  'seqb-receive': {
    title: 'Backend: хүлээн авах ба үнэлэх (UC6, UC6a)',
    ps: [['br', 'boundary', 'Browser'], ['v1', 'control', 'views_shop.confirm_received'], ['v2', 'control', 'views_shop.review_create'], ['sv', 'service', 'services'],
      ['om', 'entity', 'SubOrder, Delivery, Order (ORM)'], ['rm', 'entity', 'Review.objects'], ['db', 'database', 'SQLite']],
    items: [
      m('br', 'v1', 'POST /orders/<дугаар>/received/<sub_id>/'), m('v1', 'sv', 'receivable(sub)'), r('sv', 'v1', 'True'),
      m('v1', 'sv', 'receive_sub_order(sub)'),
      tx('transaction.atomic()', [
        m('sv', 'om', 'sub.status = COMPLETED, delivery.delivered_at'), m('om', 'db', 'UPDATE sub_order, delivery'),
        opt('COD бөгөөд бүх SubOrder дууссан', [m('sv', 'om', 'order, payment = PAID'), m('om', 'db', 'UPDATE order, payment')]),
      ]),
      r('v1', 'br', '302 → /orders/<дугаар>/#review'),
      m('br', 'v2', 'POST /orders/<дугаар>/review/'), m('v2', 'sv', 'submit_review(customer, order, product, rating, comment)'),
      m('sv', 'rm', 'create(…)'), m('rm', 'db', 'INSERT review'), r('v2', 'br', '302 → /orders/<дугаар>/'),
    ],
  },
};

// One diagram per use case: a spec that covers several (marked by 'div' rows) is cut there, and each
// part keeps only the lifelines it uses. The combined entries are dropped.
const used = (items, out = new Set()) => {
  for (const it of items) {
    if (it[0] === 'm' || it[0] === 'r') { out.add(it[1]); out.add(it[2]); }
    else if (it[0] === 's') out.add(it[1]);
    else if (it[0] === 'alt') it.slice(1).forEach(([, sub]) => used(sub, out));
    else if (it[0] !== 'div') used(it[2], out);
  }
  return out;
};
const RANK = { actor: 0, boundary: 1, control: 2, entity: 3 };   // left to right, the usual order
for (const [name, spec] of Object.entries(SEQUENCE)) {
  if (name.startsWith('seqb-') || !spec.items.some((it) => it[0] === 'div')) continue;
  const parts = [];
  for (const it of spec.items) {
    if (it[0] === 'div') parts.push({ title: it[1], items: [] }); else parts[parts.length - 1].items.push(it);
  }
  for (const { title, items } of parts) {
    const no = title.match(/UC(\d+b?)/)[1], who = used(items);
    SEQUENCE[`seq-uc${no.replace(/^(\d)(?!\d)/, '0$1')}`] = { title: title.replace(' · ', ' '), ps: spec.ps.filter(([id]) => who.has(id)).sort((x, y) => RANK[x[1]] - RANK[y[1]]), items };
  }
  delete SEQUENCE[name];
}
