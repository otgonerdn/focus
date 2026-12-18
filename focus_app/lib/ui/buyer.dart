/// Хэрэглэгчийн дэлгэцүүд: сагс (UC3), захиалах (UC4), цуцлах (UC5), хүлээн авах (UC6), үнэлэх (6a).
library;

import 'package:flutter/material.dart';

import '../data/core.dart';
import '../data/services.dart';
import 'guest.dart';
import 'widgets.dart';

Widget _needLogin(BuildContext context, String text) =>
    Empty(text, icon: 'user', action: Btn('Нэвтрэх', () => open(context, const AuthPage())));

// ---------------------------------------------------------------- сагс

class CartPage extends StatelessWidget {
  const CartPage({super.key});

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final id = app.me?.customerId;
    if (id == null) return ShopFrame(active: 'cart', children: [heading('Сагс'), _needLogin(context, 'Сагсаа харахын тулд нэвтэрнэ үү.')]);
    return ShopFrame(active: 'cart', children: [
      Load<List<ShopGroup>>(
        future: app.services.cart(id),
        builder: (context, groups) {
          if (groups.isEmpty) {
            return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              heading('Сагс'),
              Empty('Сагс хоосон байна.', icon: 'shopping-bag', action: Btn('Бараа үзэх', () => open(context, const CatalogPage()))),
            ]);
          }
          final count = groups.fold<int>(0, (n, g) => n + g.lines.fold<int>(0, (m, l) => m + (l['quantity'] as int)));
          final goods = groups.fold<int>(0, (s, g) => s + g.goods);
          final fees = groups.fold<int>(0, (s, g) => s + g.deliveryFee);
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            heading('Сагс', sub: '$count бараа'),
            Panel(
              color: tint,
              border: tint,
              radius: 16,
              pad: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
              child: Row(children: [const Ic('layers', size: 16, color: brand), gap(8), t('${groups.length} дэлгүүр · 1 захиалга', 13, bold, brand)]),
            ),
            for (final g in groups)
              Panel(
                pad: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Row(children: [
                    const Ic('store', size: 14, color: brand),
                    gap(6),
                    Expanded(child: t(g.storeName, 12, bold)),
                    Chip2('Хүргэлт: ${money(g.deliveryFee)}', color: muted, size: 10),
                  ]),
                  for (final l in g.lines) _CartLine(id, l),
                ]),
              ),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                t('Нийт дүн', 13, bold),
                gap(8),
                pair('Барааны үнэ', money(goods)),
                pair('Хүргэлт (дэлгүүр бүрээр)', money(fees)),
                divider,
                pair('Төлөх дүн', money(goods + fees), strong: true),
                gap(12),
                Btn('Захиалах', () => open(context, const CheckoutPage()), wide: true),
              ]),
            ),
          ]);
        },
      ),
    ]);
  }
}

class _CartLine extends StatelessWidget {
  const _CartLine(this.customerId, this.l);
  final int customerId;
  final Rec l;

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    final q = l['quantity'] as int;
    final pid = l['product_id'] as int;
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Row(children: [
        Picture(l['image_url'] as String, size: 52),
        gap(10),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            t(l['name'] as String, 13, FontWeight.w500, ink, 2),
            t(money(l['price'] as int), 12, bold, brand),
          ]),
        ),
        gap(6),
        Stepper2(q,
            onMinus: q > 1 ? () => attempt(context, () => s.setQuantity(customerId, pid, q - 1)) : null,
            onPlus: q < (l['stock'] as int) ? () => attempt(context, () => s.setQuantity(customerId, pid, q + 1)) : null),
        IcButton('x', 'Сагснаас хасах', () => attempt(context, () => s.setQuantity(customerId, pid, 0)), size: 15, color: muted, box: 32),
      ]),
    );
  }
}

// ---------------------------------------------------------------- захиалах

/// Дээд талын гурван алхам: Сагс, Хаяг төлбөр, Баталгаажилт.
class _Stage extends StatelessWidget {
  const _Stage();

