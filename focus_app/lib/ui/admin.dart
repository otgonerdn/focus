/// Admin: дэлгүүр баталгаажуулах, хаах (UC11), ангилал (UC12), борлуулалтын статистик (UC13), төлбөр (UC15).
library;

import 'dart:math';

import 'package:flutter/material.dart';

import '../data/core.dart';
import '../data/services.dart';
import 'widgets.dart';

/// Дээд талын хоёр таб ба хуудасны гарчиг.
List<Widget> _adminHead(BuildContext context, String tab, String title) {
  Widget item(String key, String icon, String label) => Semantics(
        container: true,
        button: true,
        label: '$label таб',
        excludeSemantics: true,
        child: InkWell(
          borderRadius: BorderRadius.circular(12),
          onTap: () => goTab(context, key),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(color: tab == key ? tint : null, borderRadius: BorderRadius.circular(12)),
            child: Row(children: [Ic(icon, size: 16, color: tab == key ? brand : muted), gap(8), t(label, 13, bold, tab == key ? brand : muted)]),
          ),
        ),
      );
  return [
    Row(children: [item('dash', 'layout-dashboard', 'Самбар'), gap(8), item('cats', 'layers', 'Ангилал')]),
    divider,
    Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(children: [Expanded(child: t(title, 19, bold)), CircleAvatar(radius: 18, backgroundColor: brand, child: t('A', 13, bold, Colors.white))]),
    ),
  ];
}

class AdminHome extends StatefulWidget {
  const AdminHome({super.key});
  @override
  State<AdminHome> createState() => _AdminHomeState();
}

