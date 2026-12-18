// Бие даалтын тайлангийн бичвэр. Бүтэц нь scripts/build_thesis.js-д.
// Тоо баримтыг энд бичсэн газрууд: 354 тест, гүйцэтгэлийн хэмжилт (2026.12.14, demo.sqlite3: 76 бараа, 10 дэлгүүр).

const ACTORS = [
  ['Зочин', 'Нэвтрээгүй зочин. Бараа хайж үзэх, бүртгүүлэх боломжтой. Сагслах, захиалах боломжгүй.'],
  ['Хэрэглэгч', 'Бүртгүүлсэн худалдан авагч. Зочны бүх боломжийг эзэмшинэ (generalization). Бараа сагслах, захиалах, захиалга цуцлах, хүлээн авснаа баталгаажуулах, бараа үнэлэх боломжтой.'],
  ['Борлуулагч', 'Дэлгүүрийн эзэн. Зөвхөн өөрийн дэлгүүр, өөрийн бараа, өөрийн захиалгыг харна.'],
  ['Admin', 'Дэлгүүрийг баталгаажуулж хаах, ангилал нэмж засах, борлуулалтын статистик харах, шилжүүлсэн төлбөрийг баталгаажуулах эрхтэй. Django-гийн User (is_staff) эрхээр нэвтэрнэ.'],
];

const STORIES = [
  'Зочин бүртгүүлэлгүйгээр бараа хайж, ангилал, үнээр шүүж, эрэмбэлж үзэхийг хүсдэг.',
  'Зочин нэр, утасны дугаар, нууц үгээр хурдан бүртгүүлж хэрэглэгч болохыг хүсдэг.',
  'Хэрэглэгч олон дэлгүүрийн барааг нэг сагсанд хийж, тоо ширхгийг өөрчилж, хасахыг хүсдэг.',
  'Хэрэглэгч хаягаа нэг удаа бөглөж, төлбөрийн хэлбэрээ сонгоод захиалахыг хүсдэг.',
  'Хэрэглэгч төлөгдөөгүй захиалгаа цуцалж, барааны үлдэгдэл буцаж орохыг хүсдэг.',
  'Хэрэглэгч барааг авсны дараа хүлээн авснаа баталгаажуулж, шууд үнэлэхийг хүсдэг.',
  'Борлуулагч дэлгүүрээ нээж, тайлбар, утас, хүргэлтийн үнийг өөрөө тохируулахыг хүсдэг.',
  'Борлуулагч бараагаа нэмж засаж, үнэ, үлдэгдлээ шинэчилж, орлогын түүхээ харахыг хүсдэг.',
  'Admin шинэ дэлгүүрийг шалгаж, ангиллыг цэгцэлж, борлуулалтыг график болон дэлгүүр тус бүрээр харахыг хүсдэг.',
];

