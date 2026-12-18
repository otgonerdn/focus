/// Django системийн харагдацыг (өнгө, карт, товч, хөвөгч цэс) давтсан нийтлэг виджетүүд.
library;

import 'package:flutter/material.dart';

import '../data/core.dart';
import '../data/services.dart';

const brand = Color(0xFF1860E8);
const tint = Color(0xFFE8F1FF);
const ink = Color(0xFF0B0D19);
const muted = Color(0xFF64748B);
const faint = Color(0xFF94A3B8);
const line = Color(0xFFE5EAF2);
const soft = Color(0xFFF8FAFC);
const page = Color(0xFFF4F7FC);
const green = Color(0xFF059669);
const amber = Color(0xFFC2560C);
const red = Color(0xFFDC2626);

ThemeData focusTheme() => ThemeData(
      useMaterial3: true,
      fontFamily: 'Roboto',
      colorScheme: ColorScheme.fromSeed(seedColor: brand).copyWith(primary: brand, surface: Colors.white),
      scaffoldBackgroundColor: page,
      textTheme: const TextTheme(bodyMedium: TextStyle(fontSize: 14, color: ink, height: 1.35)),
      snackBarTheme: const SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: Color(0xFF0B0D19),
        insetPadding: EdgeInsets.fromLTRB(14, 0, 14, 84),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(16))),
      ),
    );

TextStyle ts(double size, [FontWeight weight = FontWeight.w400, Color color = ink]) =>
    TextStyle(fontSize: size, fontWeight: weight, color: color, fontFeatures: const [FontFeature.tabularFigures()]);

Text t(String text, double size, [FontWeight weight = FontWeight.w400, Color color = ink, int? lines]) =>
    Text(text, style: ts(size, weight, color), maxLines: lines, overflow: lines == null ? null : TextOverflow.ellipsis);

const bold = FontWeight.w700;
const semi = FontWeight.w600;

Widget gap([double h = 12]) => SizedBox(height: h, width: h);

/// Django-гийн lucide дүрс.
class Ic extends StatelessWidget {
  const Ic(this.name, {super.key, this.size = 20, this.color = ink});
  final String name;
  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) => Image.asset('assets/icons/$name.png', width: size, height: size, color: color, filterQuality: FilterQuality.medium);
}

String categoryIcon(String name) => const {
      'Хувцас': 'shirt',
      'Гутал': 'footprints',
      'Цүнх, хэрэгсэл': 'handbag',
      'Гоо сайхан': 'sparkles',
      'Электроник': 'smartphone',
      'Гэр ахуй': 'house',
      'Хүнс': 'apple',
    }[name] ??
    'package';

/// Ангиллын дүрсний өнгө (дэвсгэр, зураас).
const tones = [
  (Color(0xFFE8F1FF), Color(0xFF1860E8)),
  (Color(0xFFE6F7EF), Color(0xFF059669)),
  (Color(0xFFFFF4D6), Color(0xFFB45309)),
  (Color(0xFFFFE8EE), Color(0xFFE11D48)),
  (Color(0xFFF0EAFF), Color(0xFF6D28D9)),
  (Color(0xFFE2F6FA), Color(0xFF0E7490)),
];

class Bubble extends StatelessWidget {
  const Bubble(this.icon, this.tone, {super.key, this.size = 40, this.radius});
  final String icon;
  final int tone;
  final double size;
  final double? radius;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(color: tones[tone % tones.length].$1, borderRadius: BorderRadius.circular(radius ?? size / 3)),
        child: Ic(icon, size: size * 0.45, color: tones[tone % tones.length].$2),
      );
}