class _AdminHomeState extends State<AdminHome> {
  String show = 'all';

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return Frame(children: [
      ..._adminHead(context, 'dash', 'Самбар'),
      Load<(Rec, List<Rec>, List<Rec>, List<(DateTime, int)>, List<(String, int)>)>(
        future: () async {
          return (await s.stats(), await s.allStores(), await s.pendingTransfers(), await s.salesByDay(), await s.salesByCategory());
        }(),
        builder: (context, data) {
          final (stats, stores, transfers, week, shares) = data;
          final pending = stores.where((x) => x['status'] == StoreStatus.pending).toList();
          int count(String key) => key == 'all' ? stores.length : stores.where((x) => x['status'] == key).length;
          final rows = [...stores.where((x) => show == 'all' || x['status'] == show)]..sort((a, b) => (b['sales'] as int).compareTo(a['sales'] as int));
          Widget tile(String icon, int tone, String label, String value, String about) => Expanded(
                child: Panel(
                  radius: 18,
                  bottom: 0,
                  pad: const EdgeInsets.all(14),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Bubble(icon, tone, size: 34, radius: 17),
                    gap(10),
                    SizedBox(height: 32, child: t(label, 12, semi, muted)),
                    FittedBox(child: t(value, 18, bold)),
                    gap(4),
                    t(about, 11, FontWeight.w400, muted, 2),
                  ]),
                ),
              );
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            IntrinsicHeight(
              child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                tile('wallet', 0, 'Нийт борлуулалт', money(stats['sales'] as int), 'төлөгдсөн захиалгаар'),
                gap(12),
                tile('circle-check', 1, 'Төлөгдсөн захиалга', '${stats['paid_orders']}', 'нийт ${stats['orders']} захиалгаас'),
              ]),
            ),
            gap(12),
            IntrinsicHeight(
              child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                tile('store', 5, 'Идэвхтэй дэлгүүр', '${stats['stores']}', 'нийт ${stores.length} дэлгүүрээс'),
                gap(12),
                tile('shield-check', 4, 'Баталгаажуулах дэлгүүр', '${pending.length}', pending.isEmpty ? 'хүсэлт алга' : 'дэлгүүр хүлээгдэж байна'),
              ]),
            ),
            gap(12),
            if (pending.isNotEmpty)
              Panel(
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  t('Баталгаажуулах дэлгүүр', 14, bold),
                  for (final st in pending) ...[
                    divider,
                    Row(children: [
                      StoreLogo(st['logo'] as String, size: 40, name: st['name'] as String),
                      gap(12),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          t(st['name'] as String, 13, bold),
                          t('${st['owner']} · ${st['phone']} · ${st['goods']} бараа', 11, FontWeight.w400, muted),
                        ]),
                      ),
                    ]),
                    gap(10),
                    Row(children: [
                      Expanded(child: Btn('Баталгаажуулах', () => attempt(context, () => s.setStoreStatus(st['id'] as int, StoreStatus.active)), small: true)),
                      gap(8),
                      Expanded(child: Btn('Хаах', () => _close(context, st), kind: Kind.danger, small: true)),
                    ]),
                  ],
                ]),
              ),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Text.rich(TextSpan(text: 'Төлбөр баталгаажуулах ', style: ts(14, bold), children: [TextSpan(text: '${transfers.length}', style: ts(12, semi, brand))])),
                t('Банкны хуулгад гүйлгээний утга, дүн таарч байвал баталгаажуулна.', 11, FontWeight.w400, muted),
                if (transfers.isEmpty) Padding(padding: const EdgeInsets.only(top: 10), child: t('Хүлээгдэж буй шилжүүлэг алга.', 13, FontWeight.w400, muted)),
                for (final o in transfers) ...[
                  divider,
                  t('${o['number']} · ${money(o['total_amount'] as int)}', 13, bold),
                  t('${o['buyer']} · ${o['reported_at'] == null ? 'шилжүүлснээ мэдэгдээгүй' : '${date(o['reported_at'], time: true)}-д шилжүүлснээ мэдэгдсэн'}', 11, FontWeight.w400, muted),
                  gap(8),
                  Row(children: [
                    Btn('Баталгаажуулах', () async {
                      if (await confirm(context, '${money(o['total_amount'] as int)} орсныг шалгасан уу?', 'Тийм') && context.mounted) {
                        await attempt(context, () => s.confirmTransfer(o['id'] as int), done: 'Төлбөр баталгаажлаа.');
                      }
                    }, small: true),
                    gap(8),
                    Btn('Цуцлах', () async {
                      if (await confirm(context, 'Захиалгыг цуцлах уу?', 'Цуцлах') && context.mounted) {
                        await attempt(context, () => s.cancelOrder(o['id'] as int), done: 'Цуцлагдлаа.');
                      }
                    }, kind: Kind.danger, small: true),
                  ]),
                ],
              ]),
            ),
            Panel(child: _WeekChart(week)),
            if (shares.isNotEmpty) Panel(child: _Shares(shares)),
            Panel(
              pad: EdgeInsets.zero,
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Padding(padding: const EdgeInsets.fromLTRB(16, 16, 16, 4), child: t('Дэлгүүрүүд', 14, bold)),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  child: Tabs([
                    ('all', 'Бүгд', count('all')),
                    (StoreStatus.active, 'Идэвхтэй', count(StoreStatus.active)),
                    (StoreStatus.pending, 'Хүлээгдэж буй', count(StoreStatus.pending)),
                    (StoreStatus.blocked, 'Хаагдсан', count(StoreStatus.blocked)),
                  ], show, (v) => setState(() => show = v)),
                ),
                for (final st in rows) ...[
                  const Divider(height: 1, color: line),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 12),
                    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                      Row(children: [
                        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(st['name'] as String, 13, bold), t(st['phone'] as String, 11, FontWeight.w400, muted)])),
                        Chip2(StoreStatus.label[st['status']]!,
                            color: st['status'] == StoreStatus.active ? green : (st['status'] == StoreStatus.pending ? amber : red), size: 10),
                      ]),
                      gap(6),
                      Row(children: [
                        t('${st['goods']} бараа', 11, FontWeight.w400, muted),
                        gap(10),
                        Expanded(child: t(money(st['sales'] as int), 12, bold)),
                        if (st['status'] != StoreStatus.blocked) Btn('Хаах', () => _close(context, st), kind: Kind.danger, small: true),
                      ]),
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

  Future<void> _close(BuildContext context, Rec st) async {
    final s = Scope.of(context).services;
    if (await confirm(context, '«${st['name']}» дэлгүүрийг хаах уу? Хаасан дэлгүүр дахин нээгдэхгүй.', 'Хаах') && context.mounted) {
      await attempt(context, () => s.setStoreStatus(st['id'] as int, StoreStatus.blocked));
    }
  }
}

