# Лаб 11: Интерфэйс хөгжүүлэлт (Front-end) (Focus)

## Тодорхойлолт
Focus нь аль хэдийн HTML/CSS (Tailwind, dark mode-той) template-уудаар
бүтсэн, тусдаа localStorage демо хуудас биш. Иймд энэ лабыг удирдамжид
заасан 3 зарчмыг **одоо байгаа бодит хуудсан дээр** шалгаж, дутуу байсан
нэгийг нэмэх байдлаар хийв:

| Удирдамжийн зарчим | Байдал |
|---|---|
| Хариуцлагатай (responsive) дизайн | Байсан — `market/templates/market/partials/auth_shell_open.html` (`sm:` breakpoint, `max-w-md`), профайл хуудас (`max-w-2xl`, Tailwind). |
| Нэвтрэх/бүртгүүлэх tab | Байсан — нэг shell-д 2 tab (`tab == 'login'`/`'register'`), том дэлгүүрүүдийн загвар. |
| Хэрэглэгчийн төлөв (logged-in/out badge) | **Байгаагүй — энэ лабт нэмэв.** |

## Хэрэгжүүлэлт
`market/templates/market/account/profile.html`-д нэрний хажууд ногоон
"Нэвтэрсэн" badge нэмэв (`rounded-full bg-emerald-50 ... dark:bg-emerald-500/10`),
Лаб 10-д нэмсэн нэвтрэх түүхийн хүснэгтийг `overflow-x-auto`-гаар жижиг дэлгэцэд
хэвтээ гүйдэг болгосон — хоёулаа PDF-ийн жишээн дэх `.user-status.logged-in`/
`.history-table` санааг Focus-ийн бодит Tailwind хэв маягт тохируулсан хувилбар.

## Тест
`market/tests/test_profile_ui.py: test_status_badge_and_history_table_render` —
нэвтэрсэн хэрэглэгч профайл хуудсаа нээхэд badge болон responsive хүснэгтийн
wrapper хоёул render болсныг шалгана.

## Pull Request
Branch: `feature/profile-status-badge` нь `main` рүү нэгдсэн (локал merge,
`--no-ff`, commit [`merge`](../..)). Агуулга:
1. `feat: show a clear logged-in status badge on the profile page`.

## Үр дүн
- Шинэ тест 1, нийт тест 362-с 363 болов, бүгд ногоон.
- `flake8` цэвэр.