/// Дугуй өнцөгтэй цагаан карт.
class Panel extends StatelessWidget {
  const Panel({super.key, required this.child, this.pad = const EdgeInsets.all(16), this.color = Colors.white, this.border = line, this.radius = 22, this.onTap, this.bottom = 12});
  final Widget child;
  final EdgeInsets pad;
  final Color color, border;
  final double radius, bottom;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Padding(
        padding: EdgeInsets.only(bottom: bottom),
        child: DecoratedBox(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(radius),
            boxShadow: const [BoxShadow(color: Color(0x0A0F172A), blurRadius: 18, offset: Offset(0, 6))],
          ),
          child: Material(
            color: color,
            clipBehavior: Clip.antiAlias,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius), side: BorderSide(color: border)),
            child: onTap == null
                ? Padding(padding: pad, child: child)
                : Semantics(container: true, button: true, child: InkWell(onTap: onTap, child: Padding(padding: pad, child: child))),
          ),
        ),
      );
}

enum Kind { filled, outline, plain, danger }

/// Бөөрөнхий товч.
class Btn extends StatelessWidget {
  const Btn(this.label, this.onPressed, {super.key, this.kind = Kind.filled, this.icon, this.small = false, this.wide = false, this.radius = 30});
  final String label;
  final VoidCallback? onPressed;
  final Kind kind;
  final String? icon;
  final bool small, wide;
  final double radius;

  @override
  Widget build(BuildContext context) {
    final (bg, fg, side) = switch (kind) {
      Kind.filled => (brand, Colors.white, brand),
      Kind.outline => (const Color(0xFFF3F8FF), brand, brand),
      Kind.plain => (Colors.white, const Color(0xFF334155), line),
      Kind.danger => (Colors.white, red, const Color(0xFFFECACA)),
    };
    return Semantics(
      container: true,
      button: true,
      label: label,
      excludeSemantics: true,
      child: Opacity(
        opacity: onPressed == null ? 0.45 : 1,
        child: Material(
          color: bg,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius), side: BorderSide(color: side)),
          child: InkWell(
            borderRadius: BorderRadius.circular(radius),
            onTap: onPressed,
            child: Padding(
              padding: EdgeInsets.symmetric(horizontal: small ? 14 : 18, vertical: small ? 7 : 13),
              child: Row(mainAxisSize: wide ? MainAxisSize.max : MainAxisSize.min, mainAxisAlignment: MainAxisAlignment.center, children: [
                if (icon != null) ...[Ic(icon!, size: small ? 14 : 17, color: fg), const SizedBox(width: 6)],
                Flexible(child: Text(label, textAlign: TextAlign.center, style: ts(small ? 12 : 14, bold, fg))),
              ]),
            ),
          ),
        ),
      ),
    );
  }
}

/// Дүрсэн товч.
class IcButton extends StatelessWidget {
  const IcButton(this.icon, this.label, this.onTap, {super.key, this.size = 21, this.color = const Color(0xFF334155), this.box = 40});
  final String icon, label;
  final VoidCallback? onTap;
  final double size, box;
  final Color color;

  @override
  Widget build(BuildContext context) => Semantics(
        container: true,
        button: true,
        label: label,
        excludeSemantics: true,
        child: InkResponse(
          onTap: onTap,
          radius: box / 2,
          child: SizedBox(width: box, height: box, child: Center(child: Opacity(opacity: onTap == null ? 0.35 : 1, child: Ic(icon, size: size, color: color)))),
        ),
      );
}

/// Гарчигтай оролтын талбар.
class Field extends StatelessWidget {
  const Field(this.controller, this.label, {super.key, this.hint, this.number = false, this.obscure = false, this.lines = 1, this.suffix, this.onSubmitted});
  final TextEditingController controller;
  final String label;
  final String? hint;
  final bool number, obscure;
  final int lines;
  final Widget? suffix;
  final ValueChanged<String>? onSubmitted;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (label.isNotEmpty) Padding(padding: const EdgeInsets.only(bottom: 5), child: t(label, 12, semi, const Color(0xFF475569))),
          Semantics(
            label: label.isEmpty ? hint : label,
            child: TextField(
              controller: controller,
              obscureText: obscure,
              maxLines: obscure ? 1 : lines,
              keyboardType: number ? TextInputType.number : (lines > 1 ? TextInputType.multiline : TextInputType.text),
              onSubmitted: onSubmitted,
              style: ts(14),
              decoration: inputStyle(hint, suffix: suffix),
            ),
          ),
        ]),
      );
}