  Widget _dot(Widget child, Color color, String label, bool on) => Row(mainAxisSize: MainAxisSize.min, children: [
        CircleAvatar(radius: 12, backgroundColor: color, child: child),
        const SizedBox(width: 6),
        t(label, 11, on ? bold : FontWeight.w500, on ? ink : muted),
      ]);

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
          _dot(const Ic('check', size: 13, color: Colors.white), green, 'Сагс', false),
          _dot(t('2', 11, bold, Colors.white), brand, 'Хаяг, төлбөр', true),
          _dot(t('3', 11, bold, muted), line, 'Баталгаажилт', false),
        ]),
      );
}

const _provinces = [
  'Улаанбаатар', 'Архангай', 'Баян-Өлгий', 'Баянхонгор', 'Булган', 'Говь-Алтай', 'Говьсүмбэр', 'Дархан-Уул', 'Дорноговь', 'Дорнод',
  'Дундговь', 'Завхан', 'Орхон', 'Өвөрхангай', 'Өмнөговь', 'Сүхбаатар аймаг', 'Сэлэнгэ', 'Төв', 'Увс', 'Ховд', 'Хөвсгөл', 'Хэнтий',
];
const _districts = ['Багануур', 'Багахангай', 'Баянгол', 'Баянзүрх', 'Налайх', 'Сонгинохайрхан', 'Сүхбаатар', 'Хан-Уул', 'Чингэлтэй'];

/// UC4: бараа захиалах. 4a хаяг оруулах, 4b төлбөр сонгох.
class CheckoutPage extends StatefulWidget {
  const CheckoutPage({super.key});
  @override
  State<CheckoutPage> createState() => _CheckoutPageState();
}

