// Swimlane specs: one per activity diagram. lane/col/sub place a node; edges route themselves.
const A = { id: 'admin', name: 'Admin', color: 'admin' };
const SEL = { id: 'seller', name: 'Борлуулагч', color: 'seller' };
const G = { id: 'guest', name: 'Зочин', color: 'guest' };
const C = { id: 'cust', name: 'Хэрэглэгч', color: 'customer' };
const SYS = { id: 'sys', name: 'Систем', color: 'system' };
const n = (id, lane, col, kind, text, extra = {}) => ({ id, lane, col, kind, text, ...extra });
const step = (id, lane, col, text, uc, extra) => n(id, lane, col, 'step', text, { uc, ...extra });
const e = (from, to, label, extra = {}) => ({ from, to, label, ...extra });

export const SPECS = {
  'activity-overall': {
    title: 'Focus · Ерөнхий activity диаграм (13 use case)', colW: 190, nodeW: 150, decW: 170, fs: 12, xmGap: 14,
    lanes: [A, SEL, G, C],
    nodes: [
      n('start', 'seller', 0, 'start', 'Эхлэх'),
      step('aCat', 'admin', 1, 'Ангилал нэмж, засах', 'UC12'),
      step('sOpen', 'seller', 1, 'Дэлгүүр нээж тохируулах', 'UC7'),
      step('aShop', 'admin', 2, 'Дэлгүүр баталгаажуулж, хаах', 'UC11'),
      step('sGoods', 'seller', 2, 'Бараа нэмж, хасах, засах', 'UC8'),
      n('aOk', 'admin', 3, 'decision', 'Баталгаажсан уу?'),
      n('endClosed', 'admin', 3, 'end-warn', 'Дэлгүүр хаагдсан', { sub: 1 }),
      step('sPrice', 'seller', 3, 'Үнэ шинэчлэх', 'UC9'),
      step('sStock', 'seller', 4, 'Бараа орлого авах', 'UC10'),
      step('gBrowse', 'guest', 5, 'Бараа хайж үзэх', 'UC1'),
      step('gReg', 'guest', 6, 'Бүртгүүлэх', 'UC2'),
      step('cCart', 'cust', 7, 'Сагсанд бараа нэмж, хасах', 'UC3'),
      step('cOrder', 'cust', 8, 'Бараа захиалах', 'UC4'),
      step('cAddr', 'cust', 9, 'Хаяг оруулах', 'UC4a'),
      step('cPay', 'cust', 10, 'Төлбөр сонгох', 'UC4b'),
      n('cQ', 'cust', 11, 'decision', 'Цуцлах уу?'),
      step('cCancel', 'cust', 12, 'Захиалга цуцлах', 'UC5'),
      n('endCancel', 'cust', 13, 'end-warn', 'Захиалга цуцлагдсан'),
      step('cRecv', 'cust', 12, 'Хүлээн авсныг баталгаажуулах', 'UC6', { sub: 1 }),
      step('cRate', 'cust', 13, 'Бараа үнэлэх', 'UC6a', { sub: 1 }),
      step('aStat', 'admin', 14, 'Борлуулалтын статистик харах', 'UC13'),
      n('endOk', 'admin', 15, 'end', 'Дуусах'),
    ],
    edges: [
      e('start', 'aCat'), e('start', 'sOpen'), e('sOpen', 'aShop'), e('sOpen', 'sGoods'), e('aCat', 'sGoods'),
      e('aShop', 'aOk'), e('aOk', 'endClosed', 'Үгүй'), e('aOk', 'gBrowse', 'Тийм'),
      e('sGoods', 'sPrice'), e('sPrice', 'sStock'), e('sStock', 'gBrowse', 'Бараа сайтад гарна', { dash: true, lseg: 2 }),
      e('gBrowse', 'gReg'), e('gReg', 'cCart'), e('cCart', 'cOrder'), e('cOrder', 'cAddr'), e('cAddr', 'cPay'), e('cPay', 'cQ'),
      e('cQ', 'cCancel', 'Тийм'), e('cCancel', 'endCancel'), e('cQ', 'cRecv', 'Үгүй', { out: 'b', in: 'l', lseg: 1 }),
      e('cRecv', 'cRate'), e('cRate', 'aStat'), e('aStat', 'endOk'),
    ],
  },

  'activity-guest': {
    title: 'Зочин · UC1 Бараа хайж үзэх, UC2 Бүртгүүлэх',
    lanes: [G, SYS],
    nodes: [
      n('start', 'guest', 0, 'start', 'Эхлэх'),
      step('gOpen', 'guest', 1, 'Нүүр хуудас нээх', 'UC1'),
      step('gFind', 'guest', 2, 'Хайх, ангилал, үнэ, дэлгүүрээр шүүх', 'UC1'),
      step('sList', 'sys', 3, 'Тохирох барааны жагсаалт харуулах'),
      step('gPick', 'guest', 4, 'Бараа сонгож дэлгэрэнгүй үзэх', 'UC1'),
      step('sCard', 'sys', 5, 'Зураг, үнэ, дэлгүүр, үнэлгээ харуулах'),
      n('gWant', 'guest', 6, 'decision', 'Захиалах уу?'),
      n('endView', 'guest', 7, 'end', 'Дуусах'),
      step('gForm', 'guest', 6, 'Бүртгэлийн мэдээлэл оруулах', 'UC2', { sub: 1 }),
      n('sValid', 'sys', 7, 'decision', 'Мэдээлэл зөв үү?'),
      n('sErr', 'sys', 7, 'err', 'Алдаа харуулах', { sub: 1 }),
      step('sCreate', 'sys', 8, 'Хэрэглэгч үүсгэж нэвтрүүлэх'),
      n('endReg', 'sys', 9, 'end', 'Дуусах'),
    ],
    edges: [
      e('start', 'gOpen'), e('gOpen', 'gFind'), e('gFind', 'sList'), e('sList', 'gPick'), e('gPick', 'sCard'), e('sCard', 'gWant'),
      e('gWant', 'endView', 'Үгүй'), e('gWant', 'gForm', 'Тийм'), e('gForm', 'sValid', null, { in: 't' }),
      e('sValid', 'sErr', 'Үгүй'), e('sErr', 'gForm', null, { out: 'l' }), e('sValid', 'sCreate', 'Тийм'), e('sCreate', 'endReg'),
    ],
  },

  'activity-customer-order': {
    title: 'Хэрэглэгч · UC3 Сагс, UC4 Бараа захиалах (UC4a Хаяг, UC4b Төлбөр)',
    lanes: [C, SYS],
    nodes: [
      n('start', 'cust', 0, 'start', 'Эхлэх'),
      step('cAdd', 'cust', 1, 'Сагсанд бараа нэмж, хасах', 'UC3'),
      step('sCart', 'sys', 2, 'Сагсыг дэлгүүрээр бүлэглэж, нийт дүн бодох'),
      step('cOrder', 'cust', 3, 'Бараа захиалах', 'UC4'),
      step('cAddr', 'cust', 4, 'Хаяг оруулах', 'UC4a'),
      step('cPay', 'cust', 5, 'Төлбөр сонгох', 'UC4b'),
      n('sStock', 'sys', 6, 'decision', 'Үлдэгдэл хүрэлцэх үү?'),
      n('sErr', 'sys', 6, 'err', 'Алдаа харуулах', { sub: 1 }),
      step('sPlace', 'sys', 7, 'Захиалга үүсгэж, үлдэгдэл хасах'),
      n('end', 'sys', 8, 'end', 'Захиалга үүссэн'),
    ],
    edges: [
      e('start', 'cAdd'), e('cAdd', 'sCart'), e('sCart', 'cOrder'), e('cOrder', 'cAddr'), e('cAddr', 'cPay'), e('cPay', 'sStock', null, { in: 't' }),
      e('sStock', 'sPlace', 'Тийм'), e('sStock', 'sErr', 'Үгүй'), e('sErr', 'cAdd', null, { out: 'l' }), e('sPlace', 'end'),
    ],
  },

  'activity-customer-receive': {
    title: 'Хэрэглэгч · UC5 Захиалга цуцлах, UC6 Хүлээн авах (UC6a Бараа үнэлэх)',
    lanes: [C, SYS],
    nodes: [
      n('start', 'cust', 0, 'start', 'Захиалга үүссэн'),
      n('cWait', 'cust', 1, 'decision', 'Цуцлах уу?'),
      step('cCancel', 'cust', 2, 'Захиалга цуцлах', 'UC5'),
      n('sCan', 'sys', 3, 'decision', 'Төлөгдөөгүй, баглаагүй юу?'),
      step('sRel', 'sys', 4, 'Үлдэгдэл буцааж, захиалгыг цуцлах'),
      n('endCancel', 'sys', 5, 'end-warn', 'Захиалга цуцлагдсан'),
      n('sRefuse', 'sys', 3, 'err', 'Цуцлах боломжгүй гэж мэдэгдэх', { sub: 1 }),
      step('cRecv', 'cust', 6, 'Хүлээн авсныг баталгаажуулах', 'UC6', { sub: 1 }),
      step('sDone', 'sys', 7, 'Захиалгыг хүлээн авсан болгох', null, { sub: 1 }),
      step('cRate', 'cust', 8, 'Бараа үнэлэх', 'UC6a', { sub: 1 }),
      step('sSave', 'sys', 9, 'Үнэлгээг барааны хуудсанд хадгалах', null, { sub: 1 }),
      n('end', 'sys', 10, 'end', 'Дуусах', { sub: 1 }),
    ],
    edges: [
      e('start', 'cWait'), e('cWait', 'cCancel', 'Тийм'), e('cWait', 'cRecv', 'Үгүй', { out: 'b', in: 'l', lseg: 1 }),
      e('cCancel', 'sCan'), e('sCan', 'sRel', 'Тийм'), e('sRel', 'endCancel'), e('sCan', 'sRefuse', 'Үгүй'),
      e('sRefuse', 'cRecv'), e('cRecv', 'sDone'), e('sDone', 'cRate'), e('cRate', 'sSave'), e('sSave', 'end'),
    ],
  },

  'activity-seller': {
    title: 'Борлуулагч · UC7 Дэлгүүр, UC8 Бараа, UC9 Үнэ, UC10 Орлого',
    lanes: [SEL, SYS],
    nodes: [
      n('start', 'seller', 0, 'start', 'Эхлэх'),
      step('bOpen', 'seller', 1, 'Дэлгүүр нээж тохируулах', 'UC7'),
      step('sPend', 'sys', 2, 'Дэлгүүрийг «хүлээгдэж буй» төлөвт хадгалах'),
      step('bGoods', 'seller', 3, 'Бараа нэмж, хасах, засах', 'UC8'),
      step('sSaveGoods', 'sys', 4, 'Барааг хадгалах'),
      step('bPrice', 'seller', 5, 'Үнэ шинэчлэх', 'UC9'),
      n('sPriceOk', 'sys', 6, 'decision', 'Үнэ зөв үү?'),
      n('sPriceErr', 'sys', 6, 'err', 'Алдаа харуулах', { sub: 1 }),
      step('sSavePrice', 'sys', 7, 'Шинэ үнийг хадгалах'),
      step('bStock', 'seller', 8, 'Бараа орлого авах', 'UC10'),
      n('sQty', 'sys', 9, 'decision', 'Тоо хэмжээ зөв үү?'),
      n('sQtyErr', 'sys', 9, 'err', 'Алдаа харуулах', { sub: 1 }),
      step('sAdd', 'sys', 10, 'Үлдэгдэл нэмж, орлогын түүх бичих'),
      n('sOk', 'sys', 11, 'decision', 'Admin баталгаажуулсан уу? (UC11)'),
      n('endWait', 'sys', 11, 'end-warn', 'Баталгаажаагүй', { sub: 1 }),
      step('sShow', 'sys', 12, 'Дэлгүүр, бараа сайтад харагдана'),
      n('end', 'sys', 13, 'end', 'Дуусах'),
    ],
    edges: [
      e('start', 'bOpen'), e('bOpen', 'sPend'), e('sPend', 'bGoods'), e('bGoods', 'sSaveGoods'), e('sSaveGoods', 'bPrice'), e('bPrice', 'sPriceOk', null, { in: 't' }),
      e('sPriceOk', 'sPriceErr', 'Үгүй'), e('sPriceErr', 'bPrice', null, { out: 'l' }), e('sPriceOk', 'sSavePrice', 'Тийм'),
      e('sSavePrice', 'bStock'), e('bStock', 'sQty', null, { in: 't' }), e('sQty', 'sQtyErr', 'Үгүй'), e('sQtyErr', 'bStock', null, { out: 'l' }),
      e('sQty', 'sAdd', 'Тийм'), e('sAdd', 'sOk'), e('sOk', 'endWait', 'Үгүй'), e('sOk', 'sShow', 'Тийм'), e('sShow', 'end'),
    ],
  },

  'activity-admin': {
    title: 'Admin · UC11 Дэлгүүр, UC12 Ангилал, UC13 Статистик',
    lanes: [A, SYS],
    nodes: [
      n('start', 'admin', 0, 'start', 'Эхлэх'),
      step('aLogin', 'admin', 1, 'Админ хуудсаар нэвтрэх'),
      n('sAuth', 'sys', 2, 'decision', 'Админ эрхтэй юу?'),
      n('sDeny', 'sys', 2, 'err', 'Нэвтрэх хуудас руу буцаах', { sub: 1 }),
      step('sBoard', 'sys', 3, 'Самбар харуулах: дэлгүүр, үзүүлэлт, график'),
      n('aWhat', 'admin', 4, 'decision', 'Юу хийх вэ?'),
      step('aShop', 'admin', 5, 'Дэлгүүр баталгаажуулж, хаах', 'UC11'),
      step('aCat', 'admin', 5, 'Ангилал нэмж, засах', 'UC12', { sub: 1 }),
      step('aStat', 'admin', 5, 'Борлуулалтын статистик харах', 'UC13', { sub: 2 }),
      step('sStatus', 'sys', 6, 'Дэлгүүрийн төлвийг хадгалах'),
      step('sCatSave', 'sys', 7, 'Ангиллыг хадгалж, жагсаалтыг шинэчлэх', null, { sub: 1 }),
      n('end', 'admin', 6, 'end', 'Дуусах', { sub: 2 }),
    ],
    edges: [
      e('start', 'aLogin'), e('aLogin', 'sAuth', null, { in: 't' }), e('sAuth', 'sDeny', 'Үгүй'), e('sDeny', 'aLogin', null, { out: 'l' }), e('sAuth', 'sBoard', 'Тийм'),
      e('sBoard', 'aWhat'), e('aWhat', 'aShop', 'Дэлгүүр'), e('aWhat', 'aCat', 'Ангилал', { out: 'b', in: 'l', lseg: 1 }), e('aWhat', 'aStat', 'Статистик', { out: 'b', in: 'l', lseg: 1 }),
      e('aShop', 'sStatus'), e('aCat', 'sCatSave'), e('sStatus', 'sBoard', null, { out: 't' }), e('sCatSave', 'sBoard', null, { out: 't' }), e('aStat', 'end'),
    ],
  },
};