/// Сүүлийн 7 хоногийн борлуулалтын баганан диаграм.
class _WeekChart extends StatelessWidget {
  const _WeekChart(this.week);
  final List<(DateTime, int)> week;

  @override
  Widget build(BuildContext context) {
    final top = week.fold<int>(0, (m, d) => max(m, d.$2));
    const days = ['Да', 'Мя', 'Лх', 'Пү', 'Ба', 'Бя', 'Ня'];
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      t('Борлуулалт', 14, bold),
      t('Сүүлийн 7 хоног, төлөгдсөн захиалгаар', 11, FontWeight.w400, muted),
      gap(10),
      t(money(week.fold<int>(0, (n, d) => n + d.$2)), 20, bold),
      t('7 хоногийн нийт', 11, FontWeight.w400, muted),
      gap(12),
      SizedBox(
        height: 150,
        child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          for (final (day, sales) in week)
            Expanded(
              child: Semantics(
                label: '${day.month}.${day.day}: ${money(sales)}',
                child: Tooltip(
                  message: money(sales),
                  child: Column(mainAxisAlignment: MainAxisAlignment.end, children: [
                    if (top > 0 && sales == top) t(money(sales), 9, bold),
                    gap(3),
                    Container(
                      width: 20,
                      height: top == 0 ? 0 : 96 * sales / top,
                      decoration: const BoxDecoration(color: brand, borderRadius: BorderRadius.vertical(top: Radius.circular(4))),
                    ),
                    Container(height: 1, color: line),
                    gap(4),
                    t(days[day.weekday - 1], 10, bold, muted),
                    t('${day.month}.${day.day}', 9, FontWeight.w400, faint),
                  ]),
                ),
              ),
            ),
        ]),
      ),
    ]);
  }
}

const _sliceColors = [Color(0xFF1860E8), Color(0xFF0891B2), Color(0xFF7C3AED), Color(0xFF0D9488), Color(0xFF94A3B8)];

/// Борлуулалтын хувь ангиллаар: цагираг диаграм ба тайлбар.
class _Shares extends StatelessWidget {
  const _Shares(this.shares);
  final List<(String, int)> shares;

  @override
  Widget build(BuildContext context) {
    final total = shares.fold<int>(0, (n, e) => n + e.$2);
    int pct(int v) => (v * 100 / total).round();
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      t('Ангиллаар', 14, bold),
      t('Бүх хугацааны борлуулалтын хувь', 11, FontWeight.w400, muted),
      gap(14),
      Center(
        child: SizedBox(
          width: 130,
          height: 130,
          child: CustomPaint(
            painter: _Ring([for (final e in shares) e.$2 / total]),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [t('${pct(shares.first.$2)}%', 20, bold), t(shares.first.$1, 10, FontWeight.w400, muted)]),
          ),
        ),
      ),
      gap(14),
      for (final (i, e) in shares.indexed)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: Row(children: [
            CircleAvatar(radius: 4, backgroundColor: _sliceColors[i % _sliceColors.length]),
            gap(8),
            Expanded(child: t(e.$1, 12, FontWeight.w400, const Color(0xFF475569))),
            t(money(e.$2), 11, FontWeight.w400, muted),
            SizedBox(width: 40, child: Text('${pct(e.$2)}%', textAlign: TextAlign.right, style: ts(12, bold))),
          ]),
        ),
    ]);
  }
}

