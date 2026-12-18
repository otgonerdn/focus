# Лаб 4: Definition of Done, нэгж тест, TDD (Focus)

## Definition of Done

Бүрэн тодорхойлолт: [`CONTRIBUTING.md`](../../CONTRIBUTING.md#definition-of-done).
Товчоор: (1) `manage.py test market` бүх тест ногоон, (2) TDD цикл дагасан
(Red→Green→Refactor), (3) `flake8` 0 алдаа, `black --check` зөрүүгүй (шинэ файлд),
(4) PR template дагуу бичсэн, (5) өөрийн код хянасан, (6) CI бүх шат ногоон.

## Тестийн хэрэгсэл
- **Framework:** Django-ийн өөрийн `django.test.TestCase` — view, model, service-ийн
  нэгж болон интеграцийн тест.
- **Coverage:** `coverage.py`, одоогийн хэмжилт **91%** (`market/`), CI-д 85%-ийн
  доод хязгаар тавьсан (Лаб 8).
- **Тестийн тоо:** 361 (анх 354 байсан, Лаб 5/6/9-д 7 шинэ тест нэмэгдсэн).

## TDD жишээ (Red → Green → Refactor)
Focus дээр **BL-01 (цуцлах шалтгаан)**-г TDD-ээр хийсэн:

1. **Red:** `test_cancel_reason_is_recorded`, `test_cancel_without_reason_leaves_it_blank`
   (`market/tests/test_services.py`) болон `test_admin_can_cancel_order_with_reason`
   (`market/tests/test_views.py`) бичиж, ажиллуулахад **унасан** (`cancel_unpaid()` нь
   `reason` параметр хүлээж авдаггүй, `Order`-д `cancel_reason` талбар байхгүй байсан).
2. **Green:** `Order.cancel_reason` талбар, migration, `cancel_unpaid(order, reason='')`,
   `cancel_order_view`-д `request.POST.get('reason')` нэмж бүх тест ногоон болов.
3. **Refactor:** Дахин бүтцийн өөрчлөлт шаардагдаагүй (өөрчлөлт жижиг, цэвэр байсан).

Мөн ижил зарчмаар **BL-02 (login rate-limit)**-д RED (`test_login_is_locked_out_...`)
→ GREEN (`check_login_rate_limit`/`record_login_failure`/`record_login_success`) →
тест бүгд ногоон (360→361) гэдгийг `market/services.py`, `market/views_account.py`,
`market/views_manage.py`-д хэрэгжүүлсэн.

## Pair programming (✘ ганцаарчилсан адаптаци)
2 хүн шаарддаг тул хэрэгжээгүй. Үүний оронд ганцаарчилсан, нягт код review (Лаб 6)
хос код шалгалтыг орлов.
