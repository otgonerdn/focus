# Focus · Диаграмын багц

Бүх диаграм нэг use case-ийн дугаараар (**UC1–UC13**) болон нэг нэрээр холбогдоно: use case → activity → sequence → class → ER → mock → controller.
Эх сурвалж нь [use case диаграм](../focus-usecase-diagram.png). Хүснэгтийн дэлгэрэнгүй (controller, service, mock) нь [traceability.md](../traceability.md)-д.

## Нэг загвар, нэг өнгө

| Оролцогч | Өнгө | Activity дээр | Class дээр | ER дээр |
|---|---|---|---|---|
| Зочин | саарал хөх | эгнээ «Зочин» | `Guest` (хадгалагдахгүй) | — |
| Хэрэглэгч | цэнхэр | эгнээ «Хэрэглэгч» | `Customer`, `Cart`, `CartItem` | CUSTOMER, CART, CART_ITEM |
| Борлуулагч | усан цэнхэр | эгнээ «Борлуулагч» | `Seller` | SELLER |
| Admin | нил ягаан | эгнээ «Admin» | `Admin` | ADMIN |
| Систем | маргад ногоон | эгнээ «Систем» | `Service` давхарга | — |
| Дэлгүүр, бараа | маргад ногоон | — | `Store`, `Category`, `Product`, `StockReceipt` | STORE, CATEGORY, PRODUCT, STOCK_RECEIPT |
| Захиалга | индиго | — | `Order`, `SubOrder`, `OrderItem`, `Payment`, `Delivery` | ORDER, SUB_ORDER, ORDER_ITEM, PAYMENT, DELIVERY |
| Үнэлгээ | хар хөх | — | `Review` | REVIEW |

Класс бүрийн нэр = ER entity-ийн нэр (`SUB_ORDER` → `SubOrder`). Класс бүр дээр `ER · ХҮСНЭГТ` гэж бичсэн. Method бүрийн баруун талд use case-ийн дугаар байна.
Activity дээрх алхам бүр `UCn` тэмдэгтэй. Sequence дээрх бүлэг бүр `UCn · Class: Класс.method() · ER: ХҮСНЭГТҮҮД` гэсэн тэмдэглэгээтэй.

Бүх өнгө хүйтэн өнгийн гамд байна. Use case диаграм дээр оролцогч болон түүний use case-ууд мөн адил өнгөтэй.

## Use case бүрийн холбоос

| UC | Use case | Activity | Sequence | Class (method) | ER entity |
|---|---|---|---|---|---|
| 1 | Бараа хайж үзэх | [guest](activity-guest.png) | [seq-guest](seq-guest.png) | `Guest.browseProducts()` | PRODUCT, CATEGORY, STORE, REVIEW |
| 2 | Бүртгүүлэх | [guest](activity-guest.png) | [seq-guest](seq-guest.png) | `Guest.register()` | CUSTOMER, CART |
| 3 | Сагсанд бараа нэмж, хасах | [customer-order](activity-customer-order.png) | [seq-order](seq-order.png) | `Customer.addToCart()`, `removeFromCart()` | CART, CART_ITEM |
| 4 | Бараа захиалах | [customer-order](activity-customer-order.png) | [seq-order](seq-order.png) | `Customer.placeOrder()` | ORDER, SUB_ORDER, ORDER_ITEM, PAYMENT, DELIVERY, PRODUCT |
| 4a | «include» Хаяг оруулах | [customer-order](activity-customer-order.png) | [seq-order](seq-order.png) | `Customer.enterAddress()` | ORDER, DELIVERY, CUSTOMER |
| 4b | «include» Төлбөр сонгох | [customer-order](activity-customer-order.png) | [seq-order](seq-order.png) | `Customer.choosePayment()` | ORDER, PAYMENT |
| 5 | Захиалга цуцлах | [customer-receive](activity-customer-receive.png) | [seq-cancel](seq-cancel.png) | `Customer.cancelOrder()` | ORDER, SUB_ORDER, PAYMENT, PRODUCT |
| 6 | Хүлээн авсныг баталгаажуулах | [customer-receive](activity-customer-receive.png) | [seq-receive-rate](seq-receive-rate.png) | `Customer.confirmReceived()` | SUB_ORDER, DELIVERY |
| 6a | «include» Бараа үнэлэх | [customer-receive](activity-customer-receive.png) | [seq-receive-rate](seq-receive-rate.png) | `Customer.rateProduct()` | REVIEW |
| 7 | Дэлгүүр нээж тохируулах | [seller](activity-seller.png) | [seq-seller-shop](seq-seller-shop.png) | `Seller.openStore()` | SELLER, STORE |
| 8 | Бараа нэмж, хасах, засах | [seller](activity-seller.png) | [seq-seller-shop](seq-seller-shop.png) | `Seller.addProduct()`, `editProduct()`, `removeProduct()` | PRODUCT |
| 9 | Үнэ шинэчлэх | [seller](activity-seller.png) | [seq-seller-price-stock](seq-seller-price-stock.png) | `Seller.setPrice()` | PRODUCT |
| 10 | Бараа орлого авах | [seller](activity-seller.png) | [seq-seller-price-stock](seq-seller-price-stock.png) | `Seller.receiveStock()` | PRODUCT, STOCK_RECEIPT |
| 11 | Дэлгүүр баталгаажуулж, хаах | [admin](activity-admin.png) | [seq-seller-shop](seq-seller-shop.png) | `Admin.approveStore()`, `closeStore()` | STORE |
| 12 | Ангилал нэмж, засах | [admin](activity-admin.png) | [seq-admin](seq-admin.png) | `Admin.saveCategory()` | CATEGORY |
| 13 | Борлуулалтын статистик харах | [admin](activity-admin.png) | [seq-admin](seq-admin.png) | `Admin.viewSalesStats()` | ORDER, SUB_ORDER, ORDER_ITEM, STORE, CATEGORY |

