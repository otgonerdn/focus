/// Зочны дэлгэцүүд: нүүр, ангилал, бараа хайх (UC1), дэлгүүр, бараа, нэвтрэх (UC2).
library;

import 'package:flutter/material.dart';

import '../data/core.dart';
import '../data/services.dart';
import 'buyer.dart';
import 'widgets.dart';

/// Зочин, хэрэглэгчийн хуудасны хүрээ: толгойн товчнууд холбогдсон.
class ShopFrame extends StatelessWidget {
  const ShopFrame({super.key, required this.children, this.active = ''});
  final List<Widget> children;
  final String active;

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    return Frame(
      active: active,
      onSearch: () => open(context, const CatalogPage()),
      onAccount: () => open(context, const AuthPage()),
      onCart: () => goTab(context, app.me == null ? 'cart' : 'cart'),
      children: children,
    );
  }
}

/// Нэвтрээгүй бол нэвтрэх хуудас нээж, нэвтэрсэн бол сагсанд нэмнэ.
Future<bool> addToCart(BuildContext context, int productId, [int qty = 1]) async {
  final app = Scope.of(context);
  final id = app.me?.customerId;
  if (id == null) {
    open(context, const AuthPage());
    return false;
  }
  return attempt(context, () => app.services.addToCart(id, productId, qty), done: 'Бараа сагсанд нэмэгдлээ.');
}

class ProductCard extends StatelessWidget {
  const ProductCard(this.p, {super.key});
  final Rec p;

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final sold = (p['stock'] as int) < 1;
    final rating = p['rating'] as num?;
    return Semantics(
      container: true,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        AspectRatio(
          aspectRatio: 4 / 5,
          child: Container(
            foregroundDecoration: BoxDecoration(borderRadius: BorderRadius.circular(20), border: Border.all(color: line)),
            child: Stack(fit: StackFit.expand, children: [
              Semantics(
                container: true,
                button: true,
                label: p['name'] as String,
                child: InkWell(onTap: () => open(context, ProductPage(p['id'] as int)), child: Picture(p['image_url'] as String, radius: 20)),
              ),
              if (sold) const Positioned(left: 8, top: 8, child: Chip2('Дууссан', color: Colors.white, bg: Color(0xFF334155))),
              Positioned(
                left: 7,
                bottom: 9,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                  decoration: BoxDecoration(color: Colors.white.withValues(alpha: 0.96), borderRadius: BorderRadius.circular(20)),
                  child: t(money(p['price'] as int), 12, bold),
                ),
              ),
              if (!app.isSeller && !app.isAdmin)
                Positioned(
                  right: 7,
                  bottom: 7,
                  child: Semantics(
                    container: true,
                    button: true,
                    label: 'Сагсанд нэмэх: ${p['name']}',
                    excludeSemantics: true,
                    child: Material(
                      color: sold ? faint : brand,
                      shape: const CircleBorder(),
                      child: InkWell(
                        customBorder: const CircleBorder(),
                        onTap: sold ? null : () => addToCart(context, p['id'] as int),
                        child: const SizedBox(width: 34, height: 34, child: Center(child: Ic('plus', size: 17, color: Colors.white))),
                      ),
                    ),
                  ),
                ),
            ]),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(4, 7, 4, 0),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            SizedBox(height: 36, child: t(p['name'] as String, 13, semi, ink, 2)),
            const SizedBox(height: 2),
            Row(children: [
              Flexible(child: t(p['store_name'] as String, 11, FontWeight.w400, muted, 1)),
              const SizedBox(width: 3),
              const Ic('badge-check', size: 11, color: brand),
              const Spacer(),
              if (rating != null) Stars(rating),
            ]),
          ]),
        ),
      ]),
    );
  }
}

class ProductGrid extends StatelessWidget {
  const ProductGrid(this.products, {super.key});
  final List<Rec> products;

  @override
  Widget build(BuildContext context) => LayoutBuilder(builder: (context, box) {
        final width = (box.maxWidth - 10) / 2;
        return GridView.builder(
          shrinkWrap: true,
          padding: EdgeInsets.zero,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 2, mainAxisSpacing: 14, crossAxisSpacing: 10, mainAxisExtent: width * 1.25 + 64),
          itemCount: products.length,
          itemBuilder: (context, i) => ProductCard(products[i]),
        );
      });
}

