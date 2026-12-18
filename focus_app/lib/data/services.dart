import 'dart:math';

import 'package:sqflite/sqflite.dart';

import 'core.dart';

typedef Rec = Map<String, Object?>;

String _now() => DateTime.now().toIso8601String();

/// Нэвтэрсэн хэрэглэгч.
class Account {
  Account({required this.userId, required this.name, required this.phone, this.isAdmin = false, this.customerId, this.sellerId, this.storeId});
  final int userId;
  final String name, phone;
  final bool isAdmin;
  final int? customerId, sellerId, storeId;
}

/// Сагсны нэг дэлгүүрийн хэсэг.
class ShopGroup {
  ShopGroup(this.storeId, this.storeName, this.deliveryFee);
  final int storeId;
  final String storeName;
  final int deliveryFee;
  final List<Rec> lines = [];
  int get goods => lines.fold(0, (s, l) => s + (l['price'] as int) * (l['quantity'] as int));
  int get total => goods + deliveryFee;
}

/// «Миний захиалга»-ын нэг карт. [tab]: pay, receive, review эсвэл хоосон.
class OrderCard {
  OrderCard(this.order, this.subs, this.goods, this.tab);
  final Rec order;
  final List<Rec> subs, goods;
  final String? tab;
}

class Services {
  Services(this.db);
  final Database db;

  Future<Rec?> _one(DatabaseExecutor x, String sql, [List<Object?>? args]) async {
    final r = await x.rawQuery(sql, args);
    return r.isEmpty ? null : r.first;
  }

  // ------------------------------------------------------------ UC2 бүртгүүлэх, нэвтрэх

  Future<Account?> _account(int userId) async {
    final r = await _one(db, '''SELECT u.id, u.username, u.full_name, u.is_admin, c.id AS customer_id, s.id AS seller_id, st.id AS store_id
        FROM user u LEFT JOIN customer c ON c.user_id = u.id LEFT JOIN seller s ON s.user_id = u.id
        LEFT JOIN store st ON st.seller_id = s.id WHERE u.id = ?''', [userId]);
    if (r == null) return null;
    return Account(
      userId: userId,
      name: r['full_name'] as String,
      phone: r['username'] as String,
      isAdmin: r['is_admin'] == 1,
      customerId: r['customer_id'] as int?,
      sellerId: r['seller_id'] as int?,
      storeId: r['store_id'] as int?,
    );
  }

  Future<Account> reload(Account a) async => (await _account(a.userId))!;

  Future<Account> login(String username, String password) async {
    final name = username.trim() == 'admin' ? 'admin' : normalizePhone(username);
    final u = await _one(db, 'SELECT id, password FROM user WHERE username = ?', [name]);
    if (u == null || !checkPassword(password, u['password'] as String)) {
      throw ServiceError('Утасны дугаар эсвэл нууц үг буруу байна.');
    }
    return (await _account(u['id'] as int))!;
  }

  /// [storeName] өгвөл борлуулагч болж дэлгүүр нээнэ (UC7), өгөхгүй бол хэрэглэгч (UC2).
  Future<Account> register(String phone, String fullName, String password, {String? storeName}) async {
    final p = normalizePhone(phone);
    final name = fullName.trim();
    if (!isValidPhone(p)) throw ServiceError('8 оронтой утасны дугаар оруулна уу');
    if (name.isEmpty) throw ServiceError('Нэрээ оруулна уу.');
    if (password.length < 6) throw ServiceError('Нууц үг 6-аас доошгүй тэмдэгттэй байна.');
    if (storeName != null && storeName.trim().isEmpty) throw ServiceError('Дэлгүүрийн нэрээ оруулна уу.');
    final uid = await db.transaction((t) async {
      if (await _one(t, 'SELECT 1 FROM user WHERE username = ?', [p]) != null) {
        throw ServiceError('Энэ дугаараар бүртгэл үүссэн байна. Нэвтэрнэ үү.');
      }
      final uid = await t.insert('user', {'username': p, 'password': hashPassword(password), 'full_name': name});
      if (storeName == null) {
        await t.insert('customer', {'user_id': uid, 'phone': p, 'full_name': name});
      } else {
        final sid = await t.insert('seller', {'user_id': uid, 'phone': p, 'full_name': name});
        await t.insert('store', {'seller_id': sid, 'name': storeName.trim(), 'phone': p, 'created_at': _now()});
      }
      return uid;
    });
    return (await _account(uid))!;
  }

  // ------------------------------------------------------------ UC1 бараа хайх, үзэх

  static const sorts = {
    'popular': ('Эрэлттэй', 'p.sold DESC'),
    'new': ('Шинэ', 'p.created_at DESC'),
    'price_asc': ('Хямд нь эхэндээ', 'p.price ASC'),
    'price_desc': ('Үнэтэй нь эхэндээ', 'p.price DESC'),
    'rating': ('Үнэлгээ өндөр', 'rating IS NULL, rating DESC'),
  };

