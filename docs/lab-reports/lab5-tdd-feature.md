# Лаб 5: Үндсэн функц хөгжүүлэлт, TDD (Focus)

## Сонгосон Backlog зүйл
BL-01: Админ захиалга цуцлахдаа шалтгаан тэмдэглэх (Sprint 1-ийн эхний зүйл,
`docs/lab-reports/lab3-estimation-sprint.md`).

## TDD цикл
Дэлгэрэнгүй: [`lab4-dod-testing.md`](lab4-dod-testing.md#tdd-жишээ-red-green-refactor).

## Pull Request
Branch: `feature/order-cancel-reason` нь `main` рүү нэгдсэн (локал merge, `--no-ff`,
commit [`691df67`](../..)). Агуулга:
1. [`de290d0`](../..) `feat: record a reason when admin cancels an order`, TDD цикл.
2. [`7c4cf42`](../..) `style: fix flake8 findings`, Лаб 6-ийн код хяналт.
3. [`8e731a4`](../..) `feat: rate-limit login attempts on customer and admin sign-in`,
   Лаб 6-ийн нээлттэй олдворын засвар.

## Daily Stand-up (◐)
"Юу хийсэн": TDD-ээр cancel_reason нэмсэн. "Дараа юу хийх": flake8 тохируулж код
хянана (Лаб 6). "Саад": Flake8-ийн анхны `max-line-length=100` нь төслийн бодит
хэв маягт тохирохгүй байснаас тохиргоог 2 удаа тохируулсан (`setup.cfg`).

## Үр дүн
- Шинэ тест 3, нийт тест 354-с 357 болов, бүгд ногоон.
- `manage.py check`, `migrate --check` цэвэр.