// ---------------------------------------------------------------- нүүр

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return ShopFrame(active: 'home', children: [
      Load<(List<Rec>, List<Rec>, List<(Rec, List<String>)>, List<Rec>)>(
        future: () async {
          return (
            await s.products(inStock: true, limit: 1),
            await s.categoryTiles(),
            await s.rankedStores(),
            await s.products(inStock: true, sort: 'new', limit: 10),
          );
        }(),
        builder: (context, data) {
          final (hero, categories, shops, newest) = data;
          final top = categories.where((c) => c['parent_id'] == null && (c['goods'] as int) > 0).toList();
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            _Hero(hero.isEmpty ? '' : hero.first['image_url'] as String),
            gap(18),
            heading('Ангиллаар үзэх', trailing: moreLink('Бүх ангилал', () => goTab(context, 'categories'))),
            SizedBox(
              height: 112,
              child: ListView(scrollDirection: Axis.horizontal, children: [
                for (var i = 0; i < top.length; i++) _CategoryTile(top[i], i),
              ]),
            ),
            gap(12),
            heading('Онцлох дэлгүүрүүд', sub: 'Админаар баталгаажсан борлуулагчид'),
            for (final (shop, thumbs) in shops) _ShopCard(shop, thumbs),
            gap(8),
            heading('Шинэ бараа', sub: 'Сүүлд нэмэгдсэн', trailing: moreLink('Бүгдийг үзэх', () => open(context, const CatalogPage(sort: 'new')))),
            ProductGrid(newest),
            gap(24),
            const _Steps(),
          ]);
        },
      ),
    ]);
  }
}

class _Hero extends StatelessWidget {
  const _Hero(this.image);
  final String image;

  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(26),
        child: Container(
          height: 196,
          color: brand,
          child: Stack(children: [
            Positioned(right: 0, top: 0, bottom: 0, width: 170, child: Picture(image, radius: 0)),
            const Positioned(
              right: 40,
              top: 0,
              bottom: 0,
              width: 130,
              child: DecoratedBox(decoration: BoxDecoration(gradient: LinearGradient(colors: [brand, Color(0x001860E8)]))),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(22, 22, 0, 18),
              child: SizedBox(
                width: 220,
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.center, children: [
                  t('Баталгаажсан дэлгүүрүүд · Нэгдсэн захиалга', 11, semi, Colors.white),
                  gap(8),
                  t('Хүссэн бараагаа нэг дороос', 22, bold, Colors.white),
                  gap(14),
                  Btn('Бараа үзэх  →', () => open(context, const CatalogPage()), kind: Kind.plain),
                ]),
              ),
            ),
          ]),
        ),
      );
}

class _CategoryTile extends StatelessWidget {
  const _CategoryTile(this.c, this.tone);
  final Rec c;
  final int tone;

  @override
  Widget build(BuildContext context) {
    final sample = c['sample'] as String?;
    final icon = categoryIcon(c['name'] as String);
    return Semantics(
      container: true,
      button: true,
      label: c['name'] as String,
      excludeSemantics: true,
      child: InkWell(
        onTap: () => open(context, CatalogPage(categoryId: c['id'] as int)),
        child: SizedBox(
          width: 96,
          child: Column(children: [
            SizedBox(
              width: 80,
              height: 80,
              child: Stack(children: [
                Container(
                  padding: const EdgeInsets.all(3),
                  decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle, boxShadow: [BoxShadow(color: Color(0x1F0F172A), blurRadius: 8, offset: Offset(0, 3))]),
                  child: sample == null ? Bubble(icon, tone, size: 74, radius: 37) : Picture(sample, size: 74, radius: 37),
                ),
                if (sample != null)
                  Positioned(
                    right: 0,
                    bottom: 0,
                    child: Container(
                      padding: const EdgeInsets.all(2),
                      decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
                      child: Bubble(icon, tone, size: 24, radius: 12),
                    ),
                  ),
              ]),
            ),
            gap(6),
            t(c['name'] as String, 11, bold, ink, 1),
          ]),
        ),
      ),
    );
  }
}

class _ShopCard extends StatelessWidget {
  const _ShopCard(this.shop, this.thumbs);
  final Rec shop;
  final List<String> thumbs;

