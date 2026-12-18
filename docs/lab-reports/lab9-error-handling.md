# Лаб 9: Гадаад сан, алдааны менежмент (Focus)

## Гадаад сангийн менежмент
`requirements-dev.txt`-д `flake8`, `black`, `coverage`, `pip-audit` нэмэв (Лаб 6/8).
`pip-audit` одоогоор 0 эмзэг байдал мэдээлж байна (Лаб 8).

## Өөрийн домэйн алдааны класс
Focus-д **аль хэдийн байсан** `ServiceError` (`market/services.py`) бол Django-ийн
стандарт exception-уудаас тусдаа, цорын ганц домэйн алдааны класс. Бүх 15+ view-д
ижил хэв маягаар баригдаж (`except ServiceError as e: messages.error(request, str(e))`),
хэрэглэгчид аюулгүй Монгол мессеж харуулдаг — энэ нь Focus-ийн **аль хэдийн байсан**
төвлөрсөн алдааны загвар.

## Шинээр нэмсэн хэсэг (энэ лаб)

### Найрсаг 500 хуудас
Өмнө нь custom 500 template байгаагүй тул production-д Django-ийн англи, техникийн
өнгөтэй анхдагч хуудас харагдах байсан (Лаб 7, асуулт 10-д тэмдэглэсэн). TDD:
1. **Red:** `test_server_error_page_is_in_mongolian_and_hides_the_traceback`
   (`RequestFactory`-аар `server_error()`-г шууд дуудаж шалгасан, учир нь Django-ийн
   test client анхдагчаар exception-ийг дахин шидэж, handler500-г бодитоор туршихад
   нэмэлт тохиргоо (`raise_request_exception=False`) шаарддаг — функцийг шууд unit
   test хийх нь илүү хурдан бөгөөд баталгаатай).
2. **Green:** `market/views_shop.py: server_error()` + `market/templates/market/500.html`
   + `focus/urls.py: handler500 = 'market.views_shop.server_error'`.

### Файлд бичигддэг ротацитай лог
Өмнө нь зөвхөн консол handler байсан (сервер унтарвал лог алга болно). Нэмэв:
`logging.handlers.RotatingFileHandler` (`logs/focus.log`, 5MB × 3 файл),
зөвхөн `DEBUG=0` (production) үед асна.

### Оролтын баталгаажуулалт — байгаа жишээ
Шинээр нэмэх шаардлагагүй: `phone_validator` (`market/models.py`), `PhoneLoginForm`/
`CheckoutForm` (`market/forms.py`), `COD_MAX_AMOUNT` зэрэг нь аль хэдийн бодит,
тестлэгдсэн жишээнүүд.

## Ухамсартай тодорхойлсон хязгаарлалт
Django-д дэлхий нийтийн нэг `process_exception` middleware бичиж болох ч одоогийн
15 view-ийн тогтсон хэв маягийг (`except ServiceError`) өөрчлөх эрсдэлтэй тул энэ
лабт хийгдээгүй — ил тод тэмдэглэв, нуугдаагүй. Серверээс бүхэлд нь render хийдэг
(MPA) тул SPA-д хэрэгтэй client-талын error boundary concept хэрэггүй; үүнийг
`handler404`/`handler500` орлуулдаг.

## Үр дүн
Шинэ тест 1, нийт тест 360→361, бүгд ногоон.