InputDecoration inputStyle(String? hint, {Widget? suffix, Widget? prefix}) {
  OutlineInputBorder border(Color c) => OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: c));
  return InputDecoration(
    hintText: hint,
    hintStyle: ts(14, FontWeight.w400, faint),
    isDense: true,
    filled: true,
    fillColor: soft,
    suffixIcon: suffix,
    prefixIcon: prefix,
    contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
    enabledBorder: border(line),
    focusedBorder: border(brand),
  );
}

/// Сонголтын жагсаалт, гарчигтай.
class Pick<T> extends StatelessWidget {
  const Pick({super.key, required this.label, required this.value, required this.items, required this.onChanged, this.hint});
  final String label;
  final T? value;
  final List<(T, String)> items;
  final ValueChanged<T?> onChanged;
  final String? hint;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (label.isNotEmpty) Padding(padding: const EdgeInsets.only(bottom: 5), child: t(label, 12, semi, const Color(0xFF475569))),
          DropdownButtonFormField<T>(
            initialValue: value,
            isExpanded: true,
            style: ts(14),
            decoration: inputStyle(null),
            hint: hint == null ? null : t(hint!, 14, FontWeight.w400, faint),
            items: [for (final i in items) DropdownMenuItem(value: i.$1, child: Text(i.$2, overflow: TextOverflow.ellipsis))],
            onChanged: onChanged,
          ),
        ]),
      );
}

class Chip2 extends StatelessWidget {
  const Chip2(this.text, {super.key, this.color = brand, this.bg, this.size = 11});
  final String text;
  final Color color;
  final Color? bg;
  final double size;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
        decoration: BoxDecoration(color: bg ?? color.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(20)),
        child: t(text, size, semi, color),
      );
}

class Picture extends StatelessWidget {
  const Picture(this.url, {super.key, this.size, this.radius = 12, this.fit = BoxFit.cover});
  final String url;
  final double? size;
  final double radius;
  final BoxFit fit;

  @override
  Widget build(BuildContext context) {
    const empty = ColoredBox(color: Color(0xFFF1F5F9), child: Center(child: Ic('package', color: faint)));
    return ClipRRect(
      borderRadius: BorderRadius.circular(radius),
      child: SizedBox(
        width: size,
        height: size,
        child: url.isEmpty
            ? empty
            : Image.network(url, fit: fit, webHtmlElementStrategy: WebHtmlElementStrategy.fallback, errorBuilder: (_, _, _) => empty),
      ),
    );
  }
}

class StoreLogo extends StatelessWidget {
  const StoreLogo(this.path, {super.key, this.size = 48, this.name = ''});
  final String path, name;
  final double size;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        clipBehavior: Clip.antiAlias,
        alignment: Alignment.center,
        decoration: BoxDecoration(color: path.isEmpty ? tones[4].$1 : Colors.white, borderRadius: BorderRadius.circular(size / 3.2), border: Border.all(color: line)),
        child: path.isEmpty ? t(name.isEmpty ? '?' : name.substring(0, 1), size * 0.38, bold, tones[4].$2) : Image.asset(path, width: size, height: size, fit: BoxFit.cover),
      );
}

class Stars extends StatelessWidget {
  const Stars(this.rating, {super.key, this.count});
  final num rating;
  final int? count;

  @override
  Widget build(BuildContext context) => Row(mainAxisSize: MainAxisSize.min, children: [
        const Ic('star-fill', size: 12, color: Color(0xFFFBBF24)),
        const SizedBox(width: 3),
        t(rating.toStringAsFixed(1), 12, bold),
        if (count != null) t(' ($count)', 12, FontWeight.w400, muted),
      ]);
}