  static const _productCols = '''p.*, s.name AS store_name, s.delivery_fee,
      (SELECT AVG(rating) FROM review r WHERE r.product_id = p.id) AS rating,
      (SELECT COUNT(*) FROM review r WHERE r.product_id = p.id) AS reviews''';

  Future<List<Rec>> products({String q = '', int? categoryId, int? storeId, int? min, int? max, bool inStock = false, String sort = 'popular', int limit = 200}) {
    final where = ["p.status = 'active'", "s.status = 'active'"];
    final args = <Object?>[];
    if (q.trim().isNotEmpty) {
      where.add('p.search LIKE ?');
      args.add('%${q.trim().toLowerCase()}%');
    }
    if (categoryId != null) {
      where.add('p.category_id IN (SELECT id FROM category WHERE id = ? OR parent_id = ?)');
      args.addAll([categoryId, categoryId]);
    }
    if (storeId != null) {
      where.add('p.store_id = ?');
      args.add(storeId);
    }
    if (min != null) {
      where.add('p.price >= ?');
      args.add(min);
    }
    if (max != null) {
      where.add('p.price <= ?');
      args.add(max);
    }
    if (inStock) where.add('p.stock > 0');
    final order = (sorts[sort] ?? sorts['popular']!).$2;
    return db.rawQuery('SELECT $_productCols FROM product p JOIN store s ON s.id = p.store_id '
        'WHERE ${where.join(' AND ')} ORDER BY $order, p.id DESC LIMIT $limit', args);
  }

  Future<Rec?> product(int id) => _one(db, 'SELECT $_productCols FROM product p JOIN store s ON s.id = p.store_id WHERE p.id = ?', [id]);

  Future<List<Rec>> reviews(int productId) => db.rawQuery(
      'SELECT r.*, c.full_name FROM review r JOIN customer c ON c.id = r.customer_id WHERE r.product_id = ? ORDER BY r.created_at DESC', [productId]);

  Future<List<Rec>> categories() => db.query('category', orderBy: 'sort, name');

  Future<List<Rec>> openStores() => db.rawQuery('''SELECT s.*, (SELECT COUNT(*) FROM product p WHERE p.store_id = s.id AND p.status = 'active') AS goods
      FROM store s WHERE s.status = 'active' ORDER BY goods DESC''');

  // ------------------------------------------------------------ UC3 сагс

  Future<int> _cartId(DatabaseExecutor x, int customerId) async {
    final c = await _one(x, 'SELECT id FROM cart WHERE customer_id = ?', [customerId]);
    return c != null ? c['id'] as int : await x.insert('cart', {'customer_id': customerId});
  }

  /// Сагсанд нэмнэ. Тоо ширхэг үлдэгдлээс хэтрэхгүй.
  Future<void> addToCart(int customerId, int productId, [int qty = 1]) => db.transaction((t) async {
        final p = await _one(t, "SELECT p.stock FROM product p JOIN store s ON s.id = p.store_id WHERE p.id = ? AND p.status = 'active' AND s.status = 'active'", [productId]);
        if (p == null) throw ServiceError('Энэ бараа худалдаанд алга.');
        final cart = await _cartId(t, customerId);
        final old = await _one(t, 'SELECT id, quantity FROM cart_item WHERE cart_id = ? AND product_id = ?', [cart, productId]);
        final want = min((old?['quantity'] as int? ?? 0) + qty, p['stock'] as int);
        if (want < 1) throw ServiceError('Барааны үлдэгдэл дууссан байна.');
        if (old == null) {
          await t.insert('cart_item', {'cart_id': cart, 'product_id': productId, 'quantity': want});
        } else {
          await t.update('cart_item', {'quantity': want}, where: 'id = ?', whereArgs: [old['id']]);
        }
      });

  /// 0 өгвөл мөрийг хасна.
  Future<void> setQuantity(int customerId, int productId, int qty) async {
    final cart = await _cartId(db, customerId);
    if (qty <= 0) {
      await db.delete('cart_item', where: 'cart_id = ? AND product_id = ?', whereArgs: [cart, productId]);
    } else {
      await db.rawUpdate('UPDATE cart_item SET quantity = MIN(?, (SELECT stock FROM product WHERE id = ?)) WHERE cart_id = ? AND product_id = ?',
          [qty, productId, cart, productId]);
    }
  }

  Future<List<ShopGroup>> cart(int customerId) async {
    final rows = await db.rawQuery('''SELECT i.product_id, i.quantity, p.name, p.price, p.stock, p.image_url, p.store_id,
          s.name AS store_name, s.delivery_fee
        FROM cart_item i JOIN cart c ON c.id = i.cart_id JOIN product p ON p.id = i.product_id JOIN store s ON s.id = p.store_id
        WHERE c.customer_id = ? ORDER BY s.name, i.id''', [customerId]);
    final groups = <int, ShopGroup>{};
    for (final r in rows) {
      groups
          .putIfAbsent(r['store_id'] as int, () => ShopGroup(r['store_id'] as int, r['store_name'] as String, r['delivery_fee'] as int))
          .lines
          .add(r);
    }
    return groups.values.toList();
  }

