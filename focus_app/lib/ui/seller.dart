/// Борлуулагчийн дэлгэцүүд: бараа (UC8), үнэ (UC9), орлого (UC10), захиалга харах (UC14), дэлгүүр тохируулах (UC7).
library;

import 'package:flutter/material.dart';

import '../data/core.dart';
import '../data/services.dart';
import 'guest.dart';
import 'widgets.dart';

const _low = 5;

class SellerProducts extends StatefulWidget {
  const SellerProducts({super.key});
  @override
  State<SellerProducts> createState() => _SellerProductsState();
}

class _SellerProductsState extends State<SellerProducts> {
  String show = 'all';
  final search = TextEditingController();

  bool _match(Rec p, String key) => switch (key) {
        'active' => p['status'] == 'active',
        'hidden' => p['status'] == 'hidden',
        'low' => p['status'] == 'active' && (p['stock'] as int) <= _low,
        _ => true,
      };

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    final sid = app.me!.storeId!;
    return Frame(active: 'products', children: [
      Load<(Rec, List<Rec>)>(
        future: () async {
          return (await s.store(sid), await s.storeProducts(sid));
        }(),
        builder: (context, data) {
          final (store, all) = data;
          final q = search.text.trim().toLowerCase();
          final shown = all.where((p) => _match(p, show) && (p['name'] as String).toLowerCase().contains(q)).toList();
          Widget filter(String key, String label) {
            final on = show == key;
            return Expanded(
              child: Semantics(
                container: true,
                button: true,
                label: '$label шүүлт',
                excludeSemantics: true,
                child: InkWell(
                  borderRadius: BorderRadius.circular(12),
                  onTap: () => setState(() => show = key),
                  child: Container(
                    padding: const EdgeInsets.symmetric(vertical: 9),
                    alignment: Alignment.center,
                    decoration: BoxDecoration(color: on ? tint : null, borderRadius: BorderRadius.circular(12), border: Border.all(color: on ? brand : line)),
                    child: Text.rich(TextSpan(text: '$label ', style: ts(12, bold, on ? ink : muted), children: [
                      TextSpan(text: '${all.where((p) => _match(p, key)).length}', style: ts(11, semi, key == 'low' ? amber : muted)),
                    ])),
                  ),
                ),
              ),
            );
          }

          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            heading('Бараа ${all.length}'),
            if (store['status'] != StoreStatus.active)
              Panel(
                color: const Color(0xFFFFF7ED),
                border: const Color(0xFFFED7AA),
                child: t(
                    store['status'] == StoreStatus.pending
                        ? 'Дэлгүүр Admin-ы баталгаажуулалт хүлээж байна. Бараагаа нэмж бэлдэж болно.'
                        : 'Дэлгүүр хаагдсан тул бараа харагдахгүй.',
                    13,
                    semi,
                    amber),
              ),
            Row(children: [
              Btn('Орлогын түүх', () => open(context, const ReceiptsPage()), kind: Kind.plain, icon: 'package-open', radius: 12),
              gap(8),
              Btn('Бараа нэмэх', () => open(context, const ProductForm()), icon: 'plus', radius: 12),
            ]),
            gap(12),
            Row(children: [filter('all', 'Бүгд'), gap(8), filter('active', 'Зарагдаж байна')]),
            gap(8),
            Row(children: [filter('hidden', 'Нуусан'), gap(8), filter('low', 'Үлдэгдэл бага')]),
            gap(10),
            TextField(
              controller: search,
              style: ts(14),
              onSubmitted: (_) => setState(() {}),
              decoration: inputStyle('Барааны нэрээр хайх', prefix: const Padding(padding: EdgeInsets.all(12), child: Ic('search', size: 16, color: faint))),
            ),
            gap(12),
            if (shown.isEmpty) const Empty('Бараа алга.'),
            for (final p in shown) _SellerProduct(sid, p, key: ValueKey('${p['id']}-${p['price']}-${p['stock']}')),
          ]);
        },
      ),
    ]);
  }
}

class _SellerProduct extends StatefulWidget {
  const _SellerProduct(this.storeId, this.p, {super.key});
  final int storeId;
  final Rec p;
  @override
  State<_SellerProduct> createState() => _SellerProductState();
}