  @override
  Widget build(BuildContext context) {
    final rating = shop['rating'] as num?;
    final more = (shop['goods'] as int) - thumbs.length;
    return Semantics(
      container: true,
      button: true,
      label: 'Дэлгүүрээр зочлох: ${shop['name']}',
      child: Panel(
        onTap: () => open(context, StorePage(shop['id'] as int)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            StoreLogo(shop['logo'] as String, name: shop['name'] as String),
            gap(12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [Flexible(child: t(shop['name'] as String, 15, bold, ink, 1)), gap(4), const Ic('badge-check', size: 15, color: brand)]),
                Row(children: [if (rating != null) ...[Stars(rating), t(' · ', 12, FontWeight.w400, muted)], t('${shop['goods']} бараа', 12, FontWeight.w400, muted)]),
              ]),
            ),
            t('Зочлох', 13, semi, brand),
            gap(2),
            const Ic('arrow-right', size: 14, color: brand),
          ]),
          gap(10),
          t((shop['description'] as String).isEmpty ? 'Олон төрлийн бараа' : shop['description'] as String, 12, FontWeight.w400, muted, 1),
          gap(10),
          Row(children: [
            for (var i = 0; i < 3; i++) ...[
              if (i > 0) const SizedBox(width: 8),
              Expanded(
                child: AspectRatio(
                  aspectRatio: 1,
                  child: i >= thumbs.length
                      ? const SizedBox()
                      : Stack(fit: StackFit.expand, children: [
                          Picture(thumbs[i]),
                          if (i == thumbs.length - 1 && more > 0)
                            DecoratedBox(
                              decoration: BoxDecoration(color: const Color(0x990F172A), borderRadius: BorderRadius.circular(12)),
                              child: Center(child: t('+$more', 14, bold, Colors.white)),
                            ),
                        ]),
                ),
              ),
            ],
          ]),
        ]),
      ),
    );
  }
}

class _Steps extends StatelessWidget {
  const _Steps();

  @override
  Widget build(BuildContext context) => Column(children: [
        for (final (i, step) in const [
          ('search', 'Хайж үзэх', 'Ангилал, үнээр шүүж, хайлтаар бараагаа ол.'),
          ('shopping-bag', 'Сагслах', 'Олон дэлгүүрийн барааг нэг сагсанд хий.'),
          ('truck', 'Захиалах', 'Хаяг, төлбөрийн хэлбэрээ сонгоод захиалгаа өг.'),
          ('star', 'Хүлээн авах', 'Бараагаа авснаа баталгаажуулж, үнэлгээ бич.'),
        ].indexed)
          Padding(
            padding: const EdgeInsets.only(bottom: 14),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Bubble(step.$1, i, size: 40, radius: 20),
              gap(12),
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(step.$2, 14, bold), t(step.$3, 12, FontWeight.w400, muted)])),
            ]),
          ),
      ]);
}

// ---------------------------------------------------------------- ангилал

class CategoriesPage extends StatefulWidget {
  const CategoriesPage({super.key});
  @override
  State<CategoriesPage> createState() => _CategoriesPageState();
}

class _CategoriesPageState extends State<CategoriesPage> {
  int? selected;

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return ShopFrame(active: 'categories', children: [
      heading('Ангилал'),
      Load<List<Rec>>(
        future: s.categoryTiles(),
        builder: (context, all) {
          final top = all.where((c) => c['parent_id'] == null && (c['goods'] as int) > 0).toList();
          if (top.isEmpty) return const Empty('Ангилал алга.', icon: 'layers');
          final current = top.firstWhere((c) => c['id'] == selected, orElse: () => top.first);
          final tone = top.indexOf(current);
          final subs = all.where((c) => c['parent_id'] == current['id'] && (c['goods'] as int) > 0).toList();
          return Panel(
            pad: EdgeInsets.zero,
            child: IntrinsicHeight(
              child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Container(
                  width: 88,
                  color: soft,
                  child: Column(children: [
                    for (var i = 0; i < top.length; i++)
                      Semantics(
                        container: true,
                        button: true,
                        label: top[i]['name'] as String,
                        excludeSemantics: true,
                        child: InkWell(
                          onTap: () => setState(() => selected = top[i]['id'] as int),
                          child: Container(
                            width: 88,
                            padding: const EdgeInsets.symmetric(vertical: 11, horizontal: 6),
                            decoration: BoxDecoration(
                              color: top[i]['id'] == current['id'] ? Colors.white : null,
                              border: Border(left: BorderSide(width: 3, color: top[i]['id'] == current['id'] ? brand : Colors.transparent)),
                            ),
                            child: Column(children: [
                              Bubble(categoryIcon(top[i]['name'] as String), i, size: 34, radius: 11),
                              gap(5),
                              Text(top[i]['name'] as String,
                                  textAlign: TextAlign.center, style: ts(10.5, top[i]['id'] == current['id'] ? bold : FontWeight.w500, top[i]['id'] == current['id'] ? ink : muted)),
                            ]),
                          ),
                        ),
                      ),
                  ]),
                ),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      t(current['name'] as String, 17, bold),
                      t('${current['goods']} бараа', 11, FontWeight.w400, muted),
                      gap(14),
                      Wrap(spacing: 12, runSpacing: 16, children: [
                        _Sub('Бүгд', Bubble(categoryIcon(current['name'] as String), tone, size: 60, radius: 30),
                            () => open(context, CatalogPage(categoryId: current['id'] as int))),
                        for (final c in subs)
                          _Sub(c['name'] as String, Picture(c['sample'] as String? ?? '', size: 60, radius: 30),
                              () => open(context, CatalogPage(categoryId: c['id'] as int))),
                      ]),
                    ]),
                  ),
                ),
              ]),
            ),
          );
        },
      ),
    ]);
  }
}