  // ------------------------------------------------------------ UC4 бараа захиалах (4a хаяг, 4b төлбөр)

  Future<Rec> settings() async => (await db.query('settings', limit: 1)).first;

  Future<Rec> customer(int id) async => (await db.query('customer', where: 'id = ?', whereArgs: [id])).first;

  /// Захиалгыг дэлгүүр бүрээр хувааж, үлдэгдлийг нэг гүйлгээнд хасна.
  Future<int> placeOrder(int customerId, {required String phone, required String address, String note = '', required String method}) {
    final p = normalizePhone(phone);
    if (!isValidPhone(p)) throw ServiceError('Утасны дугаар 8 оронтой байх ёстой.');
    if (address.trim().isEmpty) throw ServiceError('Хүргэлтийн хаягаа оруулна уу.');
    if (method != 'transfer' && method != 'cod') throw ServiceError('Төлбөрийн хэлбэрээ зөв сонгоно уу.');
    return db.transaction((t) async {
      final set = await _one(t, 'SELECT * FROM settings');
      if (method == 'transfer' && (set!['bank_account'] as String).isEmpty) {
        throw ServiceError('Платформын данс тохируулагдаагүй байна.');
      }
      final rows = await t.rawQuery('''SELECT i.product_id, i.quantity, p.name, p.price, p.stock, p.status, p.store_id,
            s.status AS store_status, s.delivery_fee
          FROM cart_item i JOIN cart c ON c.id = i.cart_id JOIN product p ON p.id = i.product_id JOIN store s ON s.id = p.store_id
          WHERE c.customer_id = ?''', [customerId]);
      if (rows.isEmpty) throw ServiceError('Сагс хоосон байна.');
      final perStore = <int, List<Rec>>{};
      for (final r in rows) {
        if (r['status'] != 'active' || r['store_status'] != 'active') {
          throw ServiceError('Сагсан дахь зарим бараа худалдаанаас хасагдсан байна.');
        }
        if ((r['quantity'] as int) > (r['stock'] as int)) {
          throw ServiceError('«${r['name']}» барааны үлдэгдэл хүрэлцэхгүй байна (үлдсэн: ${r['stock']}).');
        }
        perStore.putIfAbsent(r['store_id'] as int, () => []).add(r);
      }
      final orderId = await t.insert('orders', {
        'customer_id': customerId,
        'number': await _newNumber(t),
        'phone': p,
        'address': address.trim(),
        'note': note.trim(),
        'total_amount': 0,
        'payment_status': method == 'cod' ? PayStatus.cod : PayStatus.pending,
        'payment_method': method,
        'created_at': _now(),
      });
      var total = 0;
      for (final e in perStore.entries) {
        final goods = e.value.fold<int>(0, (s, r) => s + (r['price'] as int) * (r['quantity'] as int));
        final fee = e.value.first['delivery_fee'] as int;
        final commission = (goods * (set!['commission_rate'] as num) / 100).round();
        final sub = await t.insert('sub_order', {
          'order_id': orderId,
          'store_id': e.key,
          'sub_total': goods,
          'delivery_fee': fee,
          'commission': commission,
          'payout': goods - commission + fee,
        });
        await t.insert('delivery', {'sub_order_id': sub, 'phone': p, 'address': address.trim(), 'fee': fee});
        for (final r in e.value) {
          await t.insert('order_item', {
            'sub_order_id': sub,
            'product_id': r['product_id'],
            'name': r['name'],
            'quantity': r['quantity'],
            'unit_price': r['price'],
          });
          await t.rawUpdate('UPDATE product SET stock = stock - ? WHERE id = ?', [r['quantity'], r['product_id']]);
        }
        total += goods + fee;
      }
      await t.update('orders', {'total_amount': total}, where: 'id = ?', whereArgs: [orderId]);
      await t.insert('payment', {
        'order_id': orderId,
        'method': method,
        'amount': total,
        'status': method == 'cod' ? PayStatus.cod : PayStatus.pending,
      });
      await t.rawDelete('DELETE FROM cart_item WHERE cart_id = (SELECT id FROM cart WHERE customer_id = ?)', [customerId]);
      await t.update('customer', {'address': address.trim()}, where: 'id = ?', whereArgs: [customerId]);
      return orderId;
    });
  }

  Future<List<Rec>> myOrders(int customerId) => db.rawQuery('''SELECT o.*, p.reported_at,
      (SELECT COUNT(*) FROM sub_order s WHERE s.order_id = o.id) AS shops
      FROM orders o JOIN payment p ON p.order_id = o.id WHERE o.customer_id = ? ORDER BY o.id DESC''', [customerId]);

  Future<Rec> order(int id) async =>
      (await db.rawQuery('SELECT o.*, p.reported_at FROM orders o JOIN payment p ON p.order_id = o.id WHERE o.id = ?', [id])).first;

