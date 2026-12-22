from django.contrib import admin, messages

from .models import (County, DeliveryZone, Order, OrderItem, OutOfStock, Profile, QuoteRequest, Rice,
                     TradePost, TradeReply, VolumeTier)


@admin.register(Rice)
class RiceAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price_per_kg", "stock_kg", "is_active"]
    list_editable = ["price_per_kg", "stock_kg", "is_active"]
    list_filter = ["category", "is_active"]
    search_fields = ["name", "also_known_as"]
    prepopulated_fields = {"slug": ["name"]}


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ["name", "pack_kg", "quantity", "unit_price"]
    exclude = ["rice"]

    def has_add_permission(self, request, obj=None):
        return False


def status_action(status):
    @admin.action(description=f"Mark as {status.label.lower()}", permissions=["change"])
    def act(modeladmin, request, queryset):
        for order in queryset:
            try:
                order.set_status(status.value)
            except OutOfStock as e:
                modeladmin.message_user(request, f"{order}: {e}", messages.ERROR)
    act.__name__ = f"mark_{status.value}"
    return act


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["reference", "created", "organisation", "contact_name", "phone", "county",
                    "total_kg", "total", "payment_method", "mpesa_code", "paid", "status"]
    list_editable = ["paid"]
    list_filter = ["status", "paid", "payment_method", "buyer_type", "county"]
    search_fields = ["reference", "organisation", "contact_name", "phone", "mpesa_code", "lpo_number"]
    date_hierarchy = "created"
    # Status changes go through the actions so that stock and history stay right.
    readonly_fields = ["reference", "created", "user", "status", "total_kg", "subtotal", "discount",
                       "delivery_fee", "total"]
    inlines = [ItemInline]
    actions = [status_action(s) for s in Order.Status if s != Order.Status.PLACED]

    def has_add_permission(self, request):
        return False


@admin.register(QuoteRequest)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ["created", "organisation", "buyer_type", "rice", "quantity_kg", "destination", "phone", "status"]
    list_editable = ["status"]
    list_filter = ["status", "buyer_type"]
    search_fields = ["organisation", "contact_name", "phone"]


class ReplyInline(admin.TabularInline):
    model = TradeReply
    extra = 0


@admin.register(TradePost)
class TradePostAdmin(admin.ModelAdmin):
    list_display = ["created", "author", "kind", "rice", "quantity_kg", "county", "is_open", "is_hidden"]
    list_editable = ["is_hidden"]
    list_filter = ["kind", "is_open", "is_hidden"]
    inlines = [ReplyInline]


@admin.register(DeliveryZone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ["name", "base_fee", "fee_per_kg", "days"]
    list_editable = ["base_fee", "fee_per_kg", "days"]


@admin.register(County)
class CountyAdmin(admin.ModelAdmin):
    list_display = ["name", "zone"]
    list_editable = ["zone"]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "buyer_type", "organisation", "phone", "county"]
    list_filter = ["buyer_type"]
    search_fields = ["organisation", "phone", "user__username"]


@admin.register(VolumeTier)
class TierAdmin(admin.ModelAdmin):
    list_display = ["min_kg", "percent_off"]
