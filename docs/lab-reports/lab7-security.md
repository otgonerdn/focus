# Лаб 7: Аюулгүй байдлын дасгал (Focus)

Эх сурвалж: `market/` кодын бодит байдал дээр үндэслэв (жишиг код биш, одоогийн Focus
төслийн тохиргоо, загвар, view-үүд).

## 1. SQL injection — Focus яагаад эмзэг биш вэ?

Бүх өгөгдлийн сан хандалт Django ORM-ээр дамждаг (`market/services.py`, `market/views_*.py`),
raw SQL хэрэглээгүй — зөвхөн `market/apps.py`-д SQLite-ийн `PRAGMA journal_mode=WAL;` гэсэн
хэрэглэгчийн оролттой холбоогүй, тогтмол мөр ажиллаж байна. ORM нь параметрийг автоматаар
escape хийдэг тул SQL injection-ийн зам хаалттай. **Дүгнэлт: эрсдэлгүй, нэмэлт арга хэмжээ
шаардлагагүй.**

## 2. XSS (Cross-Site Scripting)

Django Template Language нь өгөгдлийг гаралтад бичихдээ анхдагчаар HTML-escape хийдэг
(`{{ value }}`). Template-үүдэд `|safe` эсвэл `mark_safe()` хэрэглэсэн эсэхийг шалгах нь
коданд XSS байгаа эсэхийг шалгах гол арга. **Арга хэмжээ:** `grep -rn "|safe\|mark_safe"
market/templates market/*.py` коммандыг CI-ийн security-scan шатанд нэмж, шинэ `|safe`
гарч ирэх бүрт анхааруулга өгөх (доор, Лаб 8).

## 3. CSRF (Cross-Site Request Forgery)

Django-ийн `CsrfViewMiddleware` анхдагчаар асаалттай (`focus/settings.py`-д хассан бичлэг
алга — өөрөөр хэлбэл идэвхтэй), бүх `<form method="post">`-д `{% csrf_token %}` байна.
`CSRF_COOKIE_HTTPONLY = False` нь зориудаар тавигдсан (frontend JS-ээс CSRF cookie-г
уншиж AJAX хүсэлтэд дамжуулахын тулд) — алдаа биш, баримтжуулсан шийдвэр.

## 4. Нууц үг хадгалалт

Django анхдагчаар PBKDF2-SHA256 (`django.contrib.auth.hashers`) ашиглан hash хийдэг;
Focus үүнийг дарж бичээгүй тул анхдагч хэвээрээ. Plaintext нууц үг хаана ч хадгалагддаггүй
нь `register_customer`/`register_seller` (`market/services.py`) кодоос харагдана.

## 5. Session ба cookie аюулгүй байдал

`SESSION_COOKIE_HTTPONLY = True` (JS-ээр session cookie унших боломжгүй), production
горимд (`DEBUG=False`) `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`,
`SECURE_HSTS_SECONDS = 3600` автоматаар асдаг (`focus/settings.py:118-122`). Dev орчинд
л HTTP зөвшөөрдөг.

## 6. Нэвтрэх хамгаалалт (brute-force)

**Лаб 6-ийн код хянахад олдсон цоорхой байсан:** нэвтрэх оролдлогод хязгаарлалт байгаагүй.
Энэ лабын хүрээнд засав: `check_login_rate_limit`/`record_login_failure`/
`record_login_success` (`market/services.py`) — 5 буруу оролдлогын дараа 15 минут
түгжинэ, хэрэглэгч болон админ хоёуланд нь хамаарна (`market/views_account.py`,
`market/views_manage.py`). TDD-ээр тест бичиж баталгаажуулсан (Лаб 5-6-ийн commit-ууд).

## 7. Зөвшөөрлийн хяналт (authorization)