  Future<List<Rec>> subOrders(int orderId) => db.rawQuery(
      'SELECT so.*, s.name AS store_name FROM sub_order so JOIN store s ON s.id = so.store_id WHERE so.order_id = ? ORDER BY so.id', [orderId]);

  Future<List<Rec>> items(int subOrderId) => db.rawQuery(
      'SELECT i.*, p.image_url FROM order_item i LEFT JOIN product p ON p.id = i.product_id WHERE i.sub_order_id = ? ORDER BY i.id', [subOrderId]);

  /// Дансаар шилжүүлснээ мэдэгдэх.
  Future<void> reportTransfer(int orderId) async {
    final n = await db.rawUpdate('''UPDATE payment SET reported_at = ? WHERE order_id = ? AND method = 'transfer' AND status = 'pending' ''',
        [_now(), orderId]);
    if (n == 0) throw ServiceError('Энэ захиалгад шилжүүлгийн мэдэгдэл өгөх боломжгүй.');
  }

  // ------------------------------------------------------------ UC5 захиалга цуцлах

  Future<void> cancelOrder(int orderId) => db.transaction((t) async {
        final o = (await _one(t, 'SELECT payment_status FROM orders WHERE id = ?', [orderId]))!;
        final status = o['payment_status'];
        if (status == PayStatus.paid) throw ServiceError('Төлөгдсөн захиалгыг цуцлах боломжгүй.');
        if (status == PayStatus.failed) return;
        if (status == PayStatus.cod &&
            await _one(t, "SELECT 1 FROM sub_order WHERE order_id = ? AND status != 'pending'", [orderId]) != null) {
          throw ServiceError('Баглаж эхэлсэн захиалгыг цуцлах боломжгүй.');
        }
        await t.rawUpdate('''UPDATE product SET stock = stock + (SELECT COALESCE(SUM(i.quantity), 0) FROM order_item i
              JOIN sub_order so ON so.id = i.sub_order_id WHERE so.order_id = ? AND i.product_id = product.id)
            WHERE id IN (SELECT i.product_id FROM order_item i JOIN sub_order so ON so.id = i.sub_order_id WHERE so.order_id = ?)''',
            [orderId, orderId]);
        await t.update('orders', {'payment_status': PayStatus.failed}, where: 'id = ?', whereArgs: [orderId]);
        await t.update('payment', {'status': PayStatus.failed}, where: 'order_id = ?', whereArgs: [orderId]);
        await t.update('sub_order', {'status': SubStatus.cancelled}, where: 'order_id = ?', whereArgs: [orderId]);
      });

  // ------------------------------------------------------------ UC6 хүлээн авсныг баталгаажуулах (6a үнэлэх)

  Future<void> _bookSale(DatabaseExecutor t, int subOrderId) => t.rawUpdate(
      '''UPDATE product SET sold = sold + (SELECT SUM(quantity) FROM order_item WHERE sub_order_id = ? AND product_id = product.id)
         WHERE id IN (SELECT product_id FROM order_item WHERE sub_order_id = ?)''',
      [subOrderId, subOrderId]);

  Future<void> confirmReceived(int subOrderId) => db.transaction((t) async {
        final r = await _one(t, '''SELECT so.status, so.order_id, o.payment_status, o.payment_method FROM sub_order so
            JOIN orders o ON o.id = so.order_id WHERE so.id = ?''', [subOrderId]);
        if (r == null || !PayStatus.live.contains(r['payment_status']) || r['status'] == SubStatus.completed || r['status'] == SubStatus.cancelled) {
          throw ServiceError('Энэ захиалгыг одоо хүлээн авсан гэж тэмдэглэх боломжгүй.');
        }
        await t.update('sub_order', {'status': SubStatus.completed}, where: 'id = ?', whereArgs: [subOrderId]);
        await t.rawUpdate('UPDATE delivery SET shipped_at = COALESCE(shipped_at, ?), delivered_at = ? WHERE sub_order_id = ?',
            [_now(), _now(), subOrderId]);
        if (r['payment_method'] != 'cod') return;
        await _bookSale(t, subOrderId);
        final open = await _one(t, "SELECT 1 FROM sub_order WHERE order_id = ? AND status NOT IN ('completed','cancelled')", [r['order_id']]);
        if (open == null) {
          await t.update('orders', {'payment_status': PayStatus.paid}, where: 'id = ?', whereArgs: [r['order_id']]);
          await t.update('payment', {'status': PayStatus.paid, 'paid_at': _now()}, where: 'order_id = ?', whereArgs: [r['order_id']]);
        }
      });

  /// Хүлээн авсан, хараахан үнэлээгүй бараанууд.
  Future<List<Rec>> reviewable(int customerId, int orderId) => db.rawQuery('''SELECT DISTINCT i.product_id, i.name FROM order_item i
      JOIN sub_order so ON so.id = i.sub_order_id JOIN orders o ON o.id = so.order_id
      WHERE o.id = ? AND o.customer_id = ? AND o.payment_status IN ('paid','cod') AND so.status = 'completed' AND i.product_id IS NOT NULL
        AND NOT EXISTS (SELECT 1 FROM review r WHERE r.order_id = o.id AND r.product_id = i.product_id AND r.customer_id = o.customer_id)''',
      [orderId, customerId]);