Widget heading(String text, {String? sub, Widget? trailing, double size = 20}) => Padding(
      padding: const EdgeInsets.only(top: 6, bottom: 12),
      child: Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            t(text, size, bold),
            if (sub != null) t(sub, 12, FontWeight.w400, muted),
          ]),
        ),
        ?trailing,
      ]),
    );

Widget moreLink(String text, VoidCallback onTap) => InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(mainAxisSize: MainAxisSize.min, children: [t(text, 13, semi, const Color(0xFF334155)), const Ic('chevron-right', size: 15, color: Color(0xFF334155))]),
      ),
    );

Widget pair(String a, String b, {bool strong = false, double size = 13}) => Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Expanded(child: t(a, strong ? size + 2 : size, strong ? bold : FontWeight.w400, strong ? ink : muted)),
        const SizedBox(width: 8),
        Flexible(child: Text(b, textAlign: TextAlign.right, style: ts(strong ? size + 3 : size, strong ? bold : FontWeight.w500, strong ? ink : const Color(0xFF334155)))),
      ]),
    );

const divider = Divider(height: 18, thickness: 1, color: line);

String date(Object? iso, {bool time = false}) {
  if (iso == null) return '';
  final s = iso as String;
  if (s.length < 10) return s;
  final d = s.substring(0, 10).replaceAll('-', '.');
  return time && s.length >= 16 ? '$d ${s.substring(11, 16)}' : d;
}

// ---------------------------------------------------------------- апп-ын төлөв

/// Нэвтрэлт, сонгосон цэс. Өөрчлөгдөхөд дэлгэцүүд шинэчлэгдэнэ.
class AppState extends ChangeNotifier {
  AppState(this.services);
  final Services services;
  Account? me;
  String tab = 'home';

  bool get isAdmin => me?.isAdmin ?? false;
  bool get isSeller => me?.sellerId != null;

  void go(String next) {
    tab = next;
    notifyListeners();
  }

  void signIn(Account a) {
    me = a;
    go(a.isAdmin ? 'dash' : (a.sellerId != null ? 'sdash' : 'home'));
  }

  void signOut() {
    me = null;
    go('home');
  }

  void changed() => notifyListeners();
}

class Scope extends InheritedNotifier<AppState> {
  const Scope({super.key, required AppState app, required super.child}) : super(notifier: app);
  static AppState of(BuildContext context) => context.dependOnInheritedWidgetOfExactType<Scope>()!.notifier!;
}

/// Өгөгдөл ачаалж байх үед эргэлдэгч харуулна. Дахин ачаалахад хуучнаа үлдээнэ.
class Load<T> extends StatelessWidget {
  const Load({super.key, required this.future, required this.builder});
  final Future<T> future;
  final Widget Function(BuildContext, T) builder;

  @override
  Widget build(BuildContext context) => FutureBuilder<T>(
        future: future,
        builder: (context, snap) {
          if (snap.hasError) return Padding(padding: const EdgeInsets.all(24), child: Text('${snap.error}'));
          if (!snap.hasData) return const Padding(padding: EdgeInsets.all(40), child: Center(child: CircularProgressIndicator()));
          return builder(context, snap.data as T);
        },
      );
}

/// Үйлдлийг гүйцэтгэж, алдааг хэрэглэгчид харуулна.
Future<bool> attempt(BuildContext context, Future<void> Function() action, {String? done}) async {
  final app = Scope.of(context);
  final messenger = ScaffoldMessenger.of(context);
  try {
    await action();
    if (done != null) {
      messenger
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(done), duration: const Duration(seconds: 2)));
    }
    app.changed();
    return true;
  } on ServiceError catch (e) {
    messenger
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(e.message)));
    return false;
  }
}

Future<bool> confirm(BuildContext context, String title, String yes) async =>
    await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        backgroundColor: Colors.white,
        title: t(title, 17, semi),
        actions: [
          Btn('Болих', () => Navigator.pop(c, false), kind: Kind.plain, small: true),
          Btn(yes, () => Navigator.pop(c, true), small: true),
        ],
      ),
    ) ??
    false;

