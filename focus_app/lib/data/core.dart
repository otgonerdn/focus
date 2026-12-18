import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';

/// Хэрэглэгчид харуулах алдаа.
class ServiceError implements Exception {
  ServiceError(this.message);
  final String message;
  @override
  String toString() => message;
}

String normalizePhone(String raw) {
  final d = raw.replaceAll(RegExp(r'\D'), '');
  return d.length == 11 && d.startsWith('976') ? d.substring(3) : d;
}

bool isValidPhone(String raw) => normalizePhone(raw).length == 8;

String money(int v) {
  final s = v.abs().toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (_) => ',');
  return '${v < 0 ? '-' : ''}$s ₮';
}

/// Нууц үгийг давстай, давталттай SHA-256 хэшээр хадгална.
String hashPassword(String password, [String? salt]) {
  salt ??= base64Url.encode(List<int>.generate(12, (_) => Random.secure().nextInt(256)));
  var h = sha256.convert(utf8.encode('$salt:$password')).bytes;
  for (var i = 0; i < 5000; i++) {
    h = sha256.convert([...h, ...utf8.encode(salt)]).bytes;
  }
  return '$salt\$${base64Url.encode(h)}';
}

bool checkPassword(String password, String stored) =>
    hashPassword(password, stored.split('\$').first) == stored;

class PayStatus {
  static const pending = 'pending', paid = 'paid', failed = 'failed', cod = 'cod';
  static const live = [paid, cod];
  static const label = {
    pending: 'Төлбөр хүлээгдэж байна',
    paid: 'Төлөгдсөн',
    failed: 'Цуцлагдсан',
    cod: 'Хүргэлтээр төлнө',
  };
}

class SubStatus {
  static const pending = 'pending', packed = 'packed', shipped = 'shipped';
  static const completed = 'completed', cancelled = 'cancelled';
  static const label = {
    pending: 'Шинэ',
    packed: 'Баглаж байна',
    shipped: 'Хүргэлтэнд гарсан',
    completed: 'Хүлээн авсан',
    cancelled: 'Цуцлагдсан',
  };
}

class StoreStatus {
  static const pending = 'pending', active = 'active', blocked = 'blocked';
  static const label = {pending: 'Хүлээгдэж байна', active: 'Идэвхтэй', blocked: 'Хаагдсан'};
}
