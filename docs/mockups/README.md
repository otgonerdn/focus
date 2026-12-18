# MOCK дугаар ⇄ use case ⇄ Control класс

**MOCK01–MOCK17** нь [focus-wireframes](../focus-wireframes.html)-ийн 17 дэлгэц (дэвтэрт зурсан wireframe). Wireframe-ийн дугаар нь MOCK дугаартай нэг: «Дэлгэц 5» = **MOCK05**. Wireframe-ийг 2026-12-14-нд ажиллаж буй апптай нийцүүлж шинэчилсэн (MOCK16, MOCK17 нэмэгдсэн); хуучин нь `docs/archive/before-wireframe-update-2026-12-14/`.

Mockup бүр нь use case-ийн аль хэсгийг гүйцэтгэхийг, ямар Control классын ямар method дуудахыг доор заасан. Control класс бүр «MOCKnn · UCnn · ХХХController» шошготой диаграмд entity-тэйгээ харагдана:

| Диаграм | Use case | Control классууд |
|---|---|---|
| [control-guest](../diagrams/control-guest.png) | UC1, UC2 | `CatalogController`, `RegisterController` |
| [control-customer-order](../diagrams/control-customer-order.png) | UC3, UC4 (4a, 4b) | `CartController`, `CheckoutController` |
| [control-customer-after](../diagrams/control-customer-after.png) | UC5, UC6, UC6a | `CancelOrderController`, `ReceiptController`, `ReviewController` |
| [control-seller](../diagrams/control-seller.png) | UC7–UC10, UC14 | `ShopController`, `ProductController`, `PriceController`, `StockController`, `SellerOrderController` |
| [control-admin](../diagrams/control-admin.png) | UC11–UC13, UC15 | `StoreApprovalController`, `CategoryController`, `StatisticsController`, `PaymentController` |

Тэмдэглэгээ: `<<Control>>` нь use case-ийн урсгалыг зохицуулна. `<<Entity>>` нь ERD-ийн хүснэгт. Control-ын `-` private атрибут нь одоогийн хэрэглэгч ба ажиллаж буй өгөгдөл, `+` public method нь mockup дээрх үйлдэл. Шугам дээр үүрэг (role) ба давтамж (`1`, `0..*`) бичигдсэн.

## MOCK ⇄ use case-ийн хэсэг ⇄ Control

| MOCK | Wireframe (дэлгэц) | Хаяг | UC | UC-ийн аль хэсгийг гүйцэтгэх | Control · method | Код (view) |
|---|---|---|---|---|---|---|
| MOCK01 | Нүүр хуудас | `/` | UC1 | 1. Нүүрнээс ангилал, онцлох бараа сонгох | `CatalogController.showHome()`, `listCategories()` | `views_shop.home`, `categories` |
| MOCK02 | Барааны жагсаалт, хайлтын үр дүн | `/products/` | UC1 | 2. Шүүлтүүр, эрэмбэ, үгээр хайх | `CatalogController.browseProducts()`, `searchProducts()` | `views_shop.catalog` |
| MOCK03 | Барааны дэлгэрэнгүй | `/p/<id>/` | UC1 · UC3 | UC1: 3. Барааг дэлгэрэнгүй үзэх. UC3: «Сагсанд нэмэх» | `CatalogController.showProduct()`, `CartController.addToCart()` | `views_shop.product_detail`, `cart_add` |
| MOCK04 | Бүртгүүлэх (Нэвтрэх) | `/register/` | UC2 | Бүх алхам: нэр, утас, нууц үг | `RegisterController.register()` | `views_account.register_view` |
| MOCK05 | Сагс | `/cart/` | UC3 | Тоо өөрчлөх, хасах, «Захиалах» руу | `CartController.showCart()`, `updateQuantity()`, `removeFromCart()` | `views_shop.cart_view`, `cart_update` |
| MOCK06 | Бараа захиалах | `/checkout/` | UC4 | **4a** Хаяг оруулах, **4b** Төлбөр сонгох, захиалга үүсгэх (дансаар бол төлбөрийн хуудас) | `CheckoutController.enterAddress()`, `choosePayment()`, `placeOrder()`, `showPayment()`, `reportTransfer()` | `views_shop.checkout`, `pay`, `pay_report` |
| MOCK07 | Миний захиалга | `/orders/` | UC5 · UC6 | Захиалгаа сонгох; «Цуцлах», «Хүлээн авлаа»-д орох | `CancelOrderController.showOrder()`, `ReceiptController.confirmReceived()` | `views_shop.orders` |
| MOCK08 | Захиалгын дэлгэрэнгүй: цуцлах, хүлээн авах | `/orders/<дугаар>/` | UC5 · UC6 | UC5: цуцлах, нөөц буцах. UC6: дэлгүүр бүрийн «Хүлээн авлаа» | `CancelOrderController.cancelOrder()`, `ReceiptController.confirmReceived()` | `views_shop.order_cancel`, `confirm_received` |
| MOCK09 | Бараа үнэлэх | `/orders/<дугаар>/#review` | UC6a | «include»: од, сэтгэгдэл бичих | `ReviewController.showReviewForm()`, `rateProduct()` | `views_shop.review_create` |
| MOCK10 | Борлуулагчийн самбар | `/seller/` | UC7–UC10 | Борлуулагчийн use case бүрийн эхлэл цэс | `ShopController.showDashboard()` | `views_seller.dashboard` |
| MOCK11 | Бараа (борлуулагч) | `/seller/products/` | UC8 · UC9 · UC10 | UC8: жагсаалт, хасах. UC9: үнэ бичих. UC10: «Орлого», орлогын түүх | `ProductController.listProducts()`, `removeProduct()`, `PriceController.setPrice()`, `StockController.receiveStock()`, `listReceipts()` | `views_seller.products`, `product_delete`, `product_price`, `product_restock`, `stock_history` |
| MOCK12 | Дэлгүүр нээх · Дэлгүүрийн тохиргоо | `/seller/register/`, `/seller/shop/` | UC7 | 1. Бүртгүүлж дэлгүүр нээх. 2. Тайлбар, утас, хүргэлтийн үнэ тохируулах | `ShopController.registerSeller()`, `openStore()`, `updateSettings()` | `views_account.seller_register`, `views_seller.shop_settings` |
| MOCK13 | Бараа нэмэх (засах) | `/seller/products/new/`, `/seller/products/<id>/` | UC8 | Нэр, ангилал, үнэ, үлдэгдэл, зураг оруулж хадгалах | `ProductController.addProduct()`, `editProduct()` | `views_seller.product_create`, `product_edit` |
| MOCK14 | Админ: самбар (төлбөр, дэлгүүр, статистик) | `/manage/` | UC11 · UC13 · UC15 | UC11: дэлгүүр баталгаажуулах, хаах. UC15: шилжүүлгийн жагсаалт. UC13: үзүүлэлт, график, дэлгүүрээр борлуулалт | `StoreApprovalController.approveStore()`, `closeStore()`, `StatisticsController.showDashboard()`, `platformTotals()`, `salesByDay()`, `salesByCategory()`, `salesByStore()` | `views_manage.store_status`, `dashboard` |
| MOCK15 | Админ: ангилал | `/manage/categories/` | UC12 | Ангилал нэмэх, засах | `CategoryController.listCategories()`, `saveCategory()` | `views_manage.categories`, `category_save` |
| MOCK16 | Захиалга (борлуулагч) | `/seller/orders/` | UC14 | Хүргэх захиалгын утас, хаяг, бараа, дүнг харах | `SellerOrderController.listOrders()` | `views_seller.orders` |
| MOCK17 | Дансаар шилжүүлэх · Төлбөр баталгаажуулах | `/pay/<дугаар>/`, `/manage/` | UC4 (4b) · UC15 | Хэрэглэгч «Би шилжүүлсэн»; админ тулгаж баталгаажуулах, цуцлах | `CheckoutController.reportTransfer()`, `PaymentController.listTransfers()`, `confirmTransfer()`, `cancelOrder()` | `views_shop.pay`, `pay_report`, `views_manage.confirm_transfer_view`, `cancel_order_view` |