void open(BuildContext context, Widget next) => Navigator.push(context, MaterialPageRoute(builder: (_) => next));

/// Цэсний хуудас руу шилжинэ.
void goTab(BuildContext context, String tab) {
  final app = Scope.of(context);
  Navigator.of(context).popUntil((r) => r.isFirst);
  app.go(tab);
}

// ---------------------------------------------------------------- хуудасны хүрээ

/// Толгой хэсэг, гүйдэг агуулга, хөвөгч доод цэс.
class Frame extends StatelessWidget {
  const Frame({super.key, required this.children, this.active = '', this.onSearch, this.onAccount, this.onCart});
  final List<Widget> children;
  final String active;
  final VoidCallback? onSearch, onAccount, onCart;

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final nav = app.isAdmin ? null : _items(app);
    return Scaffold(
      body: SafeArea(
        child: Column(children: [
          _Header(onSearch: onSearch, onAccount: onAccount, onCart: onCart),
          Expanded(
            child: Stack(children: [
              ListView(padding: EdgeInsets.fromLTRB(16, 14, 16, nav == null ? 24 : 96), children: children),
              if (nav != null) Positioned(left: 12, right: 12, bottom: 10, child: _NavBar(nav, active)),
            ]),
          ),
        ]),
      ),
    );
  }

  List<(String, String, String)> _items(AppState app) {
    if (app.isSeller) {
      return const [('sdash', 'layout-dashboard', 'Самбар'), ('products', 'package', 'Бараа'), ('sorders', 'truck', 'Захиалга'), ('shop', 'store', 'Тохиргоо'), ('menu', 'ellipsis', 'Цэс')];
    }
    return [
      ('home', 'house', 'Нүүр'),
      ('categories', 'layers', 'Ангилал'),
      ('cart', 'shopping-bag', 'Сагс'),
      if (app.me != null) ('orders', 'package', 'Захиалга'),
      ('profile', 'user', app.me == null ? 'Нэвтрэх' : 'Профайл'),
    ];
  }
}

class _Header extends StatelessWidget {
  const _Header({this.onSearch, this.onAccount, this.onCart});
  final VoidCallback? onSearch, onAccount, onCart;

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final back = Navigator.of(context).canPop();
    return Container(
      height: 58,
      padding: EdgeInsets.only(left: back ? 2 : 10, right: 8),
      decoration: const BoxDecoration(color: Colors.white, border: Border(bottom: BorderSide(color: line))),
      child: Row(children: [
        if (back) IcButton('chevron-left', 'Буцах', () => Navigator.pop(context)),
        Semantics(
          container: true,
          button: true,
          label: 'Focus нүүр',
          excludeSemantics: true,
          child: InkWell(
            onTap: () => goTab(context, app.isAdmin ? 'dash' : (app.isSeller ? 'sdash' : 'home')),
            child: Image.asset('assets/logo.png', height: 40),
          ),
        ),
        if (app.isSeller) Padding(padding: const EdgeInsets.only(left: 6), child: t('Борлуулагч', 11, semi, muted)),
        const Spacer(),
        if (app.isSeller) IcButton('menu', 'Цэс нээх', () => goTab(context, 'menu')),
        if (app.isAdmin) Btn('Гарах', () => goOut(context), kind: Kind.plain, icon: 'log-out', small: true),
        if (!app.isAdmin && !app.isSeller) ...[
          IcButton('search', 'Хайх', onSearch),
          if (app.me == null)
            IcButton('user', 'Нэвтрэх', onAccount)
          else
            Semantics(
              container: true,
              button: true,
              label: 'Профайл',
              excludeSemantics: true,
              child: InkResponse(
                onTap: () => goTab(context, 'profile'),
                child: SizedBox(
                  width: 40,
                  child: Center(
                    child: CircleAvatar(radius: 11, backgroundColor: brand, child: t(app.me!.name.substring(0, 1), 10, bold, Colors.white)),
                  ),
                ),
              ),
            ),
          Stack(clipBehavior: Clip.none, children: [
            IcButton('shopping-bag', 'Сагс нээх', onCart),
            if (app.me?.customerId != null)
              Positioned(
                right: 2,
                top: 2,
                child: FutureBuilder<int>(
                  future: app.services.cartCount(app.me!.customerId!),
                  builder: (_, s) => (s.data ?? 0) == 0 ? const SizedBox() : _Count(s.data!),
                ),
              ),
          ]),
        ],
      ]),
    );
  }
}