class _Sub extends StatelessWidget {
  const _Sub(this.name, this.picture, this.onTap);
  final String name;
  final Widget picture;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Semantics(
        container: true,
        button: true,
        label: name,
        excludeSemantics: true,
        child: InkWell(
          onTap: onTap,
          child: SizedBox(width: 68, child: Column(children: [picture, gap(6), Text(name, textAlign: TextAlign.center, style: ts(11, semi))])),
        ),
      );
}

// ---------------------------------------------------------------- бараа хайх

class CatalogPage extends StatefulWidget {
  const CatalogPage({super.key, this.categoryId, this.sort = 'popular'});
  final int? categoryId;
  final String sort;

  @override
  State<CatalogPage> createState() => _CatalogPageState();
}

class _CatalogPageState extends State<CatalogPage> {
  late int? category = widget.categoryId;
  late String sort = widget.sort;
  final search = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return ShopFrame(active: 'categories', children: [
      Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: TextField(
          controller: search,
          style: ts(14),
          textInputAction: TextInputAction.search,
          onSubmitted: (_) => setState(() {}),
          decoration: inputStyle('Бараа, дэлгүүр хайх', prefix: const Padding(padding: EdgeInsets.all(12), child: Ic('search', size: 17, color: faint))),
        ),
      ),
      GoodsList(
        title: 'Бүх бараа',
        query: search.text,
        categoryId: category,
        sort: sort,
        onSort: (v) => setState(() => sort = v),
        onCategory: (v) => setState(() => category = v),
        services: s,
      ),
    ]);
  }
}

/// Гарчиг, «Шүүлт», эрэмбэ, барааны тор.
class GoodsList extends StatefulWidget {
  const GoodsList({super.key, required this.title, required this.services, this.query = '', this.categoryId, this.storeId, this.sort = 'popular', required this.onSort, this.onCategory});
  final String title, query, sort;
  final int? categoryId, storeId;
  final Services services;
  final ValueChanged<String> onSort;
  final ValueChanged<int?>? onCategory;

  @override
  State<GoodsList> createState() => _GoodsListState();
}

class _GoodsListState extends State<GoodsList> {
  final min = TextEditingController(), max = TextEditingController();
  bool inStock = false;

  Future<void> filter() async {
    final categories = await widget.services.categories();
    if (!mounted) return;
    int? category = widget.categoryId;
    var stock = inStock;
    final apply = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.white,
      builder: (sheet) => StatefulBuilder(
        builder: (sheet, set) => Padding(
          padding: EdgeInsets.fromLTRB(18, 16, 18, 18 + MediaQuery.of(sheet).viewInsets.bottom),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            t('Шүүлт', 17, bold),
            gap(),
            if (widget.onCategory != null)
              Pick<int?>(
                label: 'Ангилал',
                value: category,
                items: [
                  (null, 'Бүх ангилал'),
                  for (final c in categories) (c['id'] as int, '${c['parent_id'] == null ? '' : '    '}${c['name']}'),
                ],
                onChanged: (v) => category = v,
              ),
            Row(children: [
              Expanded(child: Field(min, 'Үнэ, доод (₮)', number: true)),
              gap(10),
              Expanded(child: Field(max, 'Үнэ, дээд (₮)', number: true)),
            ]),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: t('Зөвхөн үлдэгдэлтэй', 14), value: stock, onChanged: (v) => set(() => stock = v)),
            Btn('Харуулах', () => Navigator.pop(sheet, true), wide: true),
          ]),
        ),
      ),
    );
    if (apply == true) {
      setState(() => inStock = stock);
      widget.onCategory?.call(category);
    }
  }

  @override
  Widget build(BuildContext context) => Load<List<Rec>>(
        future: widget.services.products(
            q: widget.query,
            categoryId: widget.categoryId,
            storeId: widget.storeId,
            min: int.tryParse(min.text),
            max: int.tryParse(max.text),
            inStock: inStock,
            sort: widget.sort),
        builder: (context, products) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(crossAxisAlignment: CrossAxisAlignment.baseline, textBaseline: TextBaseline.alphabetic, children: [
            t(widget.title, 19, bold),
            gap(8),
            t('${products.length} бараа', 12, FontWeight.w400, muted),
          ]),
          gap(10),
          Row(children: [
            Btn('Шүүлт', filter, kind: Kind.plain, icon: 'sliders-horizontal', small: true),
            gap(8),
            PopupMenuButton<String>(
              tooltip: 'Эрэмбэ',
              color: Colors.white,
              onSelected: widget.onSort,
              itemBuilder: (_) => [for (final e in Services.sorts.entries) PopupMenuItem(value: e.key, child: t(e.value.$1, 13))],
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: line)),
                child: Row(children: [t(Services.sorts[widget.sort]!.$1, 12, bold), gap(6), const Ic('chevron-down', size: 14)]),
              ),
            ),
          ]),
          gap(12),
          if (products.isEmpty) const Empty('Тохирох бараа олдсонгүй.', icon: 'search') else ProductGrid(products),
        ]),
      );
}

