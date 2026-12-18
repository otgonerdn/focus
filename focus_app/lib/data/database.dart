import 'dart:convert';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/services.dart' show rootBundle;
import 'package:sqflite/sqflite.dart';
import 'package:sqflite_common_ffi_web/sqflite_ffi_web.dart';

import 'core.dart';

/// SQLite-ийн бүтэц. Django-гийн моделиудтай нэг утгатай.
const schema = <String>[
  '''CREATE TABLE user(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
       full_name TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0)''',
  '''CREATE TABLE customer(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL UNIQUE REFERENCES user(id),
       phone TEXT NOT NULL UNIQUE, full_name TEXT NOT NULL, address TEXT NOT NULL DEFAULT '')''',
  '''CREATE TABLE seller(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL UNIQUE REFERENCES user(id),
       phone TEXT NOT NULL UNIQUE, full_name TEXT NOT NULL)''',
  '''CREATE TABLE store(id INTEGER PRIMARY KEY, seller_id INTEGER NOT NULL UNIQUE REFERENCES seller(id),
       name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', logo TEXT NOT NULL DEFAULT '',
       phone TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending',
       delivery_fee INTEGER NOT NULL DEFAULT 5000 CHECK(delivery_fee >= 0), created_at TEXT NOT NULL)''',
  '''CREATE TABLE category(id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES category(id),
       name TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0)''',
  '''CREATE TABLE product(id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL REFERENCES store(id),
       category_id INTEGER NOT NULL REFERENCES category(id), name TEXT NOT NULL,
       description TEXT NOT NULL DEFAULT '', price INTEGER NOT NULL CHECK(price > 0),
       stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0), image_url TEXT NOT NULL DEFAULT '',
       status TEXT NOT NULL DEFAULT 'active', sold INTEGER NOT NULL DEFAULT 0, search TEXT NOT NULL,
       created_at TEXT NOT NULL)''',
  '''CREATE TABLE stock_receipt(id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES product(id) ON DELETE CASCADE,
       store_id INTEGER NOT NULL REFERENCES store(id), quantity INTEGER NOT NULL CHECK(quantity > 0),
       note TEXT NOT NULL DEFAULT '', stock_after INTEGER NOT NULL, created_at TEXT NOT NULL)''',
  '''CREATE TABLE cart(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL UNIQUE REFERENCES customer(id))''',
  '''CREATE TABLE cart_item(id INTEGER PRIMARY KEY, cart_id INTEGER NOT NULL REFERENCES cart(id),
       product_id INTEGER NOT NULL REFERENCES product(id) ON DELETE CASCADE,
       quantity INTEGER NOT NULL CHECK(quantity > 0), UNIQUE(cart_id, product_id))''',
  '''CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customer(id),
       number TEXT NOT NULL UNIQUE, phone TEXT NOT NULL, address TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
       total_amount INTEGER NOT NULL, payment_status TEXT NOT NULL, payment_method TEXT NOT NULL,
       created_at TEXT NOT NULL)''',
  '''CREATE TABLE sub_order(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
       store_id INTEGER NOT NULL REFERENCES store(id), sub_total INTEGER NOT NULL, delivery_fee INTEGER NOT NULL,
       commission INTEGER NOT NULL, payout INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending')''',
  '''CREATE TABLE order_item(id INTEGER PRIMARY KEY, sub_order_id INTEGER NOT NULL REFERENCES sub_order(id),
       product_id INTEGER REFERENCES product(id) ON DELETE SET NULL, name TEXT NOT NULL,
       quantity INTEGER NOT NULL CHECK(quantity > 0), unit_price INTEGER NOT NULL)''',
  '''CREATE TABLE payment(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id),
       method TEXT NOT NULL, amount INTEGER NOT NULL, status TEXT NOT NULL, paid_at TEXT, reported_at TEXT)''',
  '''CREATE TABLE delivery(id INTEGER PRIMARY KEY, sub_order_id INTEGER NOT NULL UNIQUE REFERENCES sub_order(id),
       phone TEXT NOT NULL, address TEXT NOT NULL, fee INTEGER NOT NULL, shipped_at TEXT, delivered_at TEXT)''',
  '''CREATE TABLE review(id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES product(id) ON DELETE CASCADE,
       customer_id INTEGER NOT NULL REFERENCES customer(id), order_id INTEGER REFERENCES orders(id),
       rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), comment TEXT NOT NULL DEFAULT '',
       created_at TEXT NOT NULL, UNIQUE(order_id, product_id, customer_id))''',
  '''CREATE TABLE settings(id INTEGER PRIMARY KEY, bank_name TEXT NOT NULL, bank_account TEXT NOT NULL,
       bank_holder TEXT NOT NULL, commission_rate REAL NOT NULL)''',
];