const FR = [
  ['FR-01', 'UC1', 'Нүүр хуудсанд ангилал, дэлгүүр, бараа харуулна; барааг ангилал, дэлгүүр, үнээр шүүж, эрэмбэлж, түлхүүр үгээр хайна.', 'Зочин'],
  ['FR-02', 'UC1', 'Барааны дэлгэрэнгүйд зураг, үнэ, үлдэгдэл, дэлгүүр, хүргэлт, үнэлгээг харуулна.', 'Зочин'],
  ['FR-03', 'UC2', 'Нэр, 8 оронтой утасны дугаар, нууц үгээр бүртгэнэ; нууц үгийг hash хэлбэрээр хадгална; давхардсан дугаарыг хүлээн авахгүй.', 'Зочин'],
  ['FR-04', 'UC2', 'Бүртгэлтэй хэрэглэгчийг системд нэвтрүүлж, системээс гаргана.', 'Зочин'],
  ['FR-05', 'UC3', 'Барааг сагсанд нэмж, тоог өөрчилж, хасна. Сагс дэлгүүрээр бүлэглэгдэнэ.', 'Хэрэглэгч'],
  ['FR-06', 'UC4a', 'Утас, хаягийг (аймаг/хот, дүүрэг/сум, хороо/баг, дэлгэрэнгүй) авч шалгана; дараагийн захиалгад автоматаар бөглөнө.', 'Хэрэглэгч'],
  ['FR-07', 'UC4b', '«Дансаар шилжүүлэх» эсвэл «Хүргэлтээр бэлнээр» төлбөрийн хэлбэрийг сонгуулна.', 'Хэрэглэгч'],
  ['FR-08', 'UC4', 'Захиалгыг дэлгүүр бүрээр SubOrder-т хувааж, барааны нэр, нэгж үнийг хуулж хадгална; үлдэгдлийг хасаж, сагсыг хоослоно.', 'Хэрэглэгч'],
  ['FR-09', 'UC4', 'Үлдэгдэл хүрэлцэхгүй эсвэл дэлгүүр идэвхгүй бол захиалгыг бүхэлд нь үүсгэхгүй, шалтгааныг харуулна.', 'Хэрэглэгч'],
  ['FR-10', 'UC5', 'Төлөгдөөгүй захиалгыг цуцалж, үлдэгдлийг буцаана. Төлөгдсөн захиалгыг цуцлахыг хориглоно.', 'Хэрэглэгч'],
  ['FR-11', 'UC6', 'Дэлгүүр бүрийн хүргэлтийг тус тусад нь «Хүлээн авлаа» гэж баталгаажуулна.', 'Хэрэглэгч'],
  ['FR-12', 'UC6a', 'Хүлээн авсан барааг 1–5 одоор үнэлж, сэтгэгдэл бичнэ; нэг захиалгын нэг барааг нэг л удаа үнэлнэ.', 'Хэрэглэгч'],
  ['FR-13', 'UC7', 'Борлуулагч бүртгүүлж дэлгүүр нээнэ (PENDING); дэлгүүрийн тайлбар, утас, лого, хүргэлтийг тохируулна.', 'Борлуулагч'],
  ['FR-14', 'UC8', 'Бараа нэмж, засаж, хасна. Захиалгад орсон барааг устгахгүй, нууна.', 'Борлуулагч'],
  ['FR-15', 'UC9', 'Барааны үнийг шинэчилнэ; өмнөх захиалгын үнэ өөрчлөгдөхгүй.', 'Борлуулагч'],
  ['FR-16', 'UC10', 'Бараа орлого авч үлдэгдлийг нэмнэ; орлогын түүхийг хадгална.', 'Борлуулагч'],
  ['FR-17', 'UC11', 'Дэлгүүрийг баталгаажуулна эсвэл хаана. Идэвхгүй дэлгүүрийн бараа нийтэд харагдахгүй.', 'Admin'],
  ['FR-18', 'UC12', 'Хоёр түвшний ангилал нэмж, засна.', 'Admin'],
  ['FR-19', 'UC13', 'Нийт борлуулалт, захиалгын тоо болон өдөр, ангилал, дэлгүүр тус бүрийн борлуулалтыг график, хүснэгтээр харуулна.', 'Admin'],
  ['FR-20', 'Нийтлэг', 'Admin тусдаа хуудсаар нэвтэрнэ; борлуулагч зөвхөн өөрийн дэлгүүрийг, хэрэглэгч зөвхөн өөрийн захиалгыг харна.', 'Бүгд'],
  ['FR-21', 'UC14', 'Төлөгдсөн эсвэл бэлнээр төлөх захиалгын утас, хаяг, бараа, тоо, дүнг дэлгүүрт нь харуулна.', 'Борлуулагч'],
  ['FR-22', 'UC15', '«Шилжүүлсэн» гэж мэдэгдсэн захиалгыг банкны хуулгатай тулгаж баталгаажуулна, мөнгө ороогүй бол цуцална.', 'Admin'],
];

