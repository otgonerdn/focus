# Focus · Диаграмын багц

Эх сурвалж нь [use case диаграм](../focus-usecase-diagram.png): 4 оролцогч, 15 use case, 3 «include». Бусад бүх диаграмыг доорх арга зүйн дарааллаар нэг дугаар, нэг нэрээр холбож зурсан. Тэмдэглэгээ UML 2, бүгд нэг хүйтэн өнгийн загвартай.

## Арга зүйн дараалал (requirement → analysis → design)

| № | Юунаас | Юу гарна | Диаграм |
|---|---|---|---|
| 1 | Use case ↔ mock дэлгэц | Шаардлага, дэлгэцийн загвар | [use case](../focus-usecase-diagram.png), [mockups](../mockups/README.md) |
| 2 | Use case | Use case тодорхойлолт (main flow) | [use-case-spec](../use-case-spec.md), актор бүрийн зураг: [зочин, хэрэглэгч](../appendix/focus-uc-1-buyer.png), [борлуулагч](../appendix/focus-uc-2-seller.png), [admin](../appendix/focus-uc-3-admin.png) |
| 3 | Use case + mock | Activity (swimlane) | нэгдсэн [1](activity-overall-1.png), [2](activity-overall-2.png), [зочин](activity-guest.png), захиалах [1](activity-customer-order-1.png), [2](activity-customer-order-2.png), [хүлээн авах](activity-customer-receive.png), [борлуулагч](activity-seller.png), [admin](activity-admin.png) |
| 4 | Mock (display design) | ERD | [дэлгэц → ERD гаргалгаа](../focus-screen-erd.pdf), [физик загвар (crow's foot)](er.png), [концепцийн загвар (Chen)](../focus-er-chen.png) |
| 5 | Mock | Control class | [зочин](control-guest.png), [сагс, захиалга](control-customer-order.png), [цуцлах, авах, үнэлэх](control-customer-after.png), [борлуулагч](control-seller.png), [admin](control-admin.png) |
| 6 | ERD | Entity class, төлөв | [class](class.png), тайланд хоёр хэсгээр: [бараа](class-catalog.png), [захиалга](class-order.png) |
| 7 | Main flow ① + activity ② | Sequence (Boundary, Control, Entity) | `seq-*`, доорх хүснэгт |
| 8 | Sequence + ORM | Backend sequence | [захиалах](seqb-order.png), [төлбөр](seqb-payment.png), [цуцлах](seqb-cancel.png), [хүлээн авах, үнэлэх](seqb-receive.png) |
| 9 | ERD-ийн status + activity | State | [Order](state-order.png), [SubOrder](state-suborder.png), [Store](state-store.png), [Product](state-product.png) |
| 10 | State + class method + activity | Объекттой activity (объект `[төлөв]`) | [захиалга](objects-order.png), [цуцлалт](objects-cancel.png), [дэлгүүр, бараа](objects-store.png) |
| 11 | Class + mock | Back end ↔ Front end | [архитектур](architecture.png), [байршуулалт](deployment.png) |
| 12 | Олон дэлгэц → нэг control | Дараах, буцах, хадгалах, болих | [screens](screens.png) |

## Use case бүрийн холбоос

| UC | Use case | Activity | Sequence | Control · method | Entity |
|---|---|---|---|---|---|
| 1 | Бараа хайж үзэх | [guest](activity-guest.png) | [seq-uc01](seq-uc01.png) | `CatalogController.searchProducts()` | Product, Category, Review |
| 2 | Бүртгүүлэх | [guest](activity-guest.png) | [seq-uc02](seq-uc02.png) | `RegisterController.register()` | Customer |
| 3 | Сагсанд бараа нэмж, хасах | захиалах [1](activity-customer-order-1.png), [2](activity-customer-order-2.png) | [seq-uc03](seq-uc03.png) | `CartController.addToCart()`, `updateQuantity()` | Cart, CartItem |
| 4 | Бараа захиалах (4a хаяг, 4b төлбөр) | захиалах [1](activity-customer-order-1.png), [2](activity-customer-order-2.png) | [seq-uc04](seq-uc04.png), [төлбөр](seq-uc04b.png), [backend](seqb-order.png) | `CheckoutController.placeOrder()` | Order, SubOrder, OrderItem, Payment, Delivery, Product |
| 5 | Захиалга цуцлах | захиалах [1](activity-customer-order-1.png), [2](activity-customer-order-2.png), [хүлээн авах](activity-customer-receive.png) | [seq-cancel](seq-cancel.png), [backend](seqb-cancel.png) | `CancelOrderController.cancelOrder()` | Order, SubOrder, Payment, Product |
| 6 | Хүлээн авсныг баталгаажуулах | [хүлээн авах](activity-customer-receive.png) | [seq-receive-rate](seq-receive-rate.png), [backend](seqb-receive.png) | `ReceiptController.confirmReceived()` | SubOrder, Delivery, Order |
| 6a | «include» Бараа үнэлэх | [хүлээн авах](activity-customer-receive.png) | [seq-receive-rate](seq-receive-rate.png), [backend](seqb-receive.png) | `ReviewController.rateProduct()` | Review |
| 7 | Дэлгүүр нээж тохируулах | [борлуулагч](activity-seller.png) | [seq-uc07](seq-uc07.png) | `ShopController.registerSeller()`, `updateSettings()` | Seller, Store |
| 8 | Бараа нэмж, хасах, засах | [борлуулагч](activity-seller.png) | [seq-uc08](seq-uc08.png) | `ProductController.addProduct()`, `editProduct()`, `removeProduct()` | Product |
| 9 | Үнэ шинэчлэх | [борлуулагч](activity-seller.png) | [seq-uc09](seq-uc09.png) | `PriceController.setPrice()` | Product |
| 10 | Бараа орлого авах | [борлуулагч](activity-seller.png) | [seq-uc10](seq-uc10.png) | `StockController.receiveStock()` | Product, StockReceipt |
| 11 | Дэлгүүр баталгаажуулж, хаах | [admin](activity-admin.png) | [seq-uc11](seq-uc11.png) | `StoreApprovalController.approveStore()`, `closeStore()` | Store |
| 12 | Ангилал нэмж, засах | [admin](activity-admin.png) | [seq-uc12](seq-uc12.png) | `CategoryController.saveCategory()` | Category |
| 13 | Борлуулалтын статистик харах | [admin](activity-admin.png) | [seq-uc13](seq-uc13.png) | `StatisticsController.showDashboard()` | Order, SubOrder, Category |
| 14 | Захиалга харах | [борлуулагч](activity-seller.png) | [seq-seller-orders](seq-seller-orders.png) | `SellerOrderController.listOrders()` | SubOrder, OrderItem, Delivery |
| 15 | Төлбөр баталгаажуулах | [admin](activity-admin.png), захиалах [1](activity-customer-order-1.png), [2](activity-customer-order-2.png) | [орсон](seq-confirm-payment.png), [ороогүй](seq-uc15b.png), [backend](seqb-payment.png) | `PaymentController.confirmTransfer()`, `cancelOrder()` | Order, Payment, Product |

## Дахин зурах

```bash
node scripts/draw_diagrams.mjs
```

Сүлжээ шаардахгүй; `Chrome`-оор PNG болгоно (Playwright-ийг зэргэлдээх `../ifocus`-оос авна). Нэг диаграмыг нэрээр нь зурж болно: `node scripts/draw_diagrams.mjs seq-uc04`. Давхцсан хайрцаг, хайрцаг дундуур гарсан шугам, багтаагүй бичвэр байвал анхааруулна.

| Эх файл | Юуг зурдаг |
|---|---|
| `scripts/diagrams/spec-activity.mjs` | `activity-*`, `objects-*` |
| `scripts/diagrams/spec-sequence.mjs` | `seq-*`, `seqb-*` |
| `scripts/diagrams/spec-graph.mjs` | `class`, `control-*`, `state-*`, `architecture`, `deployment`, `screens`, `../appendix/focus-uc-*` |
| `scripts/diagrams/spec-er.mjs` | `er`, `../focus-er-chen` |
| `scripts/build_screen_erd.py` | `../focus-screen-erd.html` (дэлгэц бүрийн өгөгдөл → объект, атрибут; ERD-тэй тулгаж шалгана) |

## Тэмдэглэл

- **ERD хоёр түвшинтэй.** `er` нь физик загвар: бодит 15 хүснэгт, багана, төрөл, түлхүүр (`market/models.py`-тай тулгасан). `focus-er-chen` нь концепцийн загвар: 15 объект, холбоос, атрибут. Физик загварт нэвтрэх эрх `auth_user`-т байгаа тул ADMIN тусдаа хүснэгт биш; нэмэлт боломжийн баганыг «+ n багана» гэж тоогоор нь үлдээсэн.
- **Front end ↔ Back end.** Focus нь HTML-ийг сервер дээр угсардаг Django апп: нэвтрэлт нь session cookie + CSRF token. Тусдаа REST API, JWT байхгүй тул диаграмд зураагүй (хайлтын саналын нэг JSON хүсэлт бий).
- **Entity framework.** Django ORM нь энэ үүргийг гүйцэтгэнэ (`Product.objects`, `Order.objects`).
- **Control классын нэр** нь дизайны түвшний нэр. Хэрэгжилт нь `market/views_*.py`, бизнес дүрэм нь `market/services.py` (backend sequence дээр бодит нэрээр нь бичсэн).
- **Зочин** хүснэгт биш (бүртгүүлэх хүртэл мэдээлэл хадгалахгүй). **Admin** нь Django `User`-ийн `is_staff` (концепцийн ERD дээрх ADMIN нь логик объект).
- `Review` нь ямар захиалгынх болохоо хадгална (`order_id`); class диаграмд `Customer → Review → Product` холбоогоор, ER дээр FK-аар харагдана.
- **Figma (бүлгээр):** 40 диаграм нэг хуудсанд, тайлангийн бүлгийн дарааллаар [Focus диаграмууд](https://www.figma.com/design/FaH3t857COPREeTkH7ytdS) файлд байна. Дахин үүсгэх: `python3 scripts/build_figma_outline.py`, дараа нь `docs/figma/focus-diagrams.svg`-г Figma руу чирж оруулна.
- **Figma (хуучин самбар):** бүх диаграм, wireframe гурван самбараар [Focus · Диаграм самбар](https://www.figma.com/design/k0TDOrSJCQiO9wn30Ou1oK) файлд байна. Дахин үүсгэх: `python3 scripts/build_figma_boards.py`, дараа нь `docs/figma/*.svg` гурван файлыг Figma руу чирж оруулна.
- Хуучин хуулбар ([Figma](https://www.figma.com/design/1LlHewND2bW5UIrsTyuTGI), [FigJam](https://www.figma.com/board/6nRt1wwhyDF4GdZ0FfMRAl)) энэ шинэчлэлээс өмнөх хувилбар.
- Өмнөх диаграм, эх файлууд: [docs/archive/before-diagram-refresh-2026-12-14](../archive/before-diagram-refresh-2026-12-14/).