Бүх use case-ийг нэг дор харуулсан зураг: [activity-overall](activity-overall.png). Бүх класс: [class](class.png). Бүх хүснэгт: [er](er.png).

## Файлууд

| Төрөл | Файл | Хэрхэн зурсан |
|---|---|---|
| Activity (swimlane) | `activity-overall`, `activity-guest`, `activity-seller`, `activity-customer-order`, `activity-customer-receive`, `activity-admin` (`.svg`, `.png`) | `scripts/diagrams/specs.mjs` → `node scripts/draw_diagrams.mjs` |
| Class | `class.svg`, `class.png` | `scripts/diagrams/classspec.mjs` → `node scripts/draw_diagrams.mjs class` |
| Sequence | `seq-*.mmd` → `.svg`, `.png` | `node scripts/render_diagrams.mjs` (Mermaid 11) |
| ER | `er.mmd` → `er.svg`, `er.png` (`../focus-er.mmd`-тэй ижил) | `node scripts/render_diagrams.mjs er` |

`render_diagrams.mjs` нь CDN-ээс Mermaid ачаалдаг тул сүлжээ шаардана. Activity болон class диаграмыг өөрсдийн зурагч гаргадаг (сүлжээ шаардахгүй), `Chrome`-оор PNG болгоно.

## Тэмдэглэл

- `Guest` класс нь use case диаграмын «Хэрэглэгч нь Зочныг өргөтгөнө» холбоог илэрхийлнэ. Тусдаа хүснэгт байхгүй (бүртгүүлэх хүртэл зочны мэдээлэл хадгалагдахгүй).
- `Admin` нь тусдаа хүснэгт биш: Django `User` дээрх `is_staff` (ER дээрх ADMIN нь логик entity).
- `STOCK_RECEIPT.store_id` нь `PRODUCT.store_id`-аас гарах давхар FK тул class диаграмд тусад нь зураагүй, ER дээр байгаа.
- `Review.order_id` нь ER дээр FK, харин class диаграмд `Customer → Review → Product` гэсэн use case-ийн холбоогоор л харуулсан.
- FigJam/Figma: activity ба class — [Focus · Diagrams (Figma)](https://www.figma.com/design/1LlHewND2bW5UIrsTyuTGI), ER ба sequence — [FigJam board](https://www.figma.com/board/6nRt1wwhyDF4GdZ0FfMRAl).

## Control ба Entity диаграм

Wireframe дэлгэц бүрийн (MOCK01–MOCK15) Control классыг entity-тэй нь харуулсан 5 диаграм. Дэлгэц ⇄ use case-ийн хэсэг ⇄ method-ын хүснэгт: [../mockups/README.md](../mockups/README.md).

| Файл | Use case |
|---|---|
| [control-guest](control-guest.png) | UC1, UC2 |
| [control-customer-order](control-customer-order.png) | UC3, UC4 (4a, 4b) |
| [control-customer-after](control-customer-after.png) | UC5, UC6, UC6a |
| [control-seller](control-seller.png) | UC7–UC10 |
| [control-admin](control-admin.png) | UC11–UC13 |

Эх файл `control-*.mmd`, зурах: `node scripts/render_diagrams.mjs control-guest control-customer-order control-customer-after control-seller control-admin`.