const NFR = [
  ['Гүйцэтгэл', 'Хуудас 2 секундийн дотор хариу өгнө.', '76 бараатай жишээ өгөгдлийн сан дээр хөгжүүлэлтийн компьютерт 5 удаа хэмжихэд нүүр хуудас ≈ 22–24 мс, жагсаалт ≈ 11 мс, барааны хуудас ≈ 8 мс (curl, 2026.12.14).'],
  ['Аюулгүй байдал', 'Нэвтрэх эрх, нууц үг, өгөгдлийг хамгаална.', 'Нууц үг Django-гийн hash-аар хадгалагдана; бүх POST хүсэлтэд CSRF токен; template автоматаар escape хийнэ; customer_required, seller_required, staff_required эрхийн шалгалт.'],
  ['Нийцэмж', 'Утас, компьютерийн хөтөч дээр ажиллана.', 'Tailwind CSS-ийн responsive загвар; 390 px өргөнтэй утасны дэлгэцээс эхэлж зохиосон (mobile-first).'],
  ['Найдвартай байдал', 'Өгөгдөл зөрөхгүй, алдаа гарвал өөрчлөлт буцаагдана.', 'Захиалга нэг transaction дотор үүснэ; SQLite бичилтийг дараалуулна (PostgreSQL дээр select_for_update мөрийг түгжинэ); нөөц хуулбар авах команд (backup_db).'],
  ['Өргөтгөх боломж', 'Хэрэглэгч олшрох үед кодод их өөрчлөлт шаардахгүй.', 'Django ORM тул SQLite-ээс PostgreSQL руу код өөрчлөхгүй шилжинэ; gunicorn, Docker-оор байршуулна; статик файлыг WhiteNoise-оор түгээнэ.'],
  ['Хэрэглэхэд хялбар', 'Сургалтгүйгээр ашиглана.', 'Дэлгэц бүрд нэг гол товч; бөглөх талбар цөөн; алдааг талбарын доор тайлбарлана; бүх бичвэр монголоор.'],
  ['Засвар үйлчилгээ', 'Код ойлгомжтой, шалгагдсан байна.', 'Бизнес дүрэм services.py-д төвлөрсөн; 354 автомат тест; use case ↔ код ↔ тестийн мөшгөлт (docs/traceability.md).'],
  ['Нутагшуулалт', 'Монгол хэл, цагийн бүс, төгрөг.', 'LANGUAGE_CODE = mn, Asia/Ulaanbaatar; үнийг мянгатын таслалтайгаар, төгрөгөөр харуулна.'],
];

// MOCK дугаар, нэр, use case, хаяг, control
const SCREENS = [
  [1, 'Нүүр хуудас', 'UC1', '/', 'CatalogController'],
  [2, 'Барааны жагсаалт, хайлт', 'UC1', '/products/', 'CatalogController'],
  [3, 'Барааны дэлгэрэнгүй', 'UC1, UC3', '/p/<id>/', 'CatalogController, CartController'],
  [4, 'Бүртгүүлэх', 'UC2', '/register/', 'RegisterController'],
  [5, 'Сагс', 'UC3', '/cart/', 'CartController'],
  [6, 'Бараа захиалах (хаяг, төлбөр)', 'UC4, 4a, 4b', '/checkout/', 'CheckoutController'],
  [7, 'Миний захиалга', 'UC5, UC6', '/orders/', 'CancelOrderController'],
  [8, 'Захиалгын дэлгэрэнгүй', 'UC5, UC6', '/orders/<no>/', 'ReceiptController'],
  [9, 'Бараа үнэлэх', 'UC6a', '/orders/<no>/#review', 'ReviewController'],
  [10, 'Борлуулагчийн самбар', 'UC7–UC10', '/seller/', 'ShopController'],
  [11, 'Бараа (борлуулагч)', 'UC8, UC9, UC10', '/seller/products/', 'Product-, Price-, StockController'],
  [12, 'Дэлгүүр нээх, тохиргоо', 'UC7', '/seller/register/, /seller/shop/', 'ShopController'],
  [13, 'Бараа нэмэх, засах', 'UC8', '/seller/products/new/', 'ProductController'],
  [14, 'Admin-ы самбар', 'UC11, UC13, UC15', '/manage/', 'StoreApproval-, Statistics-, PaymentController'],
  [15, 'Ангилал', 'UC12', '/manage/categories/', 'CategoryController'],
  [16, 'Захиалга (борлуулагч)', 'UC14', '/seller/orders/', 'SellerOrderController'],
  [17, 'Дансаар шилжүүлэх, баталгаажуулах', 'UC4b, UC15', '/pay/<no>/, /manage/', 'CheckoutController, PaymentController'],
];

