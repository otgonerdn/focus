# Focus — олон дэлгүүрийн нэгдсэн цахим худалдааны систем

Олон борлуулагч нэг платформ дээр дэлгүүрээ нээж, худалдан авагч олон дэлгүүрийн барааг нэг сагсанд хийж, нэг
захиалгаар авдаг marketplace. Django 5.2 LTS + Tailwind v4. Систем нь use case диаграмын 4 actor (Зочин, Хэрэглэгч,
Борлуулагч, Админ), 15 use case-ийг хэрэгжүүлнэ.

## Ажиллуулах

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
npm install && npm run build:css               # Tailwind CSS -> market/static/market/css/focus.css
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo --photos  # жишээ ангилал, 2 дэлгүүр, 16 бараа, захиалга
.venv/bin/python manage.py runserver           # http://127.0.0.1:8000/
.venv/bin/python manage.py test market         # 363 тест
```

`seed_demo`-ийн сонголтууд:

| Сонголт | Үүрэг |
|---|---|
| `--photos` | Бараанд жишээ зураг (Unsplash) тавина. Байхгүй бол ангиллын дүрс гарна |
| `--more` | Дахиад 4 баталгаажсан дэлгүүр, ~46 бараа нэмнэ (нийт 6 дэлгүүр, 62 бараа) |
| `--password ...` | Demo бүртгэлийн нууц үгийг солино |

Demo бүртгэл (зөвхөн local хөгжүүлэлтэд):

| Эрх | Нэвтрэх нэр | Нууц үг |
|---|---|---|
| Админ | `admin` | `focus12345` |
| Борлуулагч (Алимны хальс) | `99110000` | `focus12345` |
| Борлуулагч (NewTech) | `88001234` | `focus12345` |
| Худалдан авагч | `99887766` | `focus12345` |

### Олон бараатай demo сайт

`demo.sqlite3` нь 6 дэлгүүр, 62 бараатай жишээ бааз. Өөрийн `db.sqlite3`-д хүрэхгүйгээр 8300 порт дээр асаана:

```bash
DJANGO_DB_PATH="$PWD/demo.sqlite3" DJANGO_SERVE_MEDIA=1 DJANGO_DEBUG=1 .venv/bin/python manage.py runserver 127.0.0.1:8300
```

## Use case ба хуудас

| Actor | Use case | Хуудас |
|---|---|---|
| Зочин | Бараа хайж үзэх | `/` нүүр · `/products/` хайлт, шүүлтүүр · `/categories/` ангилал · `/p/<id>/` бараа · `/s/<slug>/` дэлгүүрийн бараа |
| Зочин | Бүртгүүлэх | `/register/` · `/login/` |
| Хэрэглэгч | Сагсанд бараа нэмж, хасах | `/cart/` |
| Хэрэглэгч | Бараа захиалах («include» Хаяг оруулах, Төлбөр сонгох) | `/checkout/` · `/pay/<дугаар>/` |
| Хэрэглэгч | Захиалга цуцлах · Хүлээн авсныг баталгаажуулах («include» Бараа үнэлэх) | `/orders/` · `/orders/<дугаар>/` |
| Борлуулагч | Дэлгүүр нээж тохируулах | `/seller/register/` · `/seller/shop/` |
| Борлуулагч | Бараа нэмж, хасах, засах · Үнэ шинэчлэх · Бараа орлого авах | `/seller/products/` · `/seller/stock/` |
| Админ | Дэлгүүр баталгаажуулж, хаах · Борлуулалтын статистик харах | `/manage/login/` нэвтрэх · `/manage/` |
| Админ | Ангилал нэмж, засах | `/manage/categories/` |

## Диаграмд нийцүүлсэн горим

Сайт анхдагчаар зөвхөн use case диаграмд байгаа боломжуудыг харуулна. Диаграмд байхгүй нэмэлт боломжууд бүтээгдэж,
тестлэгдсэн боловч **нуугдсан**:
- дуртай бараа, эрэлттэй бараа, дэлгүүрүүдийн жагсаалт, тусламж
- борлуулагчийн захиалгын төлөв ахиулах алхам, хүргэлтийн хуудас, CSV (core горимд борлуулагч захиалгаа зөвхөн харна)
- чатаар ирсэн захиалга, санхүү/тайлан, ажлын төлөвлөгөө, архив
- итгэлцлийн оноо, нөөцийн таамаг, баримт
- QPay demo төлбөр, платформын дансны тохиргоо, борлуулагчтай тооцоо

Эдгээрийг дахин харуулахдаа:

```bash
FOCUS_EXTRAS=1 .venv/bin/python manage.py runserver
```

## Дүрэм

- **Захиалга** дэлгүүр бүрээр `SubOrder`-т хуваагдана: барааны дүн, хүргэлт, шимтгэл, дэлгүүрт очих дүн тус тусдаа.
- **Шимтгэл** = барааны дүн × хувь (платформын нийтлэг 2.5%, дэлгүүр тус бүрт тусгай хувь тавьж болно).
- **Үлдэгдэл** захиалга үүсэх үед нөөцлөгдөнө (row lock), төлөгдөөгүй бол буцаж орно (`expire_unpaid`).
- **Төлбөр** дансаар шилжүүлэх эсвэл хүргэлтээр бэлнээр. Шилжүүлгийг админ шалгаж баталгаажуулна. Үзүүлэхийн өмнө `python manage.py seed_demo --recent` ажиллуулбал 7 хоногийн графикт өгөгдөл орно. Бодит gateway холбохдоо `market.services.mark_paid()`-г callback-аас дуудна.
- **Үнэлгээ** зөвхөн хүлээн авсан бараанд, нэг захиалгад нэг удаа.
- **Дэлгүүр** админ баталгаажуулсны дараа л зах дээр гарна (нүүр хуудсанд ✓ тэмдэгтэй).
- Нууц үг hash-лагдана, CSRF/XSS хамгаалалттай, борлуулагч зөвхөн өөрийн дэлгүүрийн мэдээллийг харна.

## Mock дэлгэц ба баримт бичиг

| Файл | Агуулга |
|---|---|
| [docs/focus-mockups.pdf](docs/focus-mockups.pdf) | Use case бүрийн дэлгэц (ажиллаж буй системээс авсан) |
| [docs/focus-ux.pdf](docs/focus-ux.pdf) | Control-ын тоо, санах ойн ачаалал, Shoppy.mn / AliExpress-тэй харьцуулалт |
| [docs/focus-wireframes.pdf](docs/focus-wireframes.pdf) | Дэвтэрт гараар зурах wireframe: 17 дэлгэц, дэвтрийн нүдтэй тор, дугаар ба тайлбартай (`python3 scripts/build_wireframes.py`) |
| [docs/diagrams/README.md](docs/diagrams/README.md) | Activity, sequence (backend-тэй), class, control, state, ER, архитектурын диаграм: use case бүртэй нь холбосон (`node scripts/draw_diagrams.mjs`) |
| [docs/focus-screen-erd.pdf](docs/focus-screen-erd.pdf) | Дэлгэцийн дизайнаас ERD гаргасан нь: дэлгэц бүрийн өгөгдөл → объект, атрибут, холбоос |
| [docs/focus-er-chen.png](docs/focus-er-chen.png) | ER диаграм (Chen) |
| `docs/mockups/` | Дэлгэц бүрийн PNG (desktop, mobile) |

Дахин үүсгэх (түр баазтай, `db.sqlite3`-д хүрэхгүй):

```bash
scripts/make_mockups.sh                      # түр бааз (6 дэлгүүр, 62 бараа), түр сервер, зураг -> docs/mockups/
python3 scripts/build_mockups_page.py        # docs/focus-mockups.html
node scripts/build_mockups_pdf.mjs           # docs/focus-mockups.pdf
python3 scripts/build_ux_page.py             # docs/focus-ux.html
node scripts/build_mockups_pdf.mjs focus-ux  # docs/focus-ux.pdf
```

## Production-д гаргахаас өмнө

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS` тохируулж, SQLite-ийг PostgreSQL-ээр солино.
`expire_unpaid`-ийг cron/Celery-ээр 5 минут тутамд ажиллуулна:

```bash
.venv/bin/python manage.py shell -c "from market.services import expire_unpaid; print(expire_unpaid(30))"
```

## Хөгжүүлэлтийн баг

«Програм хангамж хөгжүүлэлтийн процесс» хичээлийн лабораторийн ажлуудыг энэ төсөл дээр ганцаараа
гүйцэтгэж байгаа тул Scrum-ийн бүх үүргийг нэг хүн хавсран гүйцэтгэнэ:

| Гишүүн | Үүрэг |
|---|---|
| Д. Отгон-Эрдэнэ | Product Owner, Scrum Master, Developer (ганц гишүүнтэй баг) |

Хөгжүүлэлтийн урсгал, commit/branch конвенц, Definition of Done, код хянах чиглэл:
[CONTRIBUTING.md](CONTRIBUTING.md). Лабораторийн ажлын тайлангууд: `docs/lab-reports/`.