class _SellerProductState extends State<_SellerProduct> {
  bool expanded = false;
  late final price = TextEditingController(text: '${widget.p['price']}');
  final quantity = TextEditingController(), note = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    final p = widget.p;
    final id = p['id'] as int;
    final sid = widget.storeId;
    final stock = p['stock'] as int;
    final hidden = p['status'] == 'hidden';
    return Panel(
      pad: const EdgeInsets.all(14),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Picture(p['image_url'] as String, size: 56),
          gap(14),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              t(p['name'] as String, 14, bold, ink, 2),
              gap(4),
              Chip2(p['category_name'] as String, size: 10),
              gap(4),
              t(money(p['price'] as int), 14, bold),
            ]),
          ),
          gap(6),
          if (hidden)
            const Chip2('Нуусан', color: muted)
          else if (stock == 0)
            const Chip2('Дууссан', color: red)
          else
            Chip2('$stock ш', color: stock <= _low ? amber : green),
        ]),
        gap(12),
        Row(children: [
          Expanded(child: Btn('Засах', () => open(context, ProductForm(product: p)), radius: 12)),
          gap(8),
          Expanded(child: Btn(hidden ? 'Зарах' : 'Нуух', () => attempt(context, () => s.toggleProduct(sid, id)), kind: Kind.plain, radius: 12)),
          gap(8),
          Container(
            decoration: BoxDecoration(borderRadius: BorderRadius.circular(12), border: Border.all(color: line)),
            child: IcButton('trash-2', 'Устгах', () async {
              final messenger = ScaffoldMessenger.of(context);
              final app = Scope.of(context);
              if (!await confirm(context, '«${p['name']}» барааг устгах уу?', 'Устгах')) return;
              final gone = await s.deleteProduct(sid, id);
              messenger.showSnackBar(SnackBar(content: Text(gone ? 'Бараа устгагдлаа.' : 'Захиалгад орсон тул устгалгүй нуулаа.')));
              app.changed();
            }, size: 17),
          ),
        ]),
        gap(8),
        Semantics(
          container: true,
          button: true,
          label: 'Үнэ шинэчлэх, бараа орлого авах',
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: () => setState(() => expanded = !expanded),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
              decoration: BoxDecoration(color: soft, borderRadius: BorderRadius.circular(12)),
              child: Row(children: [Expanded(child: t('Үнэ шинэчлэх, бараа орлого авах', 12, semi, const Color(0xFF475569))), const Ic('chevron-down', size: 15, color: muted)]),
            ),
          ),
        ),
        if (expanded) ...[
          gap(10),
          Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
            Expanded(child: Field(price, 'Шинэ үнэ (₮)', number: true)),
            gap(8),
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Btn('Үнэ шинэчлэх', () => attempt(context, () => s.setPrice(sid, id, int.tryParse(price.text) ?? 0), done: 'Үнэ шинэчлэгдлээ.'), small: true),
            ),
          ]),
          Row(children: [
            Expanded(child: Field(quantity, 'Ирсэн тоо', number: true)),
            gap(8),
            Expanded(child: Field(note, 'Тэмдэглэл')),
          ]),
          Btn('Орлого авах', () => attempt(context, () => s.receiveStock(sid, id, int.tryParse(quantity.text) ?? 0, note.text), done: 'Орлого бүртгэгдлээ.'),
              kind: Kind.outline, radius: 12),
        ],
      ]),
    );
  }
}

class ProductForm extends StatefulWidget {
  const ProductForm({super.key, this.product});
  final Rec? product;
  @override
  State<ProductForm> createState() => _ProductFormState();
}

