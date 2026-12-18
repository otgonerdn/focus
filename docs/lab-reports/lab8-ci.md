# Лаб 8: CI (GitHub Actions) — Focus

## Хоолой: `.github/workflows/ci.yml`

Ажиллах нөхцөл: `push` (main, develop), `pull_request` (→ main).

### `lint` job
`flake8 market/ manage.py focus/` (заавал 0 алдаа) + `black --check` **зөвхөн PR-д
өөрчлөгдсөн `.py` файлууд дээр** (`git diff origin/main...HEAD`) — яагаад бүх кодыг
шалгахгүй байгааг [`CONTRIBUTING.md`](../../CONTRIBUTING.md#coding-convention)-д
тайлбарласан.

### `test` job — Python хувилбарын matrix
**Анхны лабын загвар "Python 3.8–3.10" matrix-ыг тодорхой дурдсан байсан.** Focus
Python/Django төсөл учраас энэ шаардлагыг жинхэнэ утгаар нь хэрэгжүүлэв:
`matrix.python-version: ['3.11', '3.12', '3.13']` (3.8-3.10 биш 3.11-3.13 — Django
5.2 LTS-ийн дэмждэг доод хязгаар дээр үндэслэв, `requirements.txt: Django>=5.2,<5.3`).
Багц бүрт `coverage run` → `coverage report --fail-under=85` (одоогийн бодит хэмжилт:
**91%**). 3.12 дээр HTML тайлан artifact болгон хадгална.

## Яагаад Django 5.2, Python 3.11-ээс доошгүй вэ?
Энэ лабын ажлыг эхлэхэд `manage.py test` ажиллуулахад **180/354 тест AttributeError-оор
унасан** нь тогтоогдов — шалтгаан нь энэ машин дээрх цорын ганц Python (3.14) дээр
Django 4.2 (EOL) тохирохгүй байсан (`RequestContext.__copy__`-ийн CPython 3.14-тэй
зөрчил). Шийдэл: Django-г 5.2 LTS (идэвхтэй дэмжигддэг) руу шинэчлэв — 354/354 тест
дахин ногоон болов. CI-ийн matrix-д 3.11-3.13-ыг сонгосон нь яг энэ бодит тохиромжтой
хүрээ (`fix:` commit [`9a898c1`](../..)).

### `security-scan` job
`pip-audit -r requirements.txt` — одоогоор **0 мэдэгдэж буй эмзэг байдал**.

## Орхигдсон хэсэг (нуухын оронд ил тод тэмдэглэв)
- Email-on-failure job: secrets (`EMAIL_USERNAME` г.м) тохируулаагүй тул бичээгүй.
- Slack мэдэгдэл, deploy-preview: хийгдээгүй.