// ---------------------------------------------------------------- дэлгүүр

class StorePage extends StatefulWidget {
  const StorePage(this.id, {super.key});
  final int id;
  @override
  State<StorePage> createState() => _StorePageState();
}

class _StorePageState extends State<StorePage> {
  String sort = 'popular';

  @override
  Widget build(BuildContext context) {
    final s = Scope.of(context).services;
    return ShopFrame(active: 'categories', children: [
      Load<Rec>(
        future: s.storePage(widget.id),
        builder: (context, st) {
          final rating = st['rating'] as num?;
          return Panel(
            pad: const EdgeInsets.all(18),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              StoreLogo(st['logo'] as String, size: 68, name: st['name'] as String),
              gap(14),
              Wrap(spacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
                t(st['name'] as String, 22, bold),
                if (st['status'] == StoreStatus.active) const Chip2('Баталгаажсан', color: green),
              ]),
              t((st['description'] as String).isEmpty ? 'Олон төрлийн бараа' : st['description'] as String, 13, FontWeight.w400, muted),
              divider,
              Wrap(spacing: 18, runSpacing: 8, children: [
                if (rating == null) t('☆ Үнэлгээ алга', 13, FontWeight.w400, muted) else Stars(rating),
                t('${st['goods']} бараа', 13),
                t('Хүргэлт ${money(st['delivery_fee'] as int)}', 13),
              ]),
            ]),
          );
        },
      ),
      gap(6),
      GoodsList(title: 'Дэлгүүрийн бараа', services: s, storeId: widget.id, sort: sort, onSort: (v) => setState(() => sort = v)),
      gap(16),
      t('Олон дэлгүүрээс авсан ч нэг удаа төлнө, дэлгүүр бүр тусдаа хүргэнэ.', 11, FontWeight.w400, muted),
    ]);
  }
}

// ---------------------------------------------------------------- бараа

class ProductPage extends StatefulWidget {
  const ProductPage(this.id, {super.key});
  final int id;
  @override
  State<ProductPage> createState() => _ProductPageState();
}