const UC_LIST = [
  ['1', 'Бараа хайж үзэх', 'Зочин', 'MOCK01–03', 'CatalogController'],
  ['2', 'Бүртгүүлэх', 'Зочин', 'MOCK04', 'RegisterController'],
  ['3', 'Сагсанд бараа нэмж, хасах', 'Хэрэглэгч', 'MOCK03, 05', 'CartController'],
  ['4', 'Бараа захиалах', 'Хэрэглэгч', 'MOCK06, 17', 'CheckoutController'],
  ['4a', '«include» Хаяг оруулах', 'Хэрэглэгч', 'MOCK06', 'CheckoutController'],
  ['4b', '«include» Төлбөр сонгох', 'Хэрэглэгч', 'MOCK06, 17', 'CheckoutController'],
  ['5', 'Захиалга цуцлах', 'Хэрэглэгч', 'MOCK07, 08', 'CancelOrderController'],
  ['6', 'Хүлээн авсныг баталгаажуулах', 'Хэрэглэгч', 'MOCK07, 08', 'ReceiptController'],
  ['6a', '«include» Бараа үнэлэх', 'Хэрэглэгч', 'MOCK09', 'ReviewController'],
  ['7', 'Дэлгүүр нээж тохируулах', 'Борлуулагч', 'MOCK10, 12', 'ShopController'],
  ['8', 'Бараа нэмж, хасах, засах', 'Борлуулагч', 'MOCK11, 13', 'ProductController'],
  ['9', 'Үнэ шинэчлэх', 'Борлуулагч', 'MOCK11', 'PriceController'],
  ['10', 'Бараа орлого авах', 'Борлуулагч', 'MOCK11', 'StockController'],
  ['11', 'Дэлгүүр баталгаажуулж, хаах', 'Admin', 'MOCK14', 'StoreApprovalController'],
  ['12', 'Ангилал нэмж, засах', 'Admin', 'MOCK15', 'CategoryController'],
  ['13', 'Борлуулалтын статистик харах', 'Admin', 'MOCK14', 'StatisticsController'],
  ['14', 'Захиалга харах', 'Борлуулагч', 'MOCK16', 'SellerOrderController'],
  ['15', 'Төлбөр баталгаажуулах', 'Admin', 'MOCK14, 17', 'PaymentController'],
];

const CONTROLS = [
  ['CatalogController', 'UC1', 'showHome, listCategories, browseProducts, searchProducts, showProduct', 'Category, Product, Review'],
  ['RegisterController', 'UC2', 'showForm, register', 'Customer'],
  ['CartController', 'UC3', 'showCart, addToCart, updateQuantity, removeFromCart', 'Cart, CartItem, Product'],
  ['CheckoutController', 'UC4, 4a, 4b', 'showCheckout, enterAddress, choosePayment, placeOrder, showPayment, reportTransfer', 'Order, SubOrder, OrderItem, Payment, Delivery, Product'],
  ['CancelOrderController', 'UC5', 'showOrder, cancelOrder', 'Order, SubOrder, Product, Payment'],
  ['ReceiptController', 'UC6', 'confirmReceived', 'SubOrder, Delivery, Payment'],
  ['ReviewController', 'UC6a', 'showReviewForm, rateProduct', 'Review, OrderItem'],
  ['ShopController', 'UC7', 'showRegisterForm, registerSeller, openStore, updateSettings, showDashboard', 'Seller, Store'],
  ['ProductController', 'UC8', 'listProducts, addProduct, editProduct, removeProduct', 'Product, Category'],
  ['PriceController', 'UC9', 'setPrice', 'Product'],
  ['StockController', 'UC10', 'receiveStock, listReceipts', 'StockReceipt, Product'],
  ['StoreApprovalController', 'UC11', 'listStores, approveStore, closeStore', 'Store'],
  ['CategoryController', 'UC12', 'listCategories, saveCategory', 'Category'],
  ['StatisticsController', 'UC13', 'showDashboard, platformTotals, salesByDay, salesByCategory, salesByStore', 'Order, SubOrder, Category'],
  ['SellerOrderController', 'UC14', 'listOrders', 'SubOrder, OrderItem, Delivery'],
  ['PaymentController', 'UC15', 'listTransfers, confirmTransfer, cancelOrder', 'Order, Payment, Product'],
];

