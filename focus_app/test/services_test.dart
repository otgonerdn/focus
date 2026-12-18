import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:focus_app/data/core.dart';
import 'package:focus_app/data/database.dart';
import 'package:focus_app/data/services.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Use case бүрийн гол дүрмийг санах ой дахь SQLite дээр шалгана.
void main() {
  late Services s;
  late String demoPassword;

  setUp(() async {
    sqfliteFfiInit();
    final seed = jsonDecode(File('assets/seed.json').readAsStringSync()) as Map<String, dynamic>;
    demoPassword = seed['demo_password'] as String;
    s = Services(await openAppDatabase(factory: databaseFactoryFfi, path: inMemoryDatabasePath, seed: seed));
  });
  tearDown(() => s.db.close());

  Future<int> buyer() async => (await s.register('90001111', 'Туршигч', 'secret12')).customerId!;

  Future<List<Rec>> twoShops() async {
    final all = await s.products(inStock: true);
    final first = all.first;
    return [first, all.firstWhere((p) => p['store_id'] != first['store_id'])];
  }

  Future<int> order(int me, String method) async {
    for (final p in await twoShops()) {
      await s.addToCart(me, p['id'] as int);
    }
    return s.placeOrder(me, phone: '90001111', address: 'СБД 1-р хороо', method: method);
  }

  test('UC1 нэр, дэлгүүрээр хайна', () async {
    final all = await s.products();
    expect(all, isNotEmpty);
    final found = await s.products(q: (all.first['name'] as String).toUpperCase());
    expect(found.map((p) => p['id']), contains(all.first['id']));
  });

  test('UC2 бүртгүүлж нэвтэрнэ, давхардсан дугаарыг татгалзана', () async {
    await buyer();
    expect((await s.login('9000 1111', 'secret12')).name, 'Туршигч');
    expect(() => s.login('90001111', 'буруу-үг'), throwsA(isA<ServiceError>()));
    await expectLater(s.register('90001111', 'Өөр', 'secret12'), throwsA(isA<ServiceError>()));
  });

  test('UC3 сагсны тоо үлдэгдлээс хэтрэхгүй', () async {
    final me = await buyer();
    final p = (await s.products(inStock: true)).first;
    await s.addToCart(me, p['id'] as int, 100000);
    expect((await s.cart(me)).single.lines.single['quantity'], p['stock']);
    await s.setQuantity(me, p['id'] as int, 0);
    expect(await s.cart(me), isEmpty);
  });

  test('UC4 захиалга дэлгүүрээр хуваагдаж, үлдэгдэл хасагдана', () async {
    final me = await buyer();
    final picked = await twoShops();
    final id = await order(me, 'transfer');
    final subs = await s.subOrders(id);
    expect(subs.length, 2);
    final total = subs.fold<int>(0, (a, x) => a + (x['sub_total'] as int) + (x['delivery_fee'] as int));
    expect((await s.order(id))['total_amount'], total);
    expect((await s.product(picked.first['id'] as int))!['stock'], (picked.first['stock'] as int) - 1);
    expect(await s.cart(me), isEmpty);
  });

  test('UC5 цуцлахад үлдэгдэл буцна', () async {
    final me = await buyer();
    final picked = await twoShops();
    final id = await order(me, 'transfer');
    await s.cancelOrder(id);
    expect((await s.product(picked.first['id'] as int))!['stock'], picked.first['stock']);
    await expectLater(s.confirmTransfer(id), throwsA(isA<ServiceError>()));
  });

  test('UC15, UC6, 6a: баталгаажуулж, хүлээн авч, нэг удаа үнэлнэ', () async {
    final me = await buyer();
    final picked = await twoShops();
    final id = await order(me, 'transfer');
    await expectLater(s.confirmReceived((await s.subOrders(id)).first['id'] as int), throwsA(isA<ServiceError>()));
    await s.reportTransfer(id);
    await s.confirmTransfer(id);
    expect((await s.product(picked.first['id'] as int))!['sold'], (picked.first['sold'] as int) + 1);
    for (final sub in await s.subOrders(id)) {
      await s.confirmReceived(sub['id'] as int);
    }
    final pid = (await s.reviewable(me, id)).first['product_id'] as int;
    await s.submitReview(me, id, pid, 5, 'Сайн');
    await expectLater(s.submitReview(me, id, pid, 4, ''), throwsA(isA<ServiceError>()));
  });

  test('UC6 бэлнээр: бүх дэлгүүрээс авахад төлөгдсөн болно', () async {
    final me = await buyer();
    final id = await order(me, 'cod');
    for (final sub in await s.subOrders(id)) {
      await s.confirmReceived(sub['id'] as int);
    }
    expect((await s.order(id))['payment_status'], PayStatus.paid);
  });

  test('UC7-UC10, UC11, UC14: дэлгүүр нээж, бараа нэмж, үнэ, орлого', () async {
    final seller = await s.register('90002222', 'Борлуулагч', 'secret12', storeName: 'Шинэ дэлгүүр');
    final sid = seller.storeId!;
    final cat = (await s.leafCategories()).first['id'] as int;
    await s.saveProduct(sid, name: 'Туршилтын бараа', categoryId: cat, price: 1000, stock: 2);
    expect(await s.products(q: 'туршилтын'), isEmpty, reason: 'баталгаажаагүй дэлгүүр харагдахгүй');
    await s.setStoreStatus(sid, StoreStatus.active);
    final pid = (await s.products(q: 'туршилтын')).single['id'] as int;
    await s.setPrice(sid, pid, 1500);
    await s.receiveStock(sid, pid, 3, 'нэмэлт');
    final p = (await s.product(pid))!;
    expect([p['price'], p['stock']], [1500, 5]);
    expect((await s.receipts(sid)).single['stock_after'], 5);
    expect(await s.storeOrders(sid), isEmpty);
    expect(await s.deleteProduct(sid, pid), isTrue);
    await s.setStoreStatus(sid, StoreStatus.blocked);
    await expectLater(s.setStoreStatus(sid, StoreStatus.active), throwsA(isA<ServiceError>()));
  });

  test('UC12, UC13: ангиллын дүрэм ба статистик', () async {
    await s.saveCategory('Туршилт');
    final top = (await s.categories()).firstWhere((c) => c['name'] == 'Туршилт')['id'] as int;
    await s.saveCategory('Дэд', parentId: top);
    await expectLater(s.deleteCategory(top), throwsA(isA<ServiceError>()));
    final before = (await s.stats())['sales'] as int;
    final id = await order(await buyer(), 'transfer');
    await s.confirmTransfer(id);
    expect((await s.stats())['sales'] as int, greaterThan(before));
    expect((await s.login('admin', demoPassword)).isAdmin, isTrue);
  });
}