class _ProductPageState extends State<ProductPage> {
  int qty = 1;

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final s = app.services;
    final canBuy = !app.isSeller && !app.isAdmin;
    return ShopFrame(children: [
      Load<(Rec, List<Rec>, Rec, List<Rec>)>(
        future: () async {
          final p = (await s.product(widget.id))!;
          final similar = await s.products(categoryId: p['category_id'] as int, limit: 5);
          return (p, await s.reviews(widget.id), await s.storePage(p['store_id'] as int), similar.where((x) => x['id'] != widget.id).take(4).toList());
        }(),
        builder: (context, data) {
          final (p, reviews, store, similar) = data;
          final stock = p['stock'] as int;
          final rating = p['rating'] as num?;
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                AspectRatio(
                  aspectRatio: 1.25,
                  child: Container(
                    decoration: BoxDecoration(color: soft, borderRadius: BorderRadius.circular(16), border: Border.all(color: line)),
                    padding: const EdgeInsets.all(6),
                    child: Picture(p['image_url'] as String, fit: BoxFit.contain),
                  ),
                ),
                gap(16),
                t(p['name'] as String, 19, bold),
                gap(8),
                InkWell(
                  onTap: () => open(context, StorePage(p['store_id'] as int)),
                  child: Row(children: [
                    StoreLogo(store['logo'] as String, size: 28, name: store['name'] as String),
                    gap(8),
                    t(p['store_name'] as String, 13, bold),
                    gap(4),
                    const Ic('badge-check', size: 14, color: brand),
                    t('  · ${store['goods']} бараа', 12, FontWeight.w400, muted),
                    const Ic('chevron-right', size: 13, color: muted),
                  ]),
                ),
                gap(12),
                Align(
                  alignment: Alignment.centerLeft,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    decoration: BoxDecoration(color: page, borderRadius: BorderRadius.circular(14)),
                    child: Row(mainAxisSize: MainAxisSize.min, children: [
                      t(money(p['price'] as int), 22, bold),
                      gap(14),
                      if (rating == null) t('Үнэлгээ алга', 11, FontWeight.w400, muted) else Stars(rating, count: p['reviews'] as int),
                    ]),
                  ),
                ),
                gap(12),
                Row(children: [SizedBox(width: 90, child: t('Хүргэлт', 13, FontWeight.w400, muted)), t('${money(p['delivery_fee'] as int)} · 24–48 цагт', 13)]),
                gap(12),
                Row(children: [
                  SizedBox(width: 90, child: t('Тоо ширхэг', 13, FontWeight.w400, muted)),
                  Stepper2(qty, onMinus: qty > 1 ? () => setState(() => qty--) : null, onPlus: qty < stock ? () => setState(() => qty++) : null),
                  gap(12),
                  t(stock > 0 ? 'Үлдэгдэл: $stock ш' : 'Дууссан', 11, semi, stock > 0 ? green : red),
                ]),
                if (canBuy) ...[
                  gap(16),
                  Row(children: [
                    Expanded(child: Btn('Сагсанд нэмэх', stock < 1 ? null : () => addToCart(context, widget.id, qty), kind: Kind.outline)),
                    gap(8),
                    Expanded(
                      child: Btn(
                          'Шууд авах',
                          stock < 1
                              ? null
                              : () async {
                                  if (await addToCart(context, widget.id, qty) && context.mounted) open(context, const CheckoutPage());
                                }),
                    ),
                  ]),
                  if (app.me == null) ...[gap(10), t('Сагс бүртгэлтэй хэрэглэгчид ажиллана: товч дарахад нэвтэрч үргэлжлүүлнэ.', 11, FontWeight.w400, muted)],
                ],
                divider,
                t((p['description'] as String).isEmpty ? 'Тайлбар оруулаагүй.' : p['description'] as String, 13, FontWeight.w400, const Color(0xFF334155)),
              ]),
            ),
            Panel(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Row(children: [t('Үнэлгээ', 14, bold), t('  (${reviews.length})', 12, FontWeight.w400, muted)]),
                gap(8),
                if (reviews.isEmpty) t('Одоогоор үнэлгээ алга. Бараагаа хүлээн авсан хэрэглэгч үнэлгээ бичнэ.', 13, FontWeight.w400, muted),
                for (final r in reviews)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Row(children: [
                        t(r['full_name'] as String, 13, semi),
                        gap(8),
                        for (var i = 1; i <= 5; i++) Ic('star-fill', size: 11, color: i <= (r['rating'] as int) ? const Color(0xFFFBBF24) : line),
                        const Spacer(),
                        t(date(r['created_at']), 11, FontWeight.w400, faint),
                      ]),
                      if ((r['comment'] as String).isNotEmpty) t(r['comment'] as String, 13, FontWeight.w400, const Color(0xFF475569)),
                    ]),
                  ),
              ]),
            ),
            if (similar.isNotEmpty) ...[heading('Төстэй бараа', size: 15), ProductGrid(similar)],
          ]);
        },
      ),
    ]);
  }
}

/// «− 1 +» тоо сонгогч.
class Stepper2 extends StatelessWidget {
  const Stepper2(this.value, {super.key, this.onMinus, this.onPlus});
  final int value;
  final VoidCallback? onMinus, onPlus;

  @override
  Widget build(BuildContext context) => Container(
        decoration: BoxDecoration(color: soft, borderRadius: BorderRadius.circular(12), border: Border.all(color: line)),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          IcButton('minus', 'Хасах', onMinus, size: 14, box: 32),
          SizedBox(width: 20, child: Center(child: t('$value', 13, bold))),
          IcButton('plus', 'Нэмэх', onPlus, size: 14, box: 32),
        ]),
      );
}