class _Ring extends CustomPainter {
  _Ring(this.parts);
  final List<double> parts;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = (Offset.zero & size).deflate(9);
    var start = -pi / 2;
    final gapAngle = parts.length > 1 ? 0.05 : 0.0;
    for (final (i, part) in parts.indexed) {
      final sweep = part * 2 * pi;
      canvas.drawArc(
          rect,
          start,
          max(sweep - gapAngle, 0.01),
          false,
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 16
            ..color = _sliceColors[i % _sliceColors.length]);
      start += sweep;
    }
  }

  @override
  bool shouldRepaint(_Ring old) => old.parts.toString() != parts.toString();
}

class AdminCategories extends StatelessWidget {
  const AdminCategories({super.key});

  Future<void> _edit(BuildContext context, {Rec? category, int? parentId}) async {
    final s = Scope.of(context).services;
    final name = TextEditingController(text: category?['name'] as String? ?? '');
    final save = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        backgroundColor: Colors.white,
        title: t(category == null ? (parentId == null ? 'Ангилал нэмэх' : 'Дэд ангилал нэмэх') : 'Ангилал засах', 17, semi),
        content: Field(name, 'Нэр'),
        actions: [
          Btn('Болих', () => Navigator.pop(c, false), kind: Kind.plain, small: true),
          Btn('Хадгалах', () => Navigator.pop(c, true), small: true),
        ],
      ),
    );
    if (save == true && context.mounted) {
      await attempt(context, () => s.saveCategory(name.text, id: category?['id'] as int?, parentId: parentId ?? category?['parent_id'] as int?));
    }
  }

  Widget _menu(BuildContext context, Rec c, {bool parent = false}) {
    final s = Scope.of(context).services;
    return PopupMenuButton<String>(
      tooltip: '${c['name']} үйлдэл',
      color: Colors.white,
      icon: const Ic('ellipsis', size: 18, color: muted),
      onSelected: (v) async {
        if (v == 'edit') await _edit(context, category: c);
        if (v == 'sub' && context.mounted) await _edit(context, parentId: c['id'] as int);
        if (v == 'delete' && context.mounted && await confirm(context, '«${c['name']}» ангиллыг устгах уу?', 'Устгах') && context.mounted) {
          await attempt(context, () => s.deleteCategory(c['id'] as int));
        }
      },
      itemBuilder: (_) => [
        PopupMenuItem(value: 'edit', child: t('Засах', 13)),
        if (parent) PopupMenuItem(value: 'sub', child: t('Дэд ангилал нэмэх', 13)),
        PopupMenuItem(value: 'delete', child: t('Устгах', 13, FontWeight.w400, red)),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return Frame(children: [
      ..._adminHead(context, 'cats', 'Ангилал'),
      Load<List<Rec>>(
        future: s.categoryTiles(),
        builder: (context, all) {
          final top = all.where((c) => c['parent_id'] == null).toList();
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Row(children: [Expanded(child: t('Нийт ${all.length} ангилал', 12, FontWeight.w400, muted)), Btn('Ангилал нэмэх', () => _edit(context), icon: 'plus', small: true)]),
            gap(10),
            Panel(
              pad: const EdgeInsets.fromLTRB(16, 6, 6, 10),
              child: Column(children: [
                for (final (i, c) in top.indexed) ...[
                  if (i > 0) const Divider(height: 12, color: line),
                  Row(children: [
                    Bubble(categoryIcon(c['name'] as String), i, size: 34, radius: 10),
                    gap(12),
                    Expanded(
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        t(c['name'] as String, 14, bold),
                        t('${all.where((x) => x['parent_id'] == c['id']).length} дэд ангилал · ${c['goods']} бараа', 11, FontWeight.w400, muted),
                      ]),
                    ),
                    _menu(context, c, parent: true),
                  ]),
                  for (final sub in all.where((x) => x['parent_id'] == c['id']))
                    Padding(
                      padding: const EdgeInsets.only(left: 46),
                      child: SizedBox(
                        height: 36,
                        child: Row(children: [
                          Expanded(child: Text.rich(TextSpan(text: sub['name'] as String, style: ts(13), children: [TextSpan(text: '  · ${sub['goods']} бараа', style: ts(11, FontWeight.w400, muted))]))),
                          _menu(context, sub),
                        ]),
                      ),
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