class _CheckoutPageState extends State<CheckoutPage> {
  final phone = TextEditingController(), sum = TextEditingController(), khoroo = TextEditingController(), detail = TextEditingController(), note = TextEditingController();
  String province = _provinces.first;
  String? district;
  String method = 'transfer';
  bool loaded = false, busy = false, ready = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (loaded) return;
    loaded = true;
    final app = Scope.of(context);
    app.services.customer(app.me!.customerId!).then((c) {
      phone.text = c['phone'] as String;
      final parts = (c['address'] as String).split(' · ');
      if (parts.length == 4 && _provinces.contains(parts[0])) {
        province = parts[0];
        if (_districts.contains(parts[1])) district = parts[1];
        sum.text = parts[1];
        khoroo.text = parts[2];
        detail.text = parts[3];
      }
      if (mounted) setState(() => ready = true);
    });
  }

  String get address {
    final second = province == _provinces.first ? (district ?? '') : sum.text.trim();
    final parts = [province, second, khoroo.text.trim(), detail.text.trim()];
    return parts.any((p) => p.isEmpty) ? '' : parts.join(' · ');
  }

  Future<void> order() async {
    final app = Scope.of(context);
    final nav = Navigator.of(context);
    setState(() => busy = true);
    int? orderId;
    final ok = await attempt(context, () async {
      orderId = await app.services.placeOrder(app.me!.customerId!, phone: phone.text, address: address, note: note.text, method: method);
    });
    if (!mounted) return;
    setState(() => busy = false);
    if (ok) {
      nav.pushReplacement(MaterialPageRoute(builder: (_) => method == 'transfer' ? PayPage(orderId!) : OrderPage(orderId!)));
    }
  }

  Widget _number(String n, String label) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Row(children: [CircleAvatar(radius: 10, backgroundColor: brand, child: t(n, 10, bold, Colors.white)), gap(8), t(label, 12, bold, const Color(0xFF475569))]),
      );

  Widget _method(String key, String label, String about) => Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Semantics(
          container: true,
          button: true,
          selected: method == key,
          label: label,
          excludeSemantics: true,
          child: InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: () => setState(() => method = key),
            child: Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: method == key ? const Color(0xFFF3F8FF) : null,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: method == key ? brand : line),
              ),
              child: Row(children: [
                Container(width: 16, height: 16, decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(width: method == key ? 5 : 1.5, color: method == key ? brand : faint))),
                gap(10),
                Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(label, 13, bold), t(about, 11, FontWeight.w400, muted)])),
              ]),
            ),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    return ShopFrame(active: 'cart', children: [
      const _Stage(),
      Load<List<ShopGroup>>(
        future: app.services.cart(app.me!.customerId!),
        builder: (context, groups) {
          final goods = groups.fold<int>(0, (s, g) => s + g.goods);
          final fees = groups.fold<int>(0, (s, g) => s + g.deliveryFee);
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                t('Захиалгын дүн', 13, bold),
                for (final g in groups)
                  for (final l in g.lines)
                    Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: Row(children: [
                        Picture(l['image_url'] as String, size: 44),
                        gap(10),
                        Expanded(
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            t(l['name'] as String, 13, FontWeight.w500, ink, 2),
                            t('${g.storeName} · × ${l['quantity']}', 11, FontWeight.w400, muted),
                          ]),
                        ),
                        gap(8),
                        t(money((l['price'] as int) * (l['quantity'] as int)), 13, bold),
                      ]),
                    ),
                divider,
                pair('Барааны үнэ', money(goods)),
                pair('Хүргэлт (дэлгүүр бүрээр)', money(fees)),
                pair('Төлөх дүн', money(goods + fees), strong: true),
              ]),
            ),
            heading('Бараа захиалах', sub: 'Хүргэлтийн мэдээллээ шалгаж, төлбөрийн хэлбэрээ сонгоно уу'),
            Panel(color: tint, border: tint, radius: 16, pad: const EdgeInsets.symmetric(horizontal: 14, vertical: 10), child: t('${app.me!.name} · ${app.me!.phone}', 12, semi, brand)),
            if (ready)
              Panel(
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  _number('1', 'Хаяг оруулах'),
                  Field(phone, 'Холбоо барих утас'),
                  Pick<String>(label: 'Аймаг, хот', value: province, items: [for (final p in _provinces) (p, p)], onChanged: (v) => setState(() => province = v!)),
                  if (province == _provinces.first)
                    Pick<String>(label: 'Дүүрэг', value: district, hint: 'Дүүрэг сонгоно уу', items: [for (final d in _districts) (d, d)], onChanged: (v) => district = v)
                  else
                    Field(sum, 'Сум'),
                  Field(khoroo, 'Хороо / баг', hint: '1-р хороо'),
                  Field(detail, 'Байр, орц, тоот, дэлгэрэнгүй хаяг', hint: '24-р байр, 3-р орц, 45 тоот'),
                  Field(note, 'Нэмэлт тайлбар (заавал биш)'),
                ]),
              ),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                _number('2', 'Төлбөр сонгох'),
                _method('transfer', 'Дансаар шилжүүлэх', 'Платформын дансанд нэг удаа шилжүүлнэ.'),
                _method('cod', 'Хүргэлтээр бэлнээр', 'Бараагаа хүлээн авахдаа хүргэгчид бэлнээр төлнө.'),
              ]),
            ),
            Btn('Захиалга баталгаажуулах · ${money(goods + fees)}', busy || groups.isEmpty ? null : order, icon: 'check', wide: true),
          ]);
        },
      ),
    ]);
  }
}

// ---------------------------------------------------------------- дансаар шилжүүлэх

Future<void> _cancel(BuildContext context, int orderId) async {
  final s = Scope.of(context).services;
  if (await confirm(context, 'Захиалгаа цуцлах уу?', 'Цуцлах') && context.mounted) {
    await attempt(context, () => s.cancelOrder(orderId), done: 'Захиалга цуцлагдлаа.');
  }
}