const RELATIONS = [
  ['AUTH_USER — CUSTOMER', '1 : 0..1', 'Хэрэглэгч нэг нэвтрэлтийн бүртгэлтэй'],
  ['AUTH_USER — SELLER', '1 : 0..1', 'Борлуулагч нэг нэвтрэлтийн бүртгэлтэй'],
  ['SELLER — STORE', '1 : 0..1', 'Нэг борлуулагч нэг дэлгүүртэй'],
  ['STORE — PRODUCT', '1 : N', 'Дэлгүүр олон бараатай'],
  ['CATEGORY — PRODUCT', '1 : N', 'Бараа нэг ангилалд хамаарна'],
  ['CATEGORY — CATEGORY', '1 : N', 'Эцэг, дэд ангилал (хоёр түвшин)'],
  ['PRODUCT — STOCK_RECEIPT', '1 : N', 'Барааны орлогын бичлэгүүд'],
  ['STORE — STOCK_RECEIPT', '1 : N', 'Дэлгүүрийн орлогын түүх'],
  ['CUSTOMER — CART', '1 : 0..1', 'Хэрэглэгч нэг сагстай'],
  ['CART — CART_ITEM', '1 : N', 'Сагсны мөрүүд'],
  ['PRODUCT — CART_ITEM', '1 : N', 'CART ба PRODUCT-ийн M:N холбоог задалсан'],
  ['CUSTOMER — ORDER', '1 : N', 'Хэрэглэгчийн захиалгууд'],
  ['ORDER — SUB_ORDER', '1 : 1..N', 'Захиалга дэлгүүр бүрээр хуваагдана'],
  ['STORE — SUB_ORDER', '1 : N', 'Дэлгүүрт ирсэн захиалга'],
  ['SUB_ORDER — ORDER_ITEM', '1 : 1..N', 'Захиалгын мөрүүд'],
  ['PRODUCT — ORDER_ITEM', '0..1 : N', 'Захиалсан бараа (нэр, үнийг хуулж хадгална)'],
  ['ORDER — PAYMENT', '1 : 0..1', 'Захиалгын төлбөр'],
  ['SUB_ORDER — DELIVERY', '1 : 0..1', 'Дэлгүүр бүрийн хүргэлт'],
  ['PRODUCT — REVIEW', '1 : N', 'Барааны үнэлгээ'],
  ['CUSTOMER — REVIEW', '1 : N', 'Хэрэглэгчийн бичсэн үнэлгээ'],
  ['ORDER — REVIEW', '1 : N', 'Үнэлгээ бодит захиалгад холбогдоно'],
];