// ---------------------------------------------------------------- нэвтрэх, бүртгүүлэх

/// UC2: бүртгүүлэх ба нэвтрэх. Дэлгүүр нээх (борлуулагч) нь эндээс эхэлнэ.
class AuthPage extends StatefulWidget {
  const AuthPage({super.key});
  @override
  State<AuthPage> createState() => _AuthPageState();
}

class _AuthPageState extends State<AuthPage> {
  String mode = 'login'; // login, register, seller
  bool hidden = true;
  final phone = TextEditingController(), name = TextEditingController(), password = TextEditingController(), store = TextEditingController();

  Future<void> submit() async {
    final app = Scope.of(context);
    final nav = Navigator.of(context);
    Account? account;
    final ok = await attempt(context, () async {
      account = mode == 'login'
          ? await app.services.login(phone.text, password.text)
          : await app.services.register(phone.text, name.text, password.text, storeName: mode == 'seller' ? store.text : null);
    });
    if (ok && mounted) {
      nav.popUntil((r) => r.isFirst);
      app.signIn(account!);
    }
  }

  Widget _switch(String key, String label) => Expanded(
        child: Semantics(
          container: true,
          button: true,
          label: '$label таб',
          excludeSemantics: true,
          child: InkWell(
            onTap: () => setState(() => mode = key),
            child: Container(
              padding: const EdgeInsets.symmetric(vertical: 9),
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: mode == key ? Colors.white : null,
                borderRadius: BorderRadius.circular(24),
                boxShadow: mode == key ? const [BoxShadow(color: Color(0x1A0F172A), blurRadius: 6)] : null,
              ),
              child: t(label, 13, bold, mode == key ? ink : muted),
            ),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final seller = mode == 'seller';
    final register = mode != 'login';
    return Scaffold(
      body: SafeArea(
        child: ListView(padding: const EdgeInsets.all(16), children: [
          Panel(
            radius: 24,
            pad: const EdgeInsets.fromLTRB(22, 26, 22, 20),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Center(child: Image.asset('assets/logo.png', height: 58)),
              gap(20),
              if (seller)
                t('Борлуулагчийн төв', 12, bold, brand)
              else
                Container(
                  padding: const EdgeInsets.all(4),
                  decoration: BoxDecoration(color: page, borderRadius: BorderRadius.circular(28)),
                  child: Row(children: [_switch('login', 'Нэвтрэх'), _switch('register', 'Бүртгүүлэх')]),
                ),
              gap(seller ? 6 : 20),
              Text.rich(
                TextSpan(
                  text: seller ? 'Дэлгүүрээ ' : (register ? 'Шинэ бүртгэл ' : 'Тавтай '),
                  children: [TextSpan(text: seller ? 'нээгээрэй' : (register ? 'үүсгэх' : 'морил'), style: ts(25, bold, brand))],
                ),
                style: ts(25, bold),
              ),
              gap(8),
              t(
                  seller
                      ? 'Эхлээд дэлгүүрээ үүсгээд, дараа нь бараагаа нэмнэ үү. Админ баталгаажуулсны дараа дэлгүүр харагдана.'
                      : (register ? 'Утасны дугаараар бүртгүүлж, сагс болон захиалгаа нэг дор үзээрэй.' : 'Утасны дугаар болон нууц үгээ оруулна уу.'),
                  13,
                  FontWeight.w400,
                  muted),
              gap(18),
              if (register) Field(name, 'Нэр', hint: 'Болд'),
              Field(phone, 'Утасны дугаар', hint: '9911 2233'),
              Field(password, 'Нууц үг',
                  hint: register ? 'Хамгийн багадаа 6 тэмдэгт' : '••••••',
                  obscure: hidden,
                  onSubmitted: (_) => submit(),
                  suffix: IcButton(hidden ? 'eye' : 'eye-off', 'Нууц үг харах', () => setState(() => hidden = !hidden), size: 17, color: muted)),
              if (seller) Field(store, 'Дэлгүүрийн нэр', hint: 'Urban Style'),
              gap(4),
              Btn(seller ? 'Дэлгүүр нээх' : (register ? 'Бүртгүүлэх' : 'Нэвтрэх'), submit, wide: true),
              gap(14),
              Semantics(
                container: true,
                button: true,
                label: seller ? 'Бүртгэлтэй юу? Нэвтрэх' : 'Борлуулагч уу? Дэлгүүр нээх',
                excludeSemantics: true,
                onTap: () => setState(() => mode = seller ? 'login' : 'seller'),
                child: InkWell(
                  onTap: () => setState(() => mode = seller ? 'login' : 'seller'),
                  child: Text.rich(
                    TextSpan(text: seller ? 'Бүртгэлтэй юу? ' : 'Борлуулагч уу? ', children: [TextSpan(text: seller ? 'Нэвтрэх' : 'Дэлгүүр нээх', style: ts(12, bold, brand))]),
                    textAlign: TextAlign.center,
                    style: ts(12, FontWeight.w400, muted),
                  ),
                ),
              ),
            ]),
          ),
          gap(10),
          Center(child: Btn('Нүүр хуудас руу буцах', () => goTab(context, 'home'), kind: Kind.plain, icon: 'chevron-left', small: true)),
          gap(8),
          Center(child: TextButton(onPressed: () => open(context, const AdminLoginPage()), child: t('Админ нэвтрэх', 12, semi, muted))),
        ]),
      ),
    );
  }
}