class PayPage extends StatelessWidget {
  const PayPage(this.id, {super.key});
  final int id;

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return ShopFrame(active: 'orders', children: [
      const _Stage(),
      Load<(Rec, Rec)>(
        future: () async {
          return (await s.order(id), await s.settings());
        }(),
        builder: (context, data) {
          final (o, bank) = data;
          final waiting = o['payment_status'] == PayStatus.pending;
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            heading('Дансаар шилжүүлэх', sub: 'Захиалгын дугаар ${o['number']}'),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                t('Доорх дансанд яг энэ дүнгээр шилжүүлээд «Би шилжүүлсэн» товчийг дарна уу', 12, semi, const Color(0xFF475569)),
                gap(10),
                pair('Банк', '${bank['bank_name']}'),
                pair('Дансны дугаар', '${bank['bank_account']}'),
                pair('Хүлээн авагч', '${bank['bank_holder']}'),
                pair('Дүн', money(o['total_amount'] as int)),
                gap(6),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(color: tint, borderRadius: BorderRadius.circular(12)),
                  child: Row(children: [Expanded(child: t('Гүйлгээний утга', 13, FontWeight.w400, muted)), t('${o['number']}', 14, bold, brand)]),
                ),
                gap(8),
                t('Гүйлгээний утга дээр захиалгын дугаарыг заавал бичнэ.', 11, FontWeight.w400, muted),
              ]),
            ),
            if (!waiting)
              Panel(child: t(PayStatus.label[o['payment_status']]!, 14, bold))
            else if (o['reported_at'] == null)
              Btn('Би шилжүүлсэн', () => attempt(context, () => s.reportTransfer(id), done: 'Admin шалгаж баталгаажуулна.'), icon: 'check', wide: true)
            else
              Panel(color: tint, border: tint, child: t('Мэдэгдсэн. Admin шалгаж баталгаажуулна.', 13, semi, brand)),
            if (waiting) Center(child: TextButton(onPressed: () => _cancel(context, id), child: t('Захиалгыг цуцлах', 12, semi, muted))),
            gap(8),
            Btn('Захиалгын дэлгэрэнгүй', () => open(context, OrderPage(id)), kind: Kind.plain, wide: true),
          ]);
        },
      ),
    ]);
  }
}

// ---------------------------------------------------------------- миний захиалга

(String, Color) _orderState(Rec o, List<Rec> subs) {
  final live = subs.where((s) => s['status'] != SubStatus.cancelled).toList();
  if (o['payment_status'] == PayStatus.failed || live.isEmpty) return ('Цуцлагдсан', muted);
  if (o['payment_status'] == PayStatus.pending) {
    return o['reported_at'] != null ? ('Төлбөр шалгагдаж байна', amber) : ('Төлбөр хүлээгдэж байна', amber);
  }
  if (live.every((s) => s['status'] == SubStatus.completed)) return ('Хүлээн авсан', green);
  return ('Хүлээн авахыг хүлээж байна', brand);
}

class OrdersPage extends StatefulWidget {
  const OrdersPage({super.key});
  @override
  State<OrdersPage> createState() => _OrdersPageState();
}

class _OrdersPageState extends State<OrdersPage> {
  String tab = 'all';

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final id = app.me?.customerId;
    return ShopFrame(active: 'orders', children: [
      heading('Миний захиалга'),
      if (id == null)
        _needLogin(context, 'Захиалгаа харахын тулд нэвтэрнэ үү.')
      else
        Load<List<OrderCard>>(
          future: app.services.orderCards(id),
          builder: (context, all) {
            int n(String key) => all.where((c) => c.tab == key).length;
            final shown = tab == 'all' ? all : all.where((c) => c.tab == tab).toList();
            return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Tabs([('all', 'Бүгд', all.length), ('pay', 'Төлөх', n('pay')), ('receive', 'Хүлээн авах', n('receive')), ('review', 'Үнэлэх', n('review'))], tab,
                  (v) => setState(() => tab = v)),
              gap(10),
              if (shown.isEmpty) const Empty('Захиалга алга.'),
              for (final c in shown.take(30)) _OrderCardView(c),
            ]);
          },
        ),
    ]);
  }
}