class _ProductFormState extends State<ProductForm> {
  late final p = widget.product;
  late final name = TextEditingController(text: p?['name'] as String?);
  late final price = TextEditingController(text: p == null ? '' : '${p!['price']}');
  final stock = TextEditingController(text: '0');
  late final description = TextEditingController(text: p?['description'] as String?);
  late final image = TextEditingController(text: p?['image_url'] as String?);
  late int? category = p?['category_id'] as int?;
  late String status = p?['status'] as String? ?? 'active';

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    return Frame(active: 'products', children: [
      heading(p == null ? 'Бараа нэмэх' : 'Бараа засах'),
      Panel(
        child: Load<List<Rec>>(
          future: s.leafCategories(),
          builder: (context, categories) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Field(name, 'Барааны нэр', hint: 'Жишээ: Essential Hoodie, хар, L'),
            Pick<int>(label: 'Ангилал', value: category, hint: '— Ангилал сонгоно уу —', items: [for (final c in categories) (c['id'] as int, c['name'] as String)], onChanged: (v) => category = v),
            Pick<String>(label: 'Төлөв', value: status, items: const [('active', 'Зарагдаж байна'), ('hidden', 'Нуусан')], onChanged: (v) => status = v!),
            Field(price, 'Үнэ (₮)', number: true, hint: '45000'),
            if (p == null) Field(stock, 'Үлдэгдэл', number: true),
            Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: ValueListenableBuilder(valueListenable: image, builder: (_, v, _) => Picture(v.text, size: 58)),
              ),
              gap(10),
              Expanded(child: Field(image, 'Зургийн холбоос', hint: 'https://')),
            ]),
            Field(description, 'Тайлбар', lines: 4, hint: 'Материал, хэмжээ, өнгө, анхаарах зүйл'),
            Btn('Хадгалах', () async {
              final nav = Navigator.of(context);
              final ok = await attempt(
                context,
                () => s.saveProduct(app.me!.storeId!,
                    id: p?['id'] as int?,
                    name: name.text,
                    categoryId: category,
                    price: int.tryParse(price.text) ?? 0,
                    stock: int.tryParse(stock.text) ?? -1,
                    description: description.text,
                    imageUrl: image.text,
                    status: status),
                done: 'Хадгаллаа.',
              );
              if (ok) nav.pop();
            }, wide: true),
          ]),
        ),
      ),
    ]);
  }
}

class ReceiptsPage extends StatelessWidget {
  const ReceiptsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    return Frame(active: 'products', children: [
      Load<List<Rec>>(
        future: app.services.receipts(app.me!.storeId!),
        builder: (context, rows) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          heading('Барааны орлого', sub: 'Орж ирсэн бараа бүрийн түүх · нийт ${rows.length} удаа, ${rows.fold<int>(0, (n, r) => n + (r['quantity'] as int))} ш'),
          if (rows.isEmpty)
            const Empty('Орлого бүртгээгүй байна.', icon: 'package-open')
          else
            Panel(
              pad: EdgeInsets.zero,
              child: Column(children: [
                for (final (i, r) in rows.indexed) ...[
                  if (i > 0) const Divider(height: 1, color: line),
                  Padding(
                    padding: const EdgeInsets.all(14),
                    child: Row(children: [
                      Container(
                        width: 36,
                        height: 36,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(color: tones[1].$1, borderRadius: BorderRadius.circular(10)),
                        child: t('+${r['quantity']}', 12, bold, green),
                      ),
                      gap(12),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          t(r['name'] as String, 13, semi),
                          t('${date(r['created_at'], time: true)}${(r['note'] as String).isEmpty ? '' : ' · ${r['note']}'}', 11, FontWeight.w400, muted),
                        ]),
                      ),
                      gap(8),
                      Column(crossAxisAlignment: CrossAxisAlignment.end, children: [t('үлдэгдэл', 10, FontWeight.w400, muted), t('${r['stock_after']}', 13, bold)]),
                    ]),
                  ),
                ],
              ]),
            ),
        ]),
      ),
    ]);
  }
}

/// UC14: захиалга харах. Төлөгдсөн болон бэлнээр авах захиалга л ирнэ.
class SellerOrders extends StatefulWidget {
  const SellerOrders({super.key});
  @override
  State<SellerOrders> createState() => _SellerOrdersState();
}

