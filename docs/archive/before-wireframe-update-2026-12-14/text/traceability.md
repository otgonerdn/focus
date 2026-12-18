# Use case ⇄ Mock дэлгэц ⇄ Controller ⇄ ER диаграм

Нэг use case бүрийг дөрвөн талаас нь холбоно: **mock дэлгэц** (`docs/mockups/`), **controller** (view функц), **service** (бизнес дүрэм), **ER диаграмын entity** ([focus-er.mmd](focus-er.mmd)).
Эх сурвалж нь use case диаграм ([focus-usecase-diagram.png](focus-usecase-diagram.png)): 4 оролцогч, 15 use case, 3 «include».

Тэмдэглэгээ: **C** үүсгэнэ · **R** уншина · **U** шинэчилнэ · **D** устгана.

## 1. Холбоосын хүснэгт

| № | Use case | Mock дэлгэц | Хуудас | Controller | Service | ER entity |
|---|---|---|---|---|---|---|
| 1 | Бараа хайж үзэх (Зочин) | [00](mockups/00-guest-home.png) · [00b](mockups/00b-guest-categories.png) · [01](mockups/01-guest-browse.png) · [02](mockups/02-guest-search.png) · [03](mockups/03-guest-product.png) | `/`, `/products/`, `/categories/`, `/p/<id>/` | [home](../market/views_shop.py#L145) · [catalog](../market/views_shop.py#L225) · [categories](../market/views_shop.py#L308) · [product_detail](../market/views_shop.py#L331) | — (зөвхөн уншина) | PRODUCT R · CATEGORY R · STORE R · REVIEW R |
| 2 | Бүртгүүлэх (Зочин) | [04](mockups/04-guest-register.png) | `/register/` | [register_view](../market/views_account.py#L35) | [register_customer](../market/services.py#L54) | CUSTOMER C |
| 3 | Сагсанд бараа нэмж, хасах | [05](mockups/05-customer-cart.png) | `/cart/`, `/cart/add/<id>/`, `/cart/update/<id>/` | [cart_view](../market/views_shop.py#L381) · [cart_add](../market/views_shop.py#L401) · [cart_update](../market/views_shop.py#L421) | [CartService](../market/services.py#L262) | CART C · CART_ITEM C U D · PRODUCT R |
| 4 | Бараа захиалах | [06](mockups/06-customer-checkout-address.png) · [07](mockups/07-customer-payment.png) | `/checkout/`, `/pay/<no>/` | [checkout](../market/views_shop.py#L441) · [pay](../market/views_shop.py#L492) · [pay_confirm](../market/views_shop.py#L503) | [place_order](../market/services.py#L417) · [payment_options](../market/services.py#L390) | ORDER C · SUB_ORDER C · ORDER_ITEM C · PAYMENT C · DELIVERY C · PRODUCT U (үлдэгдэл хасна) · CUSTOMER U (хаяг) · CART_ITEM D (сагс хоосорно) |
| 4a | «include» Хаяг оруулах | [06](mockups/06-customer-checkout-address.png) | `/checkout/` | [checkout](../market/views_shop.py#L441) | [place_order](../market/services.py#L417) | ORDER (`phone`, `address`) · DELIVERY (`address`) · CUSTOMER U (`city`, `district`, `khoroo`, `building`) |
| 4b | «include» Төлбөр сонгох | [07](mockups/07-customer-payment.png) | `/checkout/`, `/pay/<no>/` | [checkout](../market/views_shop.py#L441) · [pay](../market/views_shop.py#L492) | [payment_options](../market/services.py#L390) | ORDER (`payment_method`, `payment_status`) · PAYMENT C |
| 5 | Захиалга цуцлах | [08](mockups/08-customer-order-cancel.png) | `/orders/<no>/` | [order_cancel](../market/views_shop.py#L540) | [cancel_unpaid](../market/services.py#L573) | ORDER U (`payment_status`) · SUB_ORDER U (`status`) · PAYMENT U · PRODUCT U (үлдэгдэл буцна) |
| 6 | Хүлээн авсныг баталгаажуулах | [09](mockups/09-customer-confirm-receipt.png) | `/orders/<no>/` | [confirm_received](../market/views_shop.py#L716) | [receive_sub_order](../market/services.py#L645) | SUB_ORDER U (`status`) · DELIVERY U (`delivered_at`) |
| 6a | «include» Бараа үнэлэх | [10](mockups/10-customer-rate-goods.png) | `/orders/<no>/#review` | [review_create](../market/views_shop.py#L734) | [submit_review](../market/services.py#L733) | REVIEW C · ORDER_ITEM R · PRODUCT R |
| 7 | Дэлгүүр нээж тохируулах (Борлуулагч) | [12](mockups/12-seller-register.png) · [11](mockups/11-seller-shop-settings.png) · [11a](mockups/11a-seller-dashboard.png) | `/seller/register/`, `/seller/shop/` | [seller_register](../market/views_account.py#L67) · [shop_settings](../market/views_seller.py#L442) | [register_seller](../market/services.py#L65) | SELLER C · STORE C (`status = pending`) · STORE U |
| 8 | Бараа нэмж, хасах, засах | [13](mockups/13-seller-products.png) · [14](mockups/14-seller-product-form.png) | `/seller/products/`, `/seller/products/new/`, `/seller/products/<id>/`, `/seller/products/<id>/delete/` | [products](../market/views_seller.py#L146) · [product_create](../market/views_seller.py#L189) · [product_edit](../market/views_seller.py#L202) · [product_delete](../market/views_seller.py#L264) | `ProductForm` | PRODUCT C U D · CATEGORY R (захиалгад орсон бараа устахгүй, `status = hidden` болно) |
| 9 | Үнэ шинэчлэх | [13b](mockups/13b-seller-update-price.png) | `/seller/products/<id>/price/` | [product_price](../market/views_seller.py#L238) | [set_price](../market/services.py#L766) | PRODUCT U (`price`) |
| 10 | Бараа орлого авах | [13c](mockups/13c-seller-receive-goods.png) · [15](mockups/15-seller-receive-history.png) | `/seller/products/<id>/restock/`, `/seller/stock/` | [product_restock](../market/views_seller.py#L224) · [stock_history](../market/views_seller.py#L250) | [receive_stock](../market/services.py#L752) | STOCK_RECEIPT C · PRODUCT U (`stock`) |
| 11 | Дэлгүүр баталгаажуулж, хаах (Admin) | [16](mockups/16-admin-approve-and-close-shops.png) | `/manage/login/`, `/manage/`, `/manage/stores/<id>/status/` | [login_view](../market/views_manage.py#L19) · [dashboard](../market/views_manage.py#L32) · [store_status](../market/views_manage.py#L82) | — | STORE U (`status`: pending → active → blocked) |
| 12 | Ангилал нэмж, засах (Admin) | [17](mockups/17-admin-categories.png) | `/manage/categories/`, `/manage/categories/save/` | [categories](../market/views_manage.py#L164) · [category_save](../market/views_manage.py#L185) | [save_category](../market/services.py#L788) | CATEGORY C U |
| 13 | Борлуулалтын статистик харах (Admin) | [16a](mockups/16a-admin-dashboard.png) · [16b](mockups/16b-admin-statistics-totals.png) · [16c](mockups/16c-admin-statistics-per-shop.png) | `/manage/` | [dashboard](../market/views_manage.py#L32) | [platform_stats](../market/services.py#L932) · [sales_by_day](../market/services.py#L955) · [sales_by_category](../market/services.py#L973) | ORDER R (`payment_status`) · SUB_ORDER R · ORDER_ITEM R · STORE R · CATEGORY R |
| 14 | Захиалга харах (Борлуулагч) | — | `/seller/orders/` | [orders](../market/views_seller.py) | — (зөвхөн уншина) | SUB_ORDER R · ORDER_ITEM R · DELIVERY R · ORDER R |
| 15 | Төлбөр баталгаажуулах (Admin) | — | `/manage/`, `/manage/orders/<id>/confirm/` | [confirm_transfer_view](../market/views_manage.py) | [confirm_transfer](../market/services.py) | ORDER U (`payment_status`) · PAYMENT U |

## 2. Entity тус бүр аль use case-д ашиглагддаг вэ

| ER entity | Use case |
|---|---|
| CUSTOMER | 2 (C) · 4a (U) |
| SELLER | 7 (C) |
| ADMIN | 11, 12, 13 (нэвтэрнэ; Django `User` дээрх `is_staff`, тусдаа хүснэгтгүй) |
| STORE | 1 (R) · 7 (C U) · 11 (U) · 13 (R) |
| CATEGORY | 1 (R) · 8 (R) · 12 (C U) · 13 (R) |
| PRODUCT | 1 (R) · 3 (R) · 4 (U) · 5 (U) · 8 (C U D) · 9 (U) · 10 (U) |
| STOCK_RECEIPT | 10 (C) |
| CART, CART_ITEM | 3 (C U D) · 4 (D) |
| ORDER | 4 (C) · 5 (U) · 13 (R) |
| SUB_ORDER | 4 (C) · 5 (U) · 6 (U) · 13 (R) |
| ORDER_ITEM | 4 (C) · 6a (R) · 13 (R) |
| PAYMENT | 4b (C) · 5 (U) |
| DELIVERY | 4 (C) · 6 (U) |
| REVIEW | 1 (R) · 6a (C) |

Хоосон мөр байхгүй: ER диаграмын 15 entity бүр дор хаяж нэг use case-д хэрэглэгддэг.

## 3. Тэмдэглэл

- **Admin** нь тусдаа хүснэгт биш. Нэвтрэлт нь Django `User` (`is_staff = True`), баталгаажуулалт нь `Store.status`-ыг өөрчилнө. ER диаграм дээрх ADMIN → STORE, ADMIN → CATEGORY холбоо нь use case-ийн логик холбоо, FK биш.
- `password` нь `User` хүснэгтэд хадгалагддаг, `Customer`, `Seller` хүснэгтэд биш.
- Автомат тест нь use case бүрд [test_diagram.py](../market/tests/test_diagram.py) дотор бий (нэрсийг [use-case-spec.md](use-case-spec.md) хүснэгтээс үз).
- Энэ хүснэгт нь анхдагч (core) горимыг тайлбарлана. `FOCUS_EXTRAS=1` үеийн нэмэлтүүд (QPay, чат, санхүү г.м.) энд ороогүй.

## 4. Диаграмын холбоос

Activity, sequence, class диаграмыг use case бүртэй нь холбосон хүснэгт: [diagrams/README.md](diagrams/README.md). Класс бүр ER entity-тэйгээ нэртэй (`SUB_ORDER` → `SubOrder`), method бүр use case-ийн дугаартай (`UC1`–`UC13`).

## 5. MOCK дугаар ба Control класс

Wireframe-ийн 15 дэлгэц MOCK01–MOCK15 дугаартай (Дэлгэц 5 = MOCK05), use case бүрт нэг Control класс (`<<Control>>`) харгалзана, entity-тэй нь холбосон: [mockups/README.md](mockups/README.md) (дэлгэц бүр use case-ийн аль хэсгийг гүйцэтгэх), диаграм: [control-guest](diagrams/control-guest.png), [control-customer-order](diagrams/control-customer-order.png), [control-customer-after](diagrams/control-customer-after.png), [control-seller](diagrams/control-seller.png), [control-admin](diagrams/control-admin.png).