class _OrderCardView extends StatelessWidget {
  const _OrderCardView(this.c);
  final OrderCard c;

  @override
  Widget build(BuildContext context) {
    final o = c.order;
    final id = o['id'] as int;
    final (state, color) = _orderState(o, c.subs);
    final first = c.goods.isEmpty ? null : c.goods.first;
    void detail() => open(context, OrderPage(id));
    final Widget? action = switch (c.tab) {
      'pay' when o['reported_at'] == null => Btn('Төлөх', () => open(context, PayPage(id)), small: true),
      'receive' => Btn('Хүлээн авснаа баталгаажуулах', detail, small: true),
      'review' => Btn('Бараа үнэлэх', detail, kind: Kind.outline, small: true),
      _ => null,
    };
    return Semantics(
      container: true,
      button: true,
      label: 'Захиалга ${o['number']}',
      child: Panel(
        pad: EdgeInsets.zero,
        radius: 18,
        onTap: detail,
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 12, 14, 10),
            child: Row(children: [
              const Ic('store', size: 14, color: muted),
              gap(6),
              Expanded(
                child: Row(children: [
                  Flexible(child: t(c.subs.first['store_name'] as String, 13, bold, ink, 1)),
                  if (c.subs.length > 1) t('  +${c.subs.length - 1} дэлгүүр', 11, semi, muted),
                ]),
              ),
              gap(8),
              t(state, 11, bold, color),
            ]),
          ),
          const Divider(height: 1, color: line),
          if (first != null)
            Padding(
              padding: const EdgeInsets.all(14),
              child: Row(children: [
                Picture(first['image_url'] as String? ?? '', size: 52),
                gap(12),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    t(first['name'] as String, 13, semi, ink, 2),
                    t('× ${first['quantity']}${c.goods.length > 1 ? ' · +${c.goods.length - 1} бараа' : ''}', 11, FontWeight.w400, muted),
                  ]),
                ),
                gap(8),
                t(money((first['unit_price'] as int) * (first['quantity'] as int)), 12),
              ]),
            ),
          const Divider(height: 1, color: line),
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 8, 14, 12),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              t('${o['number']} · ${date(o['created_at'])}', 10, FontWeight.w400, muted),
              gap(6),
              Wrap(alignment: WrapAlignment.end, crossAxisAlignment: WrapCrossAlignment.center, spacing: 10, runSpacing: 8, children: [
                Text.rich(TextSpan(text: 'Нийт: ', style: ts(13), children: [TextSpan(text: money(o['total_amount'] as int), style: ts(13, bold))])),
                ?action,
              ]),
            ]),
          ),
        ]),
      ),
    );
  }
}

// ---------------------------------------------------------------- захиалгын дэлгэрэнгүй