/// Туршилтын Admin-ы нэвтрэх нэр. Нууц үг нь assets/seed.json доторх туршилтын нууц үг.
const demoAdmin = 'admin';

Future<Database> openAppDatabase({DatabaseFactory? factory, String path = 'focus.db', Map<String, dynamic>? seed}) async {
  factory ??= kIsWeb ? databaseFactoryFfiWeb : databaseFactory;
  seed ??= jsonDecode(await rootBundle.loadString('assets/seed.json')) as Map<String, dynamic>;
  final data = seed;
  return factory.openDatabase(
    path,
    options: OpenDatabaseOptions(
      version: 1,
      onConfigure: (db) => db.execute('PRAGMA foreign_keys = ON'),
      onCreate: (db, _) async {
        for (final sql in schema) {
          await db.execute(sql);
        }
        await seedDatabase(db, data);
      },
    ),
  );
}

Future<void> seedDatabase(Database db, Map<String, dynamic> seed) async {
  final hash = hashPassword(seed['demo_password'] as String);
  List<Map<String, dynamic>> rows(String key) => (seed[key] as List).cast<Map<String, dynamic>>();
  final batch = db.batch();
  var uid = 1;
  batch.insert('user', {'id': uid, 'username': demoAdmin, 'password': hash, 'full_name': 'Admin', 'is_admin': 1});
  final users = <String, int>{};
  int userFor(Map<String, dynamic> p) => users.putIfAbsent(p['phone'] as String, () {
        batch.insert('user', {'id': ++uid, 'username': p['phone'], 'password': hash, 'full_name': p['full_name']});
        return uid;
      });
  for (final s in rows('sellers')) {
    batch.insert('seller', {'id': s['id'], 'user_id': userFor(s), 'phone': s['phone'], 'full_name': s['full_name']});
  }
  for (final c in rows('customers')) {
    batch.insert('customer', {'id': c['id'], 'user_id': userFor(c), 'phone': c['phone'], 'full_name': c['full_name']});
  }
  // Эцэг ангиллыг эхэлж оруулна.
  final cats = rows('categories')..sort((a, b) => (a['parent_id'] == null ? 0 : 1) - (b['parent_id'] == null ? 0 : 1));
  for (final c in cats) {
    batch.insert('category', {'id': c['id'], 'parent_id': c['parent_id'], 'name': c['name'], 'sort': c['sort']});
  }
  for (final s in rows('stores')) {
    batch.insert('store', {
      for (final k in ['id', 'seller_id', 'name', 'description', 'phone', 'status', 'delivery_fee', 'created_at']) k: s[k],
      'logo': (s['logo'] as String).isEmpty ? '' : 'assets/logos/${(s['logo'] as String).split('/').last}',
    });
  }
  final storeName = {for (final s in rows('stores')) s['id']: s['name']};
  final catName = {for (final c in cats) c['id']: c['name']};
  for (final p in rows('products')) {
    batch.insert('product', {
      ...p,
      'search': '${p['name']} ${storeName[p['store_id']]} ${catName[p['category_id']]}'.toLowerCase(),
    });
  }
  for (final o in rows('orders')) {
    batch.insert('orders', o);
  }
  for (final x in rows('sub_orders')) {
    batch.insert('sub_order', x);
  }
  final productStore = {for (final p in rows('products')) p['id']: p['store_id']};
  for (final i in rows('order_items')) {
    batch.insert('order_item', {...i, 'product_id': productStore.containsKey(i['product_id']) ? i['product_id'] : null});
  }
  for (final p in rows('payments')) {
    batch.insert('payment', p);
  }
  for (final d in rows('deliveries')) {
    batch.insert('delivery', d);
  }
  for (final r in rows('receipts')) {
    if (productStore.containsKey(r['product_id'])) {
      batch.insert('stock_receipt', {...r, 'store_id': productStore[r['product_id']]});
    }
  }
  for (final r in rows('reviews')) {
    batch.insert('review', r);
  }
  final bank = rows('bank');
  batch.insert('settings', {
    'id': 1,
    'bank_name': bank.isEmpty ? '' : bank.first['bank_name'],
    'bank_account': bank.isEmpty ? '' : bank.first['bank_account'],
    'bank_holder': bank.isEmpty ? '' : bank.first['bank_holder'],
    'commission_rate': bank.isEmpty ? 2.5 : (bank.first['commission_rate'] as num).toDouble(),
  });
  await batch.commit(noResult: true);
}