  Future<void> submitReview(int customerId, int orderId, int productId, int rating, String comment) async {
    if (rating < 1 || rating > 5) throw ServiceError('Үнэлгээ 1–5 хооронд байх ёстой.');
    if (comment.trim().length > 500) throw ServiceError('Сэтгэгдэл 500 тэмдэгтээс хэтрэхгүй байх ёстой.');
    final allowed = await reviewable(customerId, orderId);
    if (!allowed.any((r) => r['product_id'] == productId)) {
      throw ServiceError('Зөвхөн хүлээн авсан барааг нэг удаа үнэлэх боломжтой.');
    }
    await db.insert('review', {
      'product_id': productId,
      'customer_id': customerId,
      'order_id': orderId,
      'rating': rating,
      'comment': comment.trim(),
      'created_at': _now(),
    });
  }

  // ------------------------------------------------------------ UC7 дэлгүүр тохируулах

  Future<Rec> store(int id) async => (await db.query('store', where: 'id = ?', whereArgs: [id])).first;

  Future<void> saveStore(int id, {required String name, required String description, required String phone, required int deliveryFee}) async {
    if (name.trim().isEmpty) throw ServiceError('Дэлгүүрийн нэрээ оруулна уу.');
    if (phone.isNotEmpty && !isValidPhone(phone)) throw ServiceError('8 оронтой утасны дугаар оруулна уу');
    if (deliveryFee < 0) throw ServiceError('Хүргэлтийн үнэ 0-ээс багагүй байна.');
    await db.update('store', {'name': name.trim(), 'description': description.trim(), 'phone': normalizePhone(phone), 'delivery_fee': deliveryFee},
        where: 'id = ?', whereArgs: [id]);
    await db.rawUpdate('''UPDATE product SET search = lower(name || ' ' || ? || ' ' || (SELECT c.name FROM category c WHERE c.id = category_id))
        WHERE store_id = ?''', [name.trim(), id]);
  }

  // ------------------------------------------------------------ UC8 бараа, UC9 үнэ, UC10 орлого

  Future<List<Rec>> storeProducts(int storeId) => db.rawQuery(
      'SELECT p.*, c.name AS category_name FROM product p JOIN category c ON c.id = p.category_id WHERE p.store_id = ? ORDER BY p.id DESC', [storeId]);

  /// Бараа байж болох ангиллууд (дэд ангилалгүй нь).
  Future<List<Rec>> leafCategories() => db.rawQuery(
      'SELECT * FROM category c WHERE NOT EXISTS (SELECT 1 FROM category k WHERE k.parent_id = c.id) ORDER BY parent_id, sort, name');

  Future<void> saveProduct(int storeId, {int? id, required String name, required int? categoryId, required int price, int stock = 0, String description = '', String imageUrl = '', String status = 'active'}) async {
    if (name.trim().isEmpty) throw ServiceError('Барааны нэрийг оруулна уу.');
    if (categoryId == null) throw ServiceError('Ангилал сонгоно уу.');
    if (price < 1) throw ServiceError('Үнэ 1 ₮-өөс багагүй байх ёстой.');
    if (stock < 0) throw ServiceError('Үлдэгдэл 0 ба түүнээс их байна.');
    final names = (await _one(db, 'SELECT s.name AS s, c.name AS c FROM store s, category c WHERE s.id = ? AND c.id = ?', [storeId, categoryId]))!;
    final row = <String, Object?>{
      'name': name.trim(),
      'category_id': categoryId,
      'price': price,
      'description': description.trim(),
      'image_url': imageUrl.trim(),
      'status': status,
      'search': '${name.trim()} ${names['s']} ${names['c']}'.toLowerCase(),
    };
    if (id == null) {
      await db.insert('product', {...row, 'store_id': storeId, 'stock': stock, 'created_at': _now()});
    } else {
      // Үлдэгдлийг засвараар биш, орлогоор л нэмнэ (UC10).
      await db.update('product', row, where: 'id = ? AND store_id = ?', whereArgs: [id, storeId]);
    }
  }

  Future<void> toggleProduct(int storeId, int id) =>
      db.rawUpdate("UPDATE product SET status = CASE status WHEN 'active' THEN 'hidden' ELSE 'active' END WHERE id = ? AND store_id = ?", [id, storeId]);

  /// Захиалгад орсон барааг устгахгүй, нууна.
  Future<bool> deleteProduct(int storeId, int id) async {
    if (await _one(db, 'SELECT 1 FROM order_item WHERE product_id = ?', [id]) != null) {
      await db.update('product', {'status': 'hidden'}, where: 'id = ? AND store_id = ?', whereArgs: [id, storeId]);
      return false;
    }
    await db.delete('product', where: 'id = ? AND store_id = ?', whereArgs: [id, storeId]);
    return true;
  }