void goOut(BuildContext context) {
  final app = Scope.of(context);
  Navigator.of(context).popUntil((r) => r.isFirst);
  app.signOut();
}

class _Count extends StatelessWidget {
  const _Count(this.n);
  final int n;

  @override
  Widget build(BuildContext context) => Container(
        constraints: const BoxConstraints(minWidth: 16),
        height: 16,
        padding: const EdgeInsets.symmetric(horizontal: 4),
        alignment: Alignment.center,
        decoration: BoxDecoration(color: const Color(0xFFEF4444), borderRadius: BorderRadius.circular(8), border: Border.all(color: Colors.white, width: 1.5)),
        child: t('$n', 9, bold, Colors.white),
      );
}

/// Хөвөгч доод цэс: сонгосон нь цэнхэр бөөрөнхий, нэртэйгээ.
class _NavBar extends StatelessWidget {
  const _NavBar(this.items, this.active);
  final List<(String, String, String)> items;
  final String active;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(6),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.97),
          borderRadius: BorderRadius.circular(40),
          border: Border.all(color: line),
          boxShadow: const [BoxShadow(color: Color(0x330F172A), blurRadius: 28, spreadRadius: -8, offset: Offset(0, 10))],
        ),
        child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
          for (final (key, icon, label) in items)
            Semantics(
              container: true,
              button: true,
              selected: key == active,
              label: '$label цэс',
              excludeSemantics: true,
              child: InkWell(
                borderRadius: BorderRadius.circular(30),
                onTap: () => goTab(context, key),
                child: Container(
                  height: 44,
                  constraints: const BoxConstraints(minWidth: 44),
                  padding: EdgeInsets.symmetric(horizontal: key == active ? 14 : 0),
                  decoration: BoxDecoration(color: key == active ? brand : null, borderRadius: BorderRadius.circular(30)),
                  child: Row(mainAxisSize: MainAxisSize.min, mainAxisAlignment: MainAxisAlignment.center, children: [
                    Ic(icon, size: key == active ? 18 : 21, color: key == active ? Colors.white : muted),
                    if (key == active) ...[const SizedBox(width: 6), t(label, 12, bold, Colors.white)],
                  ]),
                ),
              ),
            ),
        ]),
      );
}

class Empty extends StatelessWidget {
  const Empty(this.text, {super.key, this.icon = 'package', this.action});
  final String text, icon;
  final Widget? action;

  @override
  Widget build(BuildContext context) => Panel(
        pad: const EdgeInsets.symmetric(horizontal: 24, vertical: 34),
        child: Column(children: [
          Bubble(icon, 0, size: 56, radius: 28),
          gap(),
          Text(text, textAlign: TextAlign.center, style: ts(14, FontWeight.w400, muted)),
          if (action != null) Padding(padding: const EdgeInsets.only(top: 14), child: action),
        ]),
      );
}

/// Доогуур зураастай таб.
class Tabs extends StatelessWidget {
  const Tabs(this.items, this.value, this.onChanged, {super.key});
  final List<(String, String, int?)> items;
  final String value;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(children: [
          for (final (key, label, count) in items)
            InkWell(
              onTap: () => onChanged(key),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
                decoration: BoxDecoration(border: Border(bottom: BorderSide(width: 2, color: key == value ? brand : Colors.transparent))),
                child: Row(children: [
                  t(label, 13, key == value ? bold : semi, key == value ? ink : muted),
                  if (count != null) t('  $count', 11, semi, key == value ? brand : muted),
                ]),
              ),
            ),
        ]),
      );
}