class OrderPage extends StatelessWidget {
  const OrderPage(this.id, {super.key});
  final int id;

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    return ShopFrame(active: 'orders', children: [
      Align(alignment: Alignment.centerLeft, child: Btn('Миний захиалга', () => goTab(context, 'orders'), kind: Kind.plain, icon: 'chevron-left', small: true)),
      gap(10),
      Load<(Rec, List<(Rec, List<Rec>)>, List<Rec>, String?)>(
        future: () async {
          final o = await s.order(id);
          final subs = <(Rec, List<Rec>)>[];
          for (final sub in await s.subOrders(id)) {
            subs.add((sub, await s.items(sub['id'] as int)));
          }
          final paid = await s.db.query('payment', columns: ['paid_at'], where: 'order_id = ?', whereArgs: [id]);
          return (o, subs, await s.reviewable(o['customer_id'] as int, id), paid.first['paid_at'] as String?);
        }(),
        builder: (context, data) {
          final (o, subs, reviewable, paidAt) = data;
          final status = o['payment_status'] as String;
          final live = PayStatus.live.contains(status);
          final cod = o['payment_method'] == 'cod';
          final (title, _) = _orderState(o, [for (final e in subs) e.$1]);
          final done = subs.every((e) => e.$1['status'] == SubStatus.completed || e.$1['status'] == SubStatus.cancelled) && status != PayStatus.failed;
          final about = status == PayStatus.failed
              ? 'Захиалга цуцлагдаж, бараа нөөцөд буцсан.'
              : status == PayStatus.pending
                  ? (o['reported_at'] != null ? 'Админ шилжүүлгийг баталгаажуулмагц барааг тань хүргэнэ.' : 'Төлбөрөө төлсний дараа барааг тань хүргэнэ.')
                  : done
                      ? 'Бүх бараа хүлээн авагдсан. Бараагаа үнэлээрэй.'
                      : 'Бараагаа хүлээн авмагцаа баталгаажуулна уу.';
          final canCancel = status == PayStatus.pending || (status == PayStatus.cod && subs.every((e) => e.$1['status'] == SubStatus.pending));
          final goods = subs.fold<int>(0, (n, e) => n + (e.$1['sub_total'] as int));
          final fees = subs.fold<int>(0, (n, e) => n + (e.$1['delivery_fee'] as int));
          final steps = <(String, String, bool)>[
            ('Захиалсан', date(o['created_at']), true),
            if (!cod) ('Төлөгдсөн', date(paidAt), status == PayStatus.paid),
            ('Хүлээн авсан', '', done),
          ];
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Panel(
              color: tint,
              border: tint,
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                t(title, 16, bold),
                gap(4),
                t(about, 12, FontWeight.w400, const Color(0xFF475569)),
                gap(10),
                t('${o['number']}', 13, bold),
                t('${date(o['created_at'], time: true)} захиалсан', 11, FontWeight.w400, muted),
              ]),
            ),
            if (status != PayStatus.failed)
              Padding(
                padding: const EdgeInsets.only(bottom: 14),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  for (var i = 0; i < steps.length; i++)
                    Expanded(
                      child: Column(children: [
                        Row(children: [
                          Expanded(child: Container(height: 2, color: i == 0 ? Colors.transparent : (steps[i].$3 ? brand : line))),
                          Container(
                            width: 26,
                            height: 26,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(color: steps[i].$3 ? brand : Colors.white, shape: BoxShape.circle, border: Border.all(color: steps[i].$3 ? brand : line, width: 2)),
                            child: steps[i].$3 ? const Ic('check', size: 13, color: Colors.white) : null,
                          ),
                          Expanded(child: Container(height: 2, color: i == steps.length - 1 ? Colors.transparent : (steps[i + 1].$3 ? brand : line))),
                        ]),
                        gap(5),
                        t(steps[i].$1, 11, steps[i].$3 ? bold : FontWeight.w500, steps[i].$3 ? ink : muted),
                        t(steps[i].$2.isEmpty ? '—' : steps[i].$2.substring(5), 10, FontWeight.w400, muted),
                      ]),
                    ),
                ]),
              ),
            for (final (sub, items) in subs)
              Panel(
                pad: EdgeInsets.zero,
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(14, 12, 14, 10),
                    child: Row(children: [
                      const Ic('store', size: 14, color: muted),
                      gap(6),
                      Expanded(child: t(sub['store_name'] as String, 13, bold)),
                      if (sub['status'] == SubStatus.completed) const Chip2('Хүлээн авсан', color: green) else t('${items.length} бараа', 11, FontWeight.w400, muted),
                    ]),
                  ),
                  const Divider(height: 1, color: line),
                  for (final i in items)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
                      child: Row(children: [
                        Picture(i['image_url'] as String? ?? '', size: 48),
                        gap(10),
                        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(i['name'] as String, 13, semi, ink, 2), t('× ${i['quantity']}', 11, FontWeight.w400, muted)])),
                        gap(8),
                        t(money((i['unit_price'] as int) * (i['quantity'] as int)), 12),
                      ]),
                    ),
                  if (live && sub['status'] != SubStatus.completed && sub['status'] != SubStatus.cancelled)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(14, 12, 14, 0),
                      child: Btn('Хүлээн авснаа баталгаажуулах', () async {
                        if (await confirm(context, 'Бараагаа хүлээн авсан уу?', 'Хүлээн авсан') && context.mounted) {
                          await attempt(context, () => s.confirmReceived(sub['id'] as int));
                        }
                      }, kind: Kind.outline, wide: true),
                    ),
                  gap(14),
                ]),
              ),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                t('Төлбөр', 13, bold),
                gap(8),
                pair('Барааны үнэ', money(goods), size: 12),
                pair('Хүргэлт', money(fees), size: 12),
                divider,
                pair('Нийт', money(o['total_amount'] as int), strong: true, size: 12),
                gap(4),
                t('${cod ? 'Хүргэлтээр бэлнээр' : 'Дансаар шилжүүлэх'} · ${PayStatus.label[status]}', 11, FontWeight.w400, muted),
                if (status == PayStatus.pending && !cod) ...[gap(10), Btn('Төлөх', () => open(context, PayPage(id)), icon: 'arrow-right', wide: true)],
              ]),
            ),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                t('Хүргэлтийн хаяг', 13, bold),
                gap(6),
                t(o['address'] as String, 12, FontWeight.w400, const Color(0xFF475569)),
                t(o['phone'] as String, 12, FontWeight.w400, muted),
              ]),
            ),
            if (reviewable.isNotEmpty) heading('Бараагаа үнэлэх', size: 15),
            for (final r in reviewable)
              Panel(
                radius: 16,
                pad: const EdgeInsets.all(12),
                child: Row(children: [
                  Expanded(child: t(r['name'] as String, 13, semi)),
                  gap(8),
                  Btn('Үнэлэх', () => open(context, ReviewPage(o['customer_id'] as int, id, r['product_id'] as int, r['name'] as String)), kind: Kind.outline, small: true),
                ]),
              ),
            if (canCancel) Btn('Захиалга цуцлах', () => _cancel(context, id), kind: Kind.danger, wide: true),
          ]);
        },
      ),
    ]);
  }
}