  Future<void> setPrice(int storeId, int id, int price) async {
    if (price < 1) throw ServiceError('Үнэ 1 ₮-өөс багагүй байх ёстой.');
    if (price > 1000000000) throw ServiceError('Үнэ хэт өндөр байна. Дахин шалгана уу.');
    await db.update('product', {'price': price}, where: 'id = ? AND store_id = ?', whereArgs: [id, storeId]);
  }

  Future<void> receiveStock(int storeId, int id, int quantity, [String note = '']) async {
    if (quantity < 1) throw ServiceError('Орлогын тоо хамгийн багадаа 1 байна.');
    if (quantity > 100000) throw ServiceError('Нэг орлогод 100,000 ширхэг хүртэл бүртгэнэ.');
    await db.transaction((t) async {
      final n = await t.rawUpdate('UPDATE product SET stock = stock + ? WHERE id = ? AND store_id = ?', [quantity, id, storeId]);
      if (n == 0) throw ServiceError('Бараа олдсонгүй.');
      final p = (await _one(t, 'SELECT stock FROM product WHERE id = ?', [id]))!;
      await t.insert('stock_receipt',
          {'product_id': id, 'store_id': storeId, 'quantity': quantity, 'note': note.trim(), 'stock_after': p['stock'], 'created_at': _now()});
    });
  }

  Future<List<Rec>> receipts(int storeId) => db.rawQuery(
      'SELECT r.*, p.name FROM stock_receipt r JOIN product p ON p.id = r.product_id WHERE r.store_id = ? ORDER BY r.id DESC LIMIT 50', [storeId]);

  // ------------------------------------------------------------ UC14 захиалга харах

  Future<List<Rec>> storeOrders(int storeId) => db.rawQuery('''SELECT so.*, o.number, o.phone, o.address, o.payment_status, o.created_at, c.full_name AS buyer
      FROM sub_order so JOIN orders o ON o.id = so.order_id JOIN customer c ON c.id = o.customer_id
      WHERE so.store_id = ? AND o.payment_status IN ('paid','cod') ORDER BY so.id DESC''', [storeId]);

  // ------------------------------------------------------------ UC11 дэлгүүр, UC12 ангилал, UC13 статистик, UC15 төлбөр

  Future<List<Rec>> allStores() => db.rawQuery('''SELECT s.*, se.full_name AS owner,
      (SELECT COUNT(*) FROM product p WHERE p.store_id = s.id AND p.status = 'active') AS goods,
      (SELECT COALESCE(SUM(so.sub_total), 0) FROM sub_order so JOIN orders o ON o.id = so.order_id
        WHERE so.store_id = s.id AND o.payment_status = 'paid') AS sales FROM store s JOIN seller se ON se.id = s.seller_id
      ORDER BY CASE s.status WHEN 'pending' THEN 0 WHEN 'active' THEN 1 ELSE 2 END, s.name''');

  /// Хүлээгдэж буй дэлгүүрийг баталгаажуулах, эсвэл хаах. Хаасан дэлгүүр дахин нээгдэхгүй.
  Future<void> setStoreStatus(int id, String status) async {
    final s = await store(id);
    if (s['status'] == StoreStatus.blocked) throw ServiceError('Хаагдсан дэлгүүрийг дахин нээх боломжгүй.');
    await db.update('store', {'status': status}, where: 'id = ?', whereArgs: [id]);
  }

  Future<void> saveCategory(String name, {int? id, int? parentId}) async {
    final n = name.trim();
    if (n.isEmpty) throw ServiceError('Ангиллын нэрийг оруулна уу.');
    if (n.length > 80) throw ServiceError('Нэр 80 тэмдэгтээс хэтрэхгүй байх ёстой.');
    if (parentId != null) {
      final p = await _one(db, 'SELECT parent_id FROM category WHERE id = ?', [parentId]);
      if (p == null) throw ServiceError('Эцэг ангилал олдсонгүй.');
      if (p['parent_id'] != null) throw ServiceError('Ангилал хоёр түвшинтэй: дэд ангилал дотор дахин ангилал үүсгэхгүй.');
      if (parentId == id) throw ServiceError('Ангилал өөрийнхөө дотор байж болохгүй.');
      if (await _one(db, 'SELECT 1 FROM product WHERE category_id = ?', [parentId]) != null) {
        throw ServiceError('Энэ ангилалд бараа орсон тул дэд ангилал нэмэх боломжгүй.');
      }
    }
    if (id == null) {
      await db.insert('category', {'name': n, 'parent_id': parentId});
    } else {
      await db.update('category', {'name': n}, where: 'id = ?', whereArgs: [id]);
    }
  }

  Future<void> deleteCategory(int id) async {
    if (await _one(db, 'SELECT 1 FROM product p JOIN category c ON c.id = p.category_id WHERE c.id = ? OR c.parent_id = ?', [id, id]) != null) {
      throw ServiceError('Энэ ангилалд бараа орсон тул устгах боломжгүй.');
    }
    if (await _one(db, 'SELECT 1 FROM category WHERE parent_id = ?', [id]) != null) {
      throw ServiceError('Эхлээд дэд ангиллуудыг устгана уу.');
    }
    await db.delete('category', where: 'id = ?', whereArgs: [id]);
  }

