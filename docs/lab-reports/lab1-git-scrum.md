# Лаб 1: Хөгжүүлэлтийн орчин, Git/GitHub, багийн тохиргоо (Focus)

## Зорилго
Хувилбар удирдлагын орчин бэлтгэх, баг/Scrum үүргийг тодорхойлох.

## Юу хийсэн
- `git init`, `.gitignore`-г шалгаж нэмэлт (`demo.sqlite3*`, `logs/`, `.DS_Store`,
  `focus_app/build/`) оруулав, хуучин төсөлд байсан боловч бүртгэгдээгүй байсан.
- Анхны commit: бүх одоо байгаа код, баримт бичиг, диаграм (1591 файл, ~220MB).
- Branch конвенц, commit мессежийн стандарт (Conventional Commits) баталж
  [`CONTRIBUTING.md`](../../CONTRIBUTING.md)-д бичив.
- PR template: [`.github/pull_request_template.md`](../../.github/pull_request_template.md).
- `README.md`-д "Хөгжүүлэлтийн баг" хэсэг нэмэв.

## Багийн гишүүд ба Scrum үүрэг

| Гишүүн | Үүрэг | Тайлбар |
|---|---|---|
| Д. Отгон-Эрдэнэ | Product Owner, Scrum Master, Developer | Ганц хүний төсөл тул 3 үүргийг хавсран гүйцэтгэнэ ✔ |

Лабораторийн ажлын шаардлага 6 хүний баг (Scrum Master, PO, 4 Developer, Planning
Poker, pair programming гэх мэт) дээр үндэслэдэг. Focus дээр ганцаараа хийгдэж байгаа
тул эдгээр багийн зан төлвийг (✔ бүрэн хийсэн / ◐ хэсэгчлэн адаптаци / ✘ хэрэгжээгүй)
дараах тэмдэглэгээгээр тайландаа тэмдэглэнэ:

- ✔ Git clone/branch/commit/push, PR, CONTRIBUTING.md, PR template.
- ◐ Scrum ёслолууд (Daily stand-up, Sprint review), ганцаарчилсан тэмдэглэл хэлбэрээр.
- ✘ Pair programming, Planning Poker, багийн код review (2+ хүн шаарддаг тул физикийн
  хувьд боломжгүй тул үүний оронд өөрийн гараар код хянасан (Лаб 6-г үз).

## Гит түүх (товчилсон)
```
1d3f935 Initial commit: Focus marketplace (Django 4.2) + Flutter app + coursework docs
9a898c1 fix: upgrade Django 4.2 to 5.2 LTS for Python 3.14 compatibility
6bb7c94 docs: add Scrum team section, CONTRIBUTING, PR template, lint config
```

## GitHub дээрх жишээ repo
Лабораторийн ажлын удирдамжид заасан "Алхам 6" (my-first-project нэртэй, яг
тухайн README загвараар) бие даасан дадлагыг GitHub дээр тусад нь хийж,
push хийсэн нь баталгаажсан: `github.com/otgonerdn/my-first-project`
(1 commit, README.md). Ингэснээр GitHub бүртгэл үүсгэх, repo үүсгэх, clone,
`git add`/`commit`/`push`, GitHub дээр commit харуулах гэсэн гүйцэтгэлийн
бүх шалгуур хангагдсан.

## Нээлттэй асуудал
Энэ тайланд дүрсэлсэн Focus-ийн бодит хөгжүүлэлт (Лаб 2-11) нь тусдаа, илүү том
локал repo дотор хийгдсэн бөгөөд энэ сешн дотор GitHub руу push хийгдээгүй
(нийтэд харагдах үйлдэл тул тусгай зөвшөөрөл шаардана). Хэрэглэгч хүсвэл Focus
repo-г GitHub руу push хийх боломжтой (тусдаа асуулт, Лаб 1-ийн шаардлагад
хамаарахгүй).