// ---------------------------------------------------------------- үнэлгээ

class ReviewPage extends StatefulWidget {
  const ReviewPage(this.customerId, this.orderId, this.productId, this.name, {super.key});
  final int customerId, orderId, productId;
  final String name;
  @override
  State<ReviewPage> createState() => _ReviewPageState();
}

class _ReviewPageState extends State<ReviewPage> {
  int rating = 0;
  final comment = TextEditingController();

  @override
  Widget build(BuildContext context) => ShopFrame(active: 'orders', children: [
        heading('Бараа үнэлэх'),
        Panel(
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            t(widget.name, 15, bold),
            gap(10),
            Row(mainAxisAlignment: MainAxisAlignment.center, children: [
              for (var i = 1; i <= 5; i++)
                IcButton(i <= rating ? 'star-fill' : 'star', '$i од', () => setState(() => rating = i), size: 34, box: 50, color: i <= rating ? const Color(0xFFFBBF24) : faint),
            ]),
            gap(10),
            Field(comment, 'Сэтгэгдэл', lines: 4, hint: '500 тэмдэгт хүртэл'),
            Btn(
                'Илгээх',
                rating == 0
                    ? null
                    : () async {
                        final s = Scope.of(context).services;
                        final nav = Navigator.of(context);
                        if (await attempt(context, () => s.submitReview(widget.customerId, widget.orderId, widget.productId, rating, comment.text),
                            done: 'Үнэлгээ хадгалагдлаа.')) {
                          nav.pop();
                        }
                      },
                wide: true),
          ]),
        ),
      ]);
}
