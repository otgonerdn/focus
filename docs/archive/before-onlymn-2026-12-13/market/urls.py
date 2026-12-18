from django.urls import path
from django.views.generic import RedirectView

from . import views_account as account
from . import views_manage as manage
from . import views_plan as plan
from . import views_seller as seller
from . import views_shop as shop

app_name = 'market'

urlpatterns = [
    # customer shop
    path('', shop.home, name='home'),
    path('products/', shop.catalog, name='catalog'),
    path('best/', shop.best_sellers, name='best'),
    path('stores/', shop.stores, name='stores'),
    path('categories/', shop.categories, name='categories'),
    path('p/<int:pk>/', shop.product_detail, name='product'),
    path('s/<slug:slug>/', shop.store_page, name='store'),
    path('suggest/', shop.suggest, name='suggest'),
    path('fav/<int:pk>/', shop.fav_toggle, name='fav_toggle'),
    path('cart/', shop.cart_view, name='cart'),
    path('cart/add/<int:pk>/', shop.cart_add, name='cart_add'),
    path('cart/update/<int:pk>/', shop.cart_update, name='cart_update'),
    path('checkout/', shop.checkout, name='checkout'),
    path('pay/<str:order_number>/', shop.pay, name='pay'),
    path('pay/<str:order_number>/confirm/', shop.pay_confirm, name='pay_confirm'),
    path('pay/<str:order_number>/report/', shop.pay_report, name='pay_report'),
    path('orders/<str:order_number>/cancel/', shop.order_cancel, name='order_cancel'),
    path('orders/', shop.orders, name='orders'),
    path('orders/<str:order_number>/', shop.order_detail, name='order_detail'),
    path('orders/<str:order_number>/received/<int:sub_id>/', shop.confirm_received, name='confirm_received'),
    path('orders/<str:order_number>/review/', shop.review_create, name='review_create'),
    path('orders/<str:order_number>/receipt/', shop.receipt, name='receipt'),
    path('o/<str:token>/', shop.order_link, name='order_link'),
    path('o/<str:token>/report/', shop.link_report, name='link_report'),
    path('o/<str:token>/received/<int:sub_id>/', shop.link_received, name='link_received'),
    path('o/<str:token>/cancel/', shop.link_cancel, name='link_cancel'),
    path('o/<str:token>/receipt/', shop.link_receipt, name='link_receipt'),
    path('track/', RedirectView.as_view(pattern_name='market:orders', permanent=False)),   # the old guest tracking page: orders live in "Миний захиалга"
    path('help/', shop.help_page, name='help'),
    # accounts
    path('login/', account.login_view, name='login'),
    path('register/', account.register_view, name='register'),
    path('logout/', account.logout_view, name='logout'),
    path('account/', account.profile, name='profile'),
    # seller center
    path('seller/register/', account.seller_register, name='seller_register'),
    path('seller/', seller.dashboard, name='seller'),
    path('seller/products/', seller.products, name='seller_products'),
    path('seller/products/new/', seller.product_create, name='seller_product_new'),
    path('seller/products/<int:pk>/', seller.product_edit, name='seller_product_edit'),
    path('seller/products/<int:pk>/toggle/', seller.product_toggle, name='seller_product_toggle'),
    path('seller/products/<int:pk>/restock/', seller.product_restock, name='seller_product_restock'),
    path('seller/products/<int:pk>/price/', seller.product_price, name='seller_product_price'),
    path('seller/stock/', seller.stock_history, name='seller_stock'),
    path('seller/products/<int:pk>/delete/', seller.product_delete, name='seller_product_delete'),
    path('seller/orders/', seller.orders, name='seller_orders'),
    path('seller/orders/<int:pk>/advance/', seller.order_advance, name='seller_order_advance'),
    path('seller/orders/sheet/', seller.orders_sheet, name='seller_sheet'),
    path('seller/orders/<int:pk>/receipt/', seller.order_receipt, name='seller_receipt'),
    path('seller/chat/', seller.chat_orders, name='seller_chat'),
    path('seller/chat/<int:pk>/cancel/', seller.chat_cancel, name='seller_chat_cancel'),
    path('seller/orders/export.csv', seller.orders_csv, name='seller_orders_csv'),
    path('seller/shop/', seller.shop_settings, name='seller_shop'),
    path('seller/profile/', seller.profile, name='seller_profile'),
    path('seller/finance/', seller.finance, name='seller_finance'),
    path('seller/finance/export.csv', seller.finance_csv, name='seller_finance_csv'),
    path('seller/finance/report/', seller.report_save, name='seller_report_save'),
    path('seller/finance/<str:kind>/<int:pk>/delete/', seller.finance_delete, name='seller_finance_delete'),
    path('seller/finance/budget/', seller.budget_set, name='seller_budget_set'),
    # seller work plan
    path('seller/plan/', plan.plan, name='seller_plan'),
    path('seller/plan/tasks/add/', plan.task_add, name='seller_task_add'),
    path('seller/plan/tasks/<int:pk>/toggle/', plan.task_toggle, name='seller_task_toggle'),
    path('seller/plan/tasks/<int:pk>/delete/', plan.task_delete, name='seller_task_delete'),
    path('seller/plan/notes/', plan.plan_notes, name='seller_plan_notes'),
    path('seller/plan/uncheck/', plan.plan_uncheck, name='seller_plan_uncheck'),
    path('seller/plan/archive/', plan.plan_archive, name='seller_plan_archive'),
    path('seller/plan/habits/add/', plan.habit_add, name='seller_habit_add'),
    path('seller/plan/habits/<int:pk>/delete/', plan.habit_delete, name='seller_habit_delete'),
    path('seller/plan/habits/<int:pk>/toggle/', plan.habit_toggle, name='seller_habit_toggle'),
    path('seller/archive/', plan.archive, name='seller_archive'),
    path('seller/archive/<int:pk>/delete/', plan.archive_delete, name='seller_archive_delete'),
    path('seller/settlements/', seller.settlements, name='seller_settlements'),
    # platform admin
    path('manage/login/', manage.login_view, name='manage_login'),
    path('manage/', manage.dashboard, name='manage'),
    path('manage/stores/<int:pk>/status/', manage.store_status, name='manage_store_status'),
    path('manage/commission/', manage.commission, name='manage_commission'),
    path('manage/categories/', manage.categories, name='manage_categories'),
    path('manage/categories/save/', manage.category_save, name='manage_category_save'),
    path('manage/categories/<int:pk>/delete/', manage.category_delete, name='manage_category_delete'),
    path('manage/bank/', manage.bank_settings, name='manage_bank'),
    path('manage/orders/<int:pk>/confirm/', manage.confirm_transfer_view, name='manage_confirm_transfer'),
    path('manage/orders/<int:pk>/cancel/', manage.cancel_order_view, name='manage_cancel_order'),
    path('manage/settle/<int:pk>/', manage.settle, name='manage_settle'),
]
