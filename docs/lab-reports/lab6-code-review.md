# Лаб 6: Хөгжүүлэлт үргэлжлүүлэх, код хянах (Focus)

## Pair programming (✘ ганцаарчилсан адаптаци)
2 хүн шаарддаг тул хэрэгжээгүй, [`lab4-dod-testing.md`](lab4-dod-testing.md#pair-programming-✘-ганцаарчилсан-адаптаци)-г үз.

## Branch, commit, PR
Conventional Commits (`feat:`, `fix:`, `style:`, `docs:`, `ci:`) хэрэглэв:
[`CONTRIBUTING.md`](../../CONTRIBUTING.md#commit-мессеж-conventional-commits).
PR template: [`.github/pull_request_template.md`](../../.github/pull_request_template.md).

## Код хянах (5 чиглэл)

| Чиглэл | Үр дүн |
|---|---|
| Бүтэц | `market/views_*.py`-г use case-аар (shop/seller/manage/account) хуваасан нь зохистой хэвээр, шинэ код энэ бүтцэд нийцсэн |
| Алдааны менежмент | `ServiceError` нэг цэгийн домэйн алдаа, бүх view-д адил байдлаар барьж `messages.error()`-р харуулдаг (Лаб 9-д 500/404-ийг нэмж нэгтгэв) |
| Аюулгүй байдал | ORM-ээр SQL injection хаалттай (Лаб 7, асуулт 1), харин login-д rate-limit байгаагүй олдвор илэрч засав (`check_login_rate_limit`, доорх) |
| Гүйцэтгэл | `select_related`/`prefetch_related` ашигласан хэвээр, шинэ код нэмэлт query нэмээгүй |
| Уншигдах байдал | `flake8` ажиллуулахад 30 жинхэнэ олдвор гарсан (ашиглагдаагүй импорт 15, хоёрдмол нэр `l` 3, хоосон мөрийн алдаа 8, бусад 4), бүгдийг засаж одоо 0 алдаа |

## Олдворууд ба засвар (жагсаалт)
1. Хэрэглэгдээгүй импорт 15 файлд (`Seller`, `compose_address`, `PaymentStatus`,
   `date`, `F`, г.м) устгав.
2. Хоёрдмол нэр `l`-ийг (list comprehension-д) `line` болгов (`market/services.py`,
   `market/views_shop.py`, 3 газар).
3. Хоосон мөрийн алдаа (`E302`/`E303`/`E305`/`W391`) 8 газар засав.
4. `self.x(); self.y()` нэг мөрөнд 2 statement (`E702`) байсныг 2 тусдаа мөр болгов.
5. Login rate-limit байхгүй нь (нээлттэй аюулгүй байдлын олдвор, Лаб 7-гийн
   асуулт 6-тай давхцана) TDD-ээр засагдав: `check_login_rate_limit`,
   `record_login_failure`, `record_login_success` (`market/services.py`),
   5 буруу оролдлогын дараа 15 минут түгжинэ.

## Coding Convention
PEP 8 (Python/Django): Flake8 (`max-line-length=300`, учир шалтгаан:
[`setup.cfg`](../../setup.cfg)-ийн тайлбарыг үз), Black (`skip-string-normalization`,
учир шалтгаан: [`CONTRIBUTING.md`](../../CONTRIBUTING.md#coding-convention)). Лабын
даалгаврын загвар яг Python төсөлд зориулагдсан (PEP8/Flake8/Black) тул Focus дээр
шууд, өөрчлөлтгүй хэрэглэв.

## Үр дүн
Шинэ тест 4 (`test_login_is_locked_out_...`, `test_successful_login_clears_...`,
`test_admin_login_is_locked_out_...` х оролдлого), нийт тест 357-с 360 болов,
flake8 алдаа 30-аас 0 болов.
