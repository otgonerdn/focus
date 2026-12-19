# Лаб 10: Хоёрдогч Sprint - Дэвшилтэт функцууд (Focus)

## Сонгосон User Story
Удирдамжийн 4 заавал функцийг Focus-ийн бодит кодонд хэрэгжүүлэв (жишээ, нэг
хуудастай localStorage демо биш):
1. **Нэвтрэх систем** — аль хэдийн байсан (Лаб 1-9): `market/views_account.py`,
   утасны дугаар + нууц үгээр бүртгүүлэх/нэвтрэх/гарах.
2. **Мэдээллийн сантай интеграц** — аль хэдийн SQLite/Postgres дээр ажилладаг
   Django ORM ашигладаг.
3. **Нэвтрэх түүх** *(энэ лабт шинээр нэмсэн)* — `LoginAttempt` загвар
   (`market/models.py`), нэвтрэх оролдлого бүрийг (амжилттай/амжилтгүй) хадгална.
4. **Интеграци тест** *(шинээр)* — `market/tests/test_login_history.py`.

## Хэрэгжүүлэлт
- `LoginAttempt(identifier, success, created_at)` — Лаб 6-гийн cache-д суурилсан
  `check_login_rate_limit`-тэй зэрэгцэн ажиллана (rate-limit нь түр хугацааны
  түгжээ, `LoginAttempt` бол байнгын түүх).
- `record_login_failure`/`record_login_success` (`market/services.py`) — одоо
  cache-ийг шинэчлэхийн зэрэгцээ `LoginAttempt` мөр үүсгэнэ.
- `recent_login_attempts(key, limit=5)` — хэрэглэгчийн өөрийн сүүлийн 5
  оролдлогыг шинээс хуучин руу буцаана, профайл хуудсанд ашиглана.
- `profile` view (`views_account.py`) — `login_history` context нэмсэн.

## Интеграци тест (Red → Green)
`test_full_register_login_history_logout_flow`: бүртгүүлэх → гарах → буруу
нууц үгээр нэвтрэх (амжилтгүй бичигдэнэ) → зөв нэвтрэх (амжилттай бичигдэнэ) →
профайл хуудсанд 2 мөр, шинээс хуучин руу эрэмбэлэгдсэн эсэхийг шалгах → гарах →
профайл дахин хаалттай эсэхийг шалгах. Энэ нь зөвхөн нэг функцийг биш, **4
функцийг хамтад нь нэг урсгалаар** шалгадаг тул удирдамжийн "Интеграци тест"
шаардлагыг хангана.

## Pull Request
Branch: `feature/login-history` нь `main` рүү нэгдсэн (локал merge, `--no-ff`,
commit [`8047aa8`](../..)). Агуулга:
1. [`9e39ba4`](../..) `feat: persist login attempt history and show it on the profile page`.

## Үр дүн
- Шинэ тест 1, нийт тест 361-с 362 болов, бүгд ногоон.
- `flake8` цэвэр, `makemigrations --check` шинэ migration-той тул давхцахгүй.