  Future<List<Rec>> pendingTransfers() => db.rawQuery('''SELECT o.*, p.reported_at, c.full_name AS buyer FROM orders o
      JOIN payment p ON p.order_id = o.id JOIN customer c ON c.id = o.customer_id
      WHERE o.payment_method = 'transfer' AND o.payment_status = 'pending' ORDER BY p.reported_at IS NULL, o.id''');

  Future<void> confirmTransfer(int orderId) => db.transaction((t) async {
        final o = (await _one(t, 'SELECT payment_status, payment_method FROM orders WHERE id = ?', [orderId]))!;
        if (o['payment_method'] != 'transfer') throw ServiceError('Энэ захиалга дансаар шилжүүлэх хэлбэртэй биш байна.');
        if (o['payment_status'] == PayStatus.paid) return;
        if (o['payment_status'] == PayStatus.failed) {
          throw ServiceError('Энэ захиалга цуцлагдсан тул төлбөр хүлээн авах боломжгүй.');
        }
        await t.update('orders', {'payment_status': PayStatus.paid}, where: 'id = ?', whereArgs: [orderId]);
        await t.update('payment', {'status': PayStatus.paid, 'paid_at': _now()}, where: 'order_id = ?', whereArgs: [orderId]);
        for (final s in await t.query('sub_order', columns: ['id'], where: 'order_id = ?', whereArgs: [orderId])) {
          await _bookSale(t, s['id'] as int);
        }
      });

  Future<Rec> stats() async => (await db.rawQuery('''SELECT
      (SELECT COUNT(*) FROM orders) AS orders,
      (SELECT COUNT(*) FROM orders WHERE payment_status = 'paid') AS paid_orders,
      (SELECT COALESCE(SUM(so.sub_total), 0) FROM sub_order so JOIN orders o ON o.id = so.order_id WHERE o.payment_status = 'paid') AS sales,
      (SELECT COALESCE(SUM(so.commission), 0) FROM sub_order so JOIN orders o ON o.id = so.order_id WHERE o.payment_status = 'paid') AS commission,
      (SELECT COUNT(*) FROM store WHERE status = 'active') AS stores'''))
      .first;

  Future<List<Rec>> salesByStore() => db.rawQuery('''SELECT s.name, COUNT(*) AS orders, SUM(so.sub_total) AS sales FROM sub_order so
      JOIN orders o ON o.id = so.order_id JOIN store s ON s.id = so.store_id WHERE o.payment_status = 'paid'
      GROUP BY s.id ORDER BY sales DESC''');

  /// Захиалгын дугаар: FC-оонсарөдөр-4 тэмдэгт (Django-тай ижил).
  Future<String> _newNumber(DatabaseExecutor x) async {
    const abc = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    final random = Random.secure();
    final d = DateTime.now();
    String two(int n) => n.toString().padLeft(2, '0');
    while (true) {
      final number = 'FC-${two(d.year % 100)}${two(d.month)}${two(d.day)}-${List.generate(4, (_) => abc[random.nextInt(36)]).join()}';
      if (await _one(x, 'SELECT 1 FROM orders WHERE number = ?', [number]) == null) return number;
    }
  }

  // ------------------------------------------------------------ нүүр, ангилал

  static const _onSale = """FROM product p JOIN store s ON s.id = p.store_id JOIN category k ON k.id = p.category_id
      WHERE (k.id = c.id OR k.parent_id = c.id) AND p.status = 'active' AND s.status = 'active'""";

  /// Ангилал бүр бараанын тоо, хамгийн их зарагдсан барааны зурагтай.
  Future<List<Rec>> categoryTiles() => db.rawQuery('''SELECT c.*, (SELECT COUNT(*) $_onSale) AS goods,
      (SELECT p.image_url $_onSale AND p.image_url != '' ORDER BY p.sold DESC LIMIT 1) AS sample
      FROM category c ORDER BY c.sort, c.name''');

  /// Онцлох дэлгүүрүүд: их зарагдсан нь эхэндээ, гурван барааны зурагтай.
  Future<List<(Rec, List<String>)>> rankedStores() async {
    final stores = await db.rawQuery('''SELECT s.*, COUNT(p.id) AS goods,
          (SELECT AVG(r.rating) FROM review r JOIN product x ON x.id = r.product_id WHERE x.store_id = s.id) AS rating
        FROM store s JOIN product p ON p.store_id = s.id AND p.status = 'active'
        WHERE s.status = 'active' GROUP BY s.id ORDER BY SUM(p.sold) DESC, s.name LIMIT 9''');
    final out = <(Rec, List<String>)>[];
    for (final st in stores) {
      final thumbs = await db.rawQuery(
          "SELECT image_url FROM product WHERE store_id = ? AND status = 'active' AND stock > 0 AND image_url != '' ORDER BY sold DESC LIMIT 3",
          [st['id']]);
      out.add((st, [for (final t in thumbs) t['image_url'] as String]));
    }
    return out;
  }