## Ажиллаж буй системийн дэлгэц (mockups) аль MOCK-д хамаарах вэ

`docs/mockups/*.png` нь wireframe-тэй адил дэлгэцийг бодит системээс авсан зураг. Нэг MOCK нь хэд хэдэн зурагтай байж болно:

| MOCK | Зураг |
|---|---|
| MOCK01 | `00-guest-home`, `00b-guest-categories` |
| MOCK02 | `01-guest-browse`, `02-guest-search` |
| MOCK03 | `03-guest-product` |
| MOCK04 | `04-guest-register` |
| MOCK05 | `05-customer-cart` |
| MOCK06 | `06-customer-checkout-address`, `07-customer-payment` |
| MOCK07 | (`/orders/` жагсаалт: зөвхөн утсан дээрх `mobile/m4-orders`) |
| MOCK08 | `08-customer-order-cancel`, `09-customer-confirm-receipt` |
| MOCK09 | `10-customer-rate-goods` |
| MOCK10 | `11a-seller-dashboard` |
| MOCK11 | `13-seller-products`, `13b-seller-update-price`, `13c-seller-receive-goods`, `15-seller-receive-history` |
| MOCK12 | `12-seller-register`, `11-seller-shop-settings` |
| MOCK13 | `14-seller-product-form` |
| MOCK14 | `16-admin-approve-and-close-shops`, `16a-admin-dashboard`, `16b-admin-statistics-totals`, `16c-admin-statistics-per-shop` |
| MOCK15 | `17-admin-categories` |
| MOCK16 | зураг хараахан аваагүй (`/seller/orders/`) |
| MOCK17 | `07-customer-payment` |

Бүгдийг нэг хуудсанд: [contact-sheet.png](contact-sheet.png).

## Тэмдэглэл

- Control классын method нь дизайны түвшний нэр. Яг хэрэгжилт нь «Код (view)» баганад, бизнес дүрэм нь `market/services.py`-д ([traceability.md](../traceability.md)).
- Нэг дэлгэц хэд хэдэн use case-ийг хамарч болно (MOCK03, 07, 08, 11, 14, 17), тэр үед method бүр өөрийн use case-ийн дугаартайгаар «UC-ийн аль хэсэг» баганад задарсан.
- MOCK10 (самбар) нь тусдаа use case биш, UC7–UC10-ын эхлэх цэс тул `ShopController`-т холбосон.