class _SellerOrdersState extends State<SellerOrders> {
  String tab = 'open';

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    return Frame(active: 'sorders', children: [
      heading('Захиалга'),
      Load<List<(Rec, List<Rec>)>>(
        future: () async {
          final out = <(Rec, List<Rec>)>[];
          for (final o in await s.storeOrders(app.me!.storeId!)) {
            out.add((o, await s.items(o['id'] as int)));
          }
          return out;
        }(),
        builder: (context, all) {
          bool done(Rec o) => o['status'] == SubStatus.completed;
          final open_ = all.where((e) => !done(e.$1) && e.$1['status'] != SubStatus.cancelled).toList().reversed.toList();
          final finished = all.where((e) => done(e.$1)).toList();
          final shown = tab == 'open' ? open_ : (tab == 'done' ? finished : all);
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Wrap(spacing: 8, children: [
              for (final (key, label, n) in [('open', 'Хүргэх', open_.length), ('done', 'Хүлээн авсан', finished.length), ('all', 'Бүгд', all.length)])
                Btn('$label  $n', () => setState(() => tab = key), kind: tab == key ? Kind.filled : Kind.plain, small: true),
            ]),
            gap(12),
            if (shown.isEmpty) const Empty('Захиалга алга.', icon: 'truck'),
            for (final (o, items) in shown.take(30))
              Panel(
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Row(children: [
                    Expanded(child: t('${o['number']}', 13, bold)),
                    if (done(o))
                      const Chip2('Хүлээн авсан', color: green)
                    else
                      Chip2('${DateTime.now().difference(DateTime.parse(o['created_at'] as String)).inDays.clamp(0, 999)} хоног хүлээж байна', color: amber),
                  ]),
                  t(date(o['created_at'], time: true), 11, FontWeight.w400, muted),
                  gap(8),
                  Row(children: [t(o['buyer'] as String, 13, bold), gap(10), const Ic('phone', size: 13, color: brand), gap(4), t(o['phone'] as String, 13, semi, brand)]),
                  t(o['address'] as String, 12, FontWeight.w400, const Color(0xFF475569)),
                  divider,
                  for (final i in items) pair('${i['name']} × ${i['quantity']}', money((i['unit_price'] as int) * (i['quantity'] as int)), size: 12),
                  pair('Хүргэлт', money(o['delivery_fee'] as int), size: 12),
                  divider,
                  pair(o['payment_status'] == PayStatus.paid ? 'Дансаар төлсөн' : 'Бэлнээр авна', money((o['sub_total'] as int) + (o['delivery_fee'] as int)), strong: true, size: 11),
                ]),
              ),
          ]);
        },
      ),
    ]);
  }
}

/// UC7: дэлгүүр тохируулах.
class SellerStore extends StatelessWidget {
  const SellerStore({super.key});

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final sid = app.me!.storeId!;
    return Frame(active: 'shop', children: [
      Load<Rec>(future: app.services.store(sid), builder: (context, store) => _StoreForm(store)),
    ]);
  }
}

class _StoreForm extends StatefulWidget {
  const _StoreForm(this.store);
  final Rec store;
  @override
  State<_StoreForm> createState() => _StoreFormState();
}

class _StoreFormState extends State<_StoreForm> {
  late final name = TextEditingController(text: widget.store['name'] as String);
  late final description = TextEditingController(text: widget.store['description'] as String);
  late final phone = TextEditingController(text: widget.store['phone'] as String);
  late final fee = TextEditingController(text: '${widget.store['delivery_fee']}');

  Widget _title(String icon, int tone, String label, String about) => Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: Row(children: [
          Bubble(icon, tone, size: 36),
          gap(10),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(label, 14, bold), t(about, 11, FontWeight.w400, muted)])),
        ]),
      );

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    final store = widget.store;
    final sid = store['id'] as int;
    final status = store['status'] as String;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      heading('Дэлгүүрийн тохиргоо'),
      Row(children: [
        t(store['name'] as String, 12, FontWeight.w400, muted),
        gap(8),
        Chip2(StoreStatus.label[status]!, color: status == StoreStatus.active ? green : (status == StoreStatus.pending ? amber : red)),
      ]),
      gap(10),
      Align(alignment: Alignment.centerLeft, child: Btn('Дэлгүүрийн хуудсыг харах', () => open(context, StorePage(sid)), kind: Kind.plain, radius: 12)),
      gap(14),
      Panel(
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _title('store', 0, 'Үндсэн мэдээлэл', 'Худалдан авагч таны дэлгүүрийг үүгээр нь танина.'),
          Field(name, 'Дэлгүүрийн нэр'),
          Field(phone, 'Холбоо барих утас'),
          Field(description, 'Тайлбар', lines: 3),
          t('Лого', 12, semi, const Color(0xFF475569)),
          gap(6),
          Align(alignment: Alignment.centerLeft, child: StoreLogo(store['logo'] as String, size: 58, name: store['name'] as String)),
        ]),
      ),
      Panel(
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _title('truck', 1, 'Хүргэлт', 'Сагс, захиалгад дэлгүүр бүрийн хүргэлт тусдаа нэмэгдэнэ.'),
          Field(fee, 'Хүргэлтийн үнэ (₮)', number: true),
        ]),
      ),
      Btn('Хадгалах', () {
        attempt(
          context,
          () => s.saveStore(sid, name: name.text, description: description.text, phone: phone.text, deliveryFee: int.tryParse(fee.text) ?? -1),
          done: 'Дэлгүүрийн мэдээлэл хадгалагдлаа.',
        );
      }, wide: true),
    ]);
  }
}

