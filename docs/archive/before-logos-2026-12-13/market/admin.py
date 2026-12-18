from django.contrib import admin

from . import models as m


class InlineItem(admin.TabularInline):
    model = m.OrderItem
    extra = 0
    readonly_fields = ['product', 'name', 'quantity', 'unit_price']
    can_delete = False


@admin.register(m.Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ['name', 'seller', 'status', 'delivery_fee', 'commission_rate', 'created_at']
    list_filter = ['status']
    search_fields = ['name', 'seller__phone', 'seller__full_name']
    actions = ['activate', 'block']

    @admin.action(description='Идэвхжүүлэх')
    def activate(self, request, qs):
        qs.update(status=m.StoreStatus.ACTIVE)

    @admin.action(description='Хаах')
    def block(self, request, qs):
        qs.update(status=m.StoreStatus.BLOCKED)


@admin.register(m.Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'store', 'category', 'price', 'stock', 'sold', 'status']
    list_filter = ['status', 'category', 'store']
    search_fields = ['name', 'store__name']


@admin.register(m.SubOrder)
class SubOrderAdmin(admin.ModelAdmin):
    list_display = ['order', 'store', 'sub_total', 'delivery_fee', 'commission', 'payout', 'status']
    list_filter = ['status', 'store']
    inlines = [InlineItem]


@admin.register(m.Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'customer', 'total_amount', 'payment_status', 'created_at']
    list_filter = ['payment_status']
    search_fields = ['order_number', 'phone', 'customer__full_name']


admin.site.register([m.Category, m.Customer, m.Seller, m.Cart, m.Favourite, m.Payment, m.Delivery, m.Review, m.Income, m.Expense, m.Report, m.PlatformSettings])
