import 'package:flutter/material.dart';

import 'data/database.dart';
import 'data/services.dart';
import 'ui/admin.dart';
import 'ui/buyer.dart';
import 'ui/guest.dart';
import 'ui/seller.dart';
import 'ui/widgets.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final services = Services(await openAppDatabase());
  runApp(FocusApp(app: AppState(services)));
}

class FocusApp extends StatelessWidget {
  const FocusApp({super.key, required this.app});
  final AppState app;

  @override
  Widget build(BuildContext context) {
    return Scope(
      app: app,
      child: MaterialApp(
        title: 'Focus',
        debugShowCheckedModeBanner: false,
        theme: focusTheme(),
        // Компьютер, вэб дээр ч утасны өргөнөөр харуулна.
        builder: (context, child) => ColoredBox(
          color: const Color(0xFFDDE1E8),
          child: Center(child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 430), child: child)),
        ),
        home: const Shell(),
      ),
    );
  }
}

/// Оролцогч ба сонгосон цэснээс хамаарч үндсэн дэлгэцийг харуулна.
class Shell extends StatelessWidget {
  const Shell({super.key});

  @override
  Widget build(BuildContext context) {
    final app = Scope.of(context);
    final Widget screen;
    if (app.isAdmin) {
      screen = app.tab == 'cats' ? const AdminCategories() : const AdminHome();
    } else if (app.isSeller) {
      screen = switch (app.tab) {
        'products' => const SellerProducts(),
        'sorders' => const SellerOrders(),
        'shop' => const SellerStore(),
        'menu' => const SellerMenu(),
        _ => const SellerHome(),
      };
    } else {
      screen = switch (app.tab) {
        'categories' => const CategoriesPage(),
        'cart' => const CartPage(),
        'orders' => const OrdersPage(),
        'profile' => const ProfilePage(),
        _ => const HomePage(),
      };
    }
    return KeyedSubtree(key: ValueKey('${app.me?.userId}-${app.tab}'), child: screen);
  }
}