  /// Нэг дэлгүүрийн хуудасны мэдээлэл.
  Future<Rec> storePage(int id) async => (await db.rawQuery('''SELECT s.*,
      (SELECT COUNT(*) FROM product p WHERE p.store_id = s.id AND p.status = 'active') AS goods,
      (SELECT AVG(r.rating) FROM review r JOIN product x ON x.id = r.product_id WHERE x.store_id = s.id) AS rating
      FROM store s WHERE s.id = ?''', [id])).first;

  Future<int> cartCount(int customerId) async => (await db.rawQuery(
      'SELECT COALESCE(SUM(i.quantity), 0) AS n FROM cart_item i JOIN cart c ON c.id = i.cart_id WHERE c.customer_id = ?', [customerId]))
      .first['n'] as int;

  // ------------------------------------------------------------ миний захиалга

  /// Захиалга бүрийг дэлгүүр, бараа, ямар алхам хүлээж байгаатай нь.
  Future<List<OrderCard>> orderCards(int customerId) async {
    final out = <OrderCard>[];
    for (final o in await myOrders(customerId)) {
      final subs = await subOrders(o['id'] as int);
      final goods = <Rec>[];
      for (final sub in subs) {
        goods.addAll(await items(sub['id'] as int));
      }
      String? tab;
      if (o['payment_status'] == PayStatus.pending) {
        tab = 'pay';
      } else if (o['payment_status'] != PayStatus.failed) {
        if (subs.any((s) => s['status'] != SubStatus.completed && s['status'] != SubStatus.cancelled)) {
          tab = 'receive';
        } else if ((await reviewable(customerId, o['id'] as int)).isNotEmpty) {
          tab = 'review';
        }
      }
      out.add(OrderCard(o, subs, goods, tab));
    }
    return out;
  }

  // ------------------------------------------------------------ UC13 самбарын тоонууд

  /// Сүүлийн 7 хоногийн төлөгдсөн борлуулалт (өнөөдөр сүүлд).
  Future<List<(DateTime, int)>> salesByDay([int days = 7]) async {
    final rows = await db.rawQuery('''SELECT substr(o.created_at, 1, 10) AS day, SUM(so.sub_total) AS sales FROM sub_order so
        JOIN orders o ON o.id = so.order_id WHERE o.payment_status = 'paid' GROUP BY day''');
    final byDay = {for (final r in rows) r['day'] as String: r['sales'] as int};
    final now = DateTime.now();
    return [
      for (var i = days - 1; i >= 0; i--)
        (DateTime(now.year, now.month, now.day - i), byDay[DateTime(now.year, now.month, now.day - i).toIso8601String().substring(0, 10)] ?? 0),
    ];
  }

  /// Төлөгдсөн борлуулалт дээд ангиллаар: эхний 4, үлдсэн нь «Бусад».
  Future<List<(String, int)>> salesByCategory() async {
    final rows = await db.rawQuery('''SELECT COALESCE(t.name, c.name) AS name, SUM(i.quantity * i.unit_price) AS total
        FROM order_item i JOIN sub_order so ON so.id = i.sub_order_id JOIN orders o ON o.id = so.order_id
        JOIN product p ON p.id = i.product_id JOIN category c ON c.id = p.category_id LEFT JOIN category t ON t.id = c.parent_id
        WHERE o.payment_status = 'paid' GROUP BY 1 ORDER BY 2 DESC, 1''');
    final all = [for (final r in rows) (r['name'] as String, r['total'] as int)];
    final rest = all.skip(4).fold<int>(0, (s, e) => s + e.$2);
    return [...all.take(4), if (rest > 0) ('Бусад', rest)];
  }

  // ------------------------------------------------------------ борлуулагчийн профайл

  Future<void> renameSeller(Account a, String name) async {
    final n = name.trim();
    if (n.isEmpty) throw ServiceError('Нэрээ оруулна уу.');
    await db.transaction((t) async {
      await t.update('seller', {'full_name': n}, where: 'id = ?', whereArgs: [a.sellerId]);
      await t.update('user', {'full_name': n}, where: 'id = ?', whereArgs: [a.userId]);
    });
  }

  Future<void> changePassword(int userId, String old, String next, String again) async {
    final u = (await _one(db, 'SELECT password FROM user WHERE id = ?', [userId]))!;
    if (!checkPassword(old, u['password'] as String)) throw ServiceError('Хуучин нууц үг буруу байна.');
    if (next.length < 6 || int.tryParse(next) != null) {
      throw ServiceError('Нууц үг хамгийн багадаа 6 тэмдэгт, зөвхөн тооноос бүрдэхгүй байна.');
    }
    if (next != again) throw ServiceError('Шинэ нууц үг хоёр удаад таарахгүй байна.');
    await db.update('user', {'password': hashPassword(next)}, where: 'id = ?', whereArgs: [userId]);
  }
}