class SellerMenu extends StatelessWidget {
  const SellerMenu({super.key});

  @override
  Widget build(BuildContext context) {
    final me = Scope.of(context).me!;
    return Frame(active: 'menu', children: [
      ProfileCard(me.name, me.phone),
      for (final (icon, label, next) in <(String, String, Widget)>[
        ('user', 'Профайл', const SellerProfile()),
        ('package-open', 'Орлогын түүх', const ReceiptsPage()),
        ('store', 'Дэлгүүрийн хуудас', StorePage(me.storeId!)),
      ])
        Panel(
          onTap: () => open(context, next),
          child: Row(children: [Ic(icon, size: 18, color: brand), gap(10), Expanded(child: t(label, 14, semi)), const Ic('chevron-right', size: 16, color: muted)]),
        ),
    ]);
  }
}

/// Борлуулагчийн самбар: хүргэх захиалга, дуусаж буй бараа, шинэ дэлгүүрийн алхмууд.
class SellerHome extends StatelessWidget {
  const SellerHome({super.key});

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    final sid = app.me!.storeId!;
    return Frame(active: 'sdash', children: [
      Load<(Rec, List<Rec>, List<Rec>)>(
        future: () async {
          return (await s.store(sid), await s.storeProducts(sid), await s.storeOrders(sid));
        }(),
        builder: (context, data) {
          final (store, products, orders) = data;
          final queue = orders.where((o) => o['status'] != SubStatus.completed && o['status'] != SubStatus.cancelled).toList().reversed.toList();
          final low = products.where((p) => p['status'] == 'active' && (p['stock'] as int) <= _low).toList()
            ..sort((a, b) => (a['stock'] as int).compareTo(b['stock'] as int));
          final active = store['status'] == StoreStatus.active;
          final setup = <(String, String, bool, String?, VoidCallback?)>[
            ('Дэлгүүр нээх', 'Бүртгэл үүссэн.', true, null, null),
            ('Дэлгүүрийн мэдээлэл бөглөх', 'Тайлбар, утас, хүргэлтийн үнэ.', (store['description'] as String).isNotEmpty && (store['phone'] as String).isNotEmpty,
              'Тохируулах', () => goTab(context, 'shop')),
            ('Эхний бараагаа нэмэх', 'Нэр, ангилал, үнэ, үлдэгдэл, зураг.', products.isNotEmpty, 'Бараа нэмэх', () => open(context, const ProductForm())),
            ('Админы баталгаа', 'Админ шалгаж баталгаажуулмагц бараа тань харагдана.', active, null, null),
          ];
          Widget stat(String label, int value) => Expanded(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    SizedBox(height: 32, child: t(label, 11, FontWeight.w500, muted)),
                    t('$value', 21, bold),
                  ]),
                ),
              );
          Widget head(String label, String tab) => Padding(
                padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
                child: Row(children: [
                  Expanded(child: t(label, 14, bold)),
                  InkWell(onTap: () => goTab(context, tab), child: t('Бүгдийг харах', 12, semi, brand)),
                ]),
              );
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            heading('Самбар', sub: '${store['name']} · ${StoreStatus.label[store['status']]}'),
            Row(children: [
              Expanded(child: Btn('Хуудсыг харах', () => open(context, StorePage(sid)), kind: Kind.plain, radius: 12)),
              gap(8),
              Expanded(child: Btn('Бараа нэмэх', () => open(context, const ProductForm()), icon: 'plus', radius: 12)),
            ]),
            gap(14),
            if (!setup.every((x) => x.$3))
              Panel(
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Row(children: [Expanded(child: t('Эхлэх алхмууд', 14, bold)), t('${setup.where((x) => x.$3).length}/${setup.length}', 12, semi, brand)]),
                  for (final (label, about, done, action, run) in setup)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Row(children: [
                        CircleAvatar(radius: 11, backgroundColor: done ? green : line, child: done ? const Ic('check', size: 12, color: Colors.white) : null),
                        gap(10),
                        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(label, 13, semi), t(about, 11, FontWeight.w400, muted)])),
                        if (!done && action != null) Btn(action, run, kind: Kind.plain, small: true, radius: 10),
                      ]),
                    ),
                ]),
              ),
            Panel(
              pad: EdgeInsets.zero,
              child: Row(children: [
                stat('Хүргэх захиалга', queue.length),
                Container(width: 1, height: 74, color: line),
                stat('Үлдэгдэл бага', low.length),
                Container(width: 1, height: 74, color: line),
                stat('Нийт бараа', products.length),
              ]),
            ),
            Panel(
              pad: EdgeInsets.zero,
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                head('Хүргэх захиалга', 'sorders'),
                if (queue.isEmpty) Padding(padding: const EdgeInsets.fromLTRB(16, 0, 16, 14), child: t('Хүргэх захиалга алга.', 12, FontWeight.w400, muted)),
                for (final o in queue.take(5)) ...[
                  const Divider(height: 1, color: line),
                  InkWell(
                    onTap: () => goTab(context, 'sorders'),
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(16, 11, 16, 11),
                      child: Row(children: [
                        Expanded(
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            t('${o['buyer']} · ${o['phone']}', 13),
                            t('${DateTime.now().difference(DateTime.parse(o['created_at'] as String)).inDays.clamp(0, 999)} хоног хүлээсэн', 11, FontWeight.w400, amber),
                          ]),
                        ),
                        t(money((o['sub_total'] as int) + (o['delivery_fee'] as int)), 13, bold),
                      ]),
                    ),
                  ),
                ],
              ]),
            ),
            Panel(
              pad: EdgeInsets.zero,
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                head('Үлдэгдэл бага бараа', 'products'),
                if (low.isEmpty) Padding(padding: const EdgeInsets.fromLTRB(16, 0, 16, 14), child: t('Бүх бараа хангалттай байна.', 12, FontWeight.w400, muted)),
                for (final p in low.take(5)) ...[
                  const Divider(height: 1, color: line),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
                    child: Row(children: [
                      Picture(p['image_url'] as String, size: 40, radius: 8),
                      gap(10),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          t(p['name'] as String, 13, FontWeight.w500, ink, 2),
                          t(p['stock'] == 0 ? 'Дууссан' : '${p['stock']} ш үлдсэн', 11, FontWeight.w400, p['stock'] == 0 ? red : amber),
                        ]),
                      ),
                      gap(8),
                      Btn('Орлого авах', () => goTab(context, 'products'), kind: Kind.plain, small: true, radius: 10),
                    ]),
                  ),
                ],
              ]),
            ),
          ]);
        },
      ),
    ]);
  }
}