// ---------------------------------------------------------------- профайл

class ProfilePage extends StatelessWidget {
  const ProfilePage({super.key});

  @override
  Widget build(BuildContext context) {
    final me = Scope.of(context).me;
    return ShopFrame(active: 'profile', children: [
      if (me == null)
        Empty('Захиалга өгөхийн тулд нэвтэрнэ үү.', icon: 'user', action: Btn('Нэвтрэх / Бүртгүүлэх', () => open(context, const AuthPage())))
      else ...[
        ProfileCard(me.name, me.phone),
        Panel(
          onTap: () => goTab(context, 'orders'),
          child: Row(children: [const Ic('truck', size: 18, color: brand), gap(10), Expanded(child: t('Миний захиалга', 14, semi)), const Ic('chevron-right', size: 16, color: muted)]),
        ),
      ],
    ]);
  }
}

class ProfileCard extends StatelessWidget {
  const ProfileCard(this.name, this.phone, {super.key});
  final String name, phone;

  @override
  Widget build(BuildContext context) => Panel(
        child: Row(children: [
          const Bubble('user', 0, size: 52, radius: 26),
          gap(14),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [t(name, 16, bold), t(phone, 12, FontWeight.w400, muted)])),
          Btn('Гарах', () => goOut(context), kind: Kind.plain, icon: 'log-out', small: true, radius: 10),
        ]),
      );
}

/// Платформын админы нэвтрэх хуудас.
class AdminLoginPage extends StatefulWidget {
  const AdminLoginPage({super.key});
  @override
  State<AdminLoginPage> createState() => _AdminLoginPageState();
}

class _AdminLoginPageState extends State<AdminLoginPage> {
  final username = TextEditingController(), password = TextEditingController();
  bool hidden = true;

  Future<void> submit() async {
    final app = Scope.of(context);
    final nav = Navigator.of(context);
    Account? account;
    final ok = await attempt(context, () async {
      account = await app.services.login(username.text, password.text);
      if (!account!.isAdmin) throw ServiceError('Энэ хуудсаар зөвхөн Admin нэвтэрнэ.');
    });
    if (ok && mounted) {
      nav.popUntil((r) => r.isFirst);
      app.signIn(account!);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: SafeArea(
          child: ListView(padding: const EdgeInsets.all(16), children: [
            Panel(
              radius: 24,
              pad: const EdgeInsets.fromLTRB(22, 26, 22, 22),
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Center(child: Image.asset('assets/logo.png', height: 58)),
                gap(20),
                t('Платформын админ', 12, bold, brand),
                gap(6),
                Text.rich(TextSpan(text: 'Админ ', style: ts(25, bold), children: [TextSpan(text: 'нэвтрэх', style: ts(25, bold, brand))])),
                gap(8),
                t('Дэлгүүр баталгаажуулах, ангилал, борлуулалтын статистик.', 13, FontWeight.w400, muted),
                gap(18),
                Field(username, 'Нэвтрэх нэр', hint: 'admin'),
                Field(password, 'Нууц үг',
                    hint: '••••••',
                    obscure: hidden,
                    onSubmitted: (_) => submit(),
                    suffix: IcButton(hidden ? 'eye' : 'eye-off', 'Нууц үг харах', () => setState(() => hidden = !hidden), size: 17, color: muted)),
                Btn('Нэвтрэх', submit, wide: true),
              ]),
            ),
            gap(10),
            Center(child: Btn('Нүүр хуудас руу буцах', () => goTab(context, 'home'), kind: Kind.plain, icon: 'chevron-left', small: true)),
          ]),
        ),
      );
}