const SEQUENCES = [
  ['seq-guest', 'UC1 Бараа хайж үзэх, UC2 Бүртгүүлэх', 'Зочин каталогийн дэлгэцээр ангилал, бараа үзэж, хайна; олдоогүй бол «Олдсонгүй» гэсэн хариу гарна. Бүртгүүлэхэд RegisterController утасны дугаарыг шалгаад Customer үүсгэж нэвтрүүлнэ.'],
  ['seq-order', 'UC3 Сагс, UC4 Бараа захиалах', 'CartController сагсыг шинэчилнэ. CheckoutController нэг transaction дотор бараа бүрийн үлдэгдлийг шалгаж, хүрэлцвэл Order, дэлгүүр бүрээр SubOrder үүсгэн сагсыг хоослоно. Дараа нь төлбөрийн хэлбэрээс хамаарч банкны дансны эсвэл захиалгын дэлгэрэнгүй хуудас нээгдэнэ.'],
  ['seq-cancel', 'UC5 Захиалга цуцлах', 'Захиалга төлөгдсөн, эсвэл бэлнээр төлөх захиалгын аль нэг дэд захиалгыг хүлээн авсан бол цуцлахгүй. Бусад тохиолдолд үлдэгдлийг буцааж, Order, SubOrder, Payment-ийн төлөвийг өөрчилнө.'],
  ['seq-receive-rate', 'UC6 Хүлээн авах, UC6a Үнэлэх', 'ReceiptController дэд захиалгыг хүлээн авсанд тооцож, Delivery-д огноо бичнэ; үүний дараа «include» үнэлгээний форм гарч ReviewController үнэлгээг хадгална.'],
  ['seq-seller-shop', 'UC7 Дэлгүүр нээх, UC8 Бараа', 'ShopController Seller, Store [PENDING] үүсгэнэ. ProductController бараа нэмэх, засах, хасахыг зохицуулна; захиалгад орсон барааг устгахгүй нууна.'],
  ['seq-seller-price-stock', 'UC9 Үнэ шинэчлэх, UC10 Орлого авах', 'PriceController үнийн хязгаарыг шалгана. StockController үлдэгдэл нэмэх, StockReceipt бичих хоёрыг нэг transaction-д гүйцэтгэнэ.'],
  ['seq-seller-orders', 'UC14 Захиалга харах', 'SellerOrderController тухайн дэлгүүрийн төлөгдсөн, бэлнээр төлөх дэд захиалгыг бараа, хаягтай нь цуглуулна.'],
  ['seq-confirm-payment', 'UC15 Төлбөр баталгаажуулах', 'Admin банкны хуулгатай тулгаж, мөнгө орсон бол PaymentController захиалгыг PAID болгоно (дахин дуудахад юу ч өөрчлөгдөхгүй); ороогүй бол захиалгыг цуцалж, барааны үлдэгдлийг буцаана.'],
  ['seq-admin', 'UC13 Статистик, UC11 Баталгаажуулалт, UC12 Ангилал', 'Admin-ы самбар нь статистикийг PAID захиалгаас тооцно; дэлгүүрийн төлөв, ангиллын дүрмийг тусдаа control классууд хариуцна.'],
];

const REFS = [
  'Jacobson I., Christerson M., Jonsson P., Övergaard G. Object-Oriented Software Engineering: A Use Case Driven Approach. Addison-Wesley, 1992.',
  'Rosenberg D., Stephens M. Use Case Driven Object Modeling with UML: Theory and Practice. Apress, 2007.',
  'Object Management Group. OMG Unified Modeling Language (UML), Version 2.5.1. https://www.omg.org/spec/UML/2.5.1/',
  'Chen P. P. The Entity-Relationship Model: Toward a Unified View of Data. ACM Transactions on Database Systems, 1(1), 1976.',
  'Date C. J. An Introduction to Database Systems, 8th edition. Pearson, 2003.',
  'Hick W. E. On the rate of gain of information. Quarterly Journal of Experimental Psychology, 4(1), 1952.',
  'Miller G. A. The magical number seven, plus or minus two. Psychological Review, 63(2), 1956.',
  'Nielsen J. Usability Engineering. Morgan Kaufmann, 1993.',
  'Django Software Foundation. Django 4.2 documentation. https://docs.djangoproject.com/en/4.2/',
  'Tailwind Labs. Tailwind CSS documentation. https://tailwindcss.com/docs',
  'Shoppy.mn — Монголын цахим худалдааны платформ. https://shoppy.mn (үзсэн: 2026.12.14; хэмжилт: 2026.11.29)',
  'ikon.mn. Zary.mn платформын тухай сурталчилгааны нийтлэл, 2022.05.23. https://ikon.mn/n/2k7b',
  'Zary.mn. https://zary.mn (үзсэн: 2026.12.14)',
  'Unegui.mn. https://www.unegui.mn (үзсэн: 2026.12.14)',
  'Shopify. Is AliExpress Legit? https://www.shopify.com/blog/is-aliexpress-legit (үзсэн: 2026.12.14)',
  'AliExpress. https://www.aliexpress.com (хэмжилт: 2026.11.29)',
  'Amazon. Independent sellers’ growth and sales. https://www.aboutamazon.com/news/small-business/amazon-independent-sellers-growth-sales',
  'ikon.mn. Taobao Монголын зах зээлд албан ёсоор нэвтэрсэн тухай мэдээ, 2025.10. https://ikon.mn/n/3iix',
];

module.exports = { ACTORS, STORIES, FR, NFR, SCREENS, UC_LIST, CONTROLS, RELATIONS, SEQUENCES, REFS };