`@staff_required`, `@seller_required`, `@customer_required` decorator-ууд
(`market/decorators.py`) нь эрхийн төрлөөр view хандалтыг хязгаарлана. Жишээ:
борлуулагч зөвхөн өөрийн дэлгүүрийн захиалгыг харна
(`test_other_customer_cannot_see_my_order`, `test_seller_cannot_approve_own_store` —
`market/tests/test_views.py`), өөр хэрэглэгчийн өгөгдөлд 404 буцаана (мэдээлэл алдагдуулахгүйн
тулд 403 биш 404 — тухайн объект "байхгүй" мэт харагдана).

## 8. Файл байршуулалт (`ImageField`)

`Store.logo`, `Product.image` нь `ImageField` ашигладаг тул Django/Pillow файлыг нээж
бодит зураг мөн эсэхийг шалгадаг (жинхэнэ зураг биш файл, жишээ нь `.jpg` нэртэй скрипт
upload хийвэл `ValidationError` өгнө). **Нээлттэй асуудал:** файлын хэмжээний дээд хязгаар
(`FILE_UPLOAD_MAX_MEMORY_SIZE`) эсвэл custom `clean_image()` validator тодорхой биш
тодорхойлогдоогүй — хэт том файл серверийн санах ойг дүүргэж болзошгүй. Энэ нь цаашдын
сайжруулалтын жагсаалтад орно (BL-05, [`lab2-user-stories-backlog.md`](lab2-user-stories-backlog.md)).

## 9. ALLOWED_HOSTS ба Host header halдлага

`ALLOWED_HOSTS` орчны хувьсагчаас (`DJANGO_ALLOWED_HOSTS`) уншигддаг бөгөөд dev-д л
`localhost,127.0.0.1` гэсэн аюулгүй анхдагчтай (`focus/settings.py:10`). Production-д энэ
хувьсагчийг заавал жинхэнэ домэйноор тохируулаагүй тохиолдолд Django өөрөө 400 Bad Request
буцаадаг тул Host header halдлагаас хамгаалагдсан.

## 10. Алдааны мессежээр мэдээлэл алдагдуулах (information leakage)

`DEBUG=False` үед Django-ийн дефолт 500 хуудас стек trace харуулахгүй. Гэхдээ Focus-д
custom 500 загвар байгаагүй тул Django-ийн англи, техникийн өнгөтэй "Server Error (500)"
хуудас хэрэглэгчид харагдана (Монгол хэлний UX-тэй нийцэхгүй). Үүнийг Лаб 9-д засав:
`market/templates/market/500.html` нэмж, алдааг `LOGGING`-ээр серверийн лог руу бичиж,
хэрэглэгчид зөвхөн найрсаг Монгол мессеж үзүүлнэ.

---

## Алдаатай аргументийг олж засах дасгал

> **Мэдэгдэл:** "Манай админ нэвтрэх хуудас зөвхөн `/manage/login/` гэдэг URL-тай тул
> халдагч олохгүй — тиймээс нэвтрэх оролдлогыг хязгаарлах шаардлагагүй, учир нь
> `security through obscurity` хангалттай."

**Алдаа хаана байна:** URL нь нууц биш — `robots.txt`, JS bundle, HTML `<link>`,
hyperlink, эсвэл зүгээр л `/manage/login/`-г таамаглах замаар хэн ч олох боломжтой
("admin", "manage", "login" гэдэг нь хамгийн түгээмэл замууд). "Obscurity" (далдлалт) нь
давхар хамгаалалтын нэг үе байж болох ч цорын ганц хамгаалалт болж чадахгүй — энэ бол
**"security through obscurity" классик алдаа**.

**Зөв засвар:** URL-ийг нууцлахаас илүү (1) hard хязгаартай rate-limit (энэ лабт
хэрэгжүүлсэн), (2) хүчтэй нууц үг шаардах, (3) (сонголтоор) 2FA, (4) амжилтгүй
оролдлогыг лог бичих нь жинхэнэ хамгаалалт. Focus дээр (1), (4)-ийг аль хэдийн
хэрэгжүүлсэн (`check_login_rate_limit`, `LOGGING`).