/// Борлуулагчийн хувийн мэдээлэл, нууц үг.
class SellerProfile extends StatefulWidget {
  const SellerProfile({super.key});
  @override
  State<SellerProfile> createState() => _SellerProfileState();
}

class _SellerProfileState extends State<SellerProfile> {
  late final name = TextEditingController(text: Scope.of(context).me!.name);
  final old = TextEditingController(), next = TextEditingController(), again = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    final me = app.me!;
    return Frame(active: 'menu', children: [
      heading('Профайл', sub: 'Таны хувийн мэдээлэл. Дэлгүүрийн мэдээлэл «Тохиргоо» хэсэгт.'),
      ProfileCard(me.name, me.phone),
      Panel(
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          t('Хувийн мэдээлэл', 14, bold),
          gap(),
          Field(name, 'Нэр'),
          t('Утасны дугаар (нэвтрэх нэр): ${me.phone}', 12, FontWeight.w400, muted),
          gap(),
          Align(
            alignment: Alignment.centerLeft,
            child: Btn('Хадгалах', () async {
              final ok = await attempt(context, () => s.renameSeller(me, name.text), done: 'Өөрчлөлт хадгалагдлаа.');
              if (ok) app.me = await s.reload(me);
              app.changed();
            }, radius: 12),
          ),
        ]),
      ),
      Panel(
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          t('Нууц үг солих', 14, bold),
          gap(),
          Field(old, 'Хуучин нууц үг', obscure: true),
          Field(next, 'Шинэ нууц үг', obscure: true),
          Field(again, 'Шинэ нууц үг давтах', obscure: true),
          Align(
            alignment: Alignment.centerLeft,
            child: Btn('Нууц үг солих', () async {
              if (await attempt(context, () => s.changePassword(me.userId, old.text, next.text, again.text), done: 'Нууц үг солигдлоо.')) {
                for (final c in [old, next, again]) {
                  c.clear();
                }
              }
            }, radius: 12),
          ),
        ]),
      ),
    ]);
  }
}
