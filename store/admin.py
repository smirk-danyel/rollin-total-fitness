from django.contrib import admin
from django.contrib.auth.models import User
from django.utils.html import format_html

from .models import (
    Category,
    Customer,
    DeliveryZone,
    Order,
    OrderItem,
    Product,
    Profile,
    StockMovement,
)

# ADMIN DASHBOARD BRANDING
admin.site.site_header = "Rollin Total Fitness | Administration"
admin.site.site_title = "Rollin Total Fitness Admin"
admin.site.index_title = "Store Management Dashboard"


# CATEGORY MANAGEMENT
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


# DELIVERY ZONE MANAGEMENT
@admin.register(DeliveryZone)
class DeliveryZoneAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "fee",
        "is_active",
        "display_order",
    )

    list_filter = ("is_active",)

    search_fields = (
        "name",
        "areas_covered",
    )

    list_editable = (
        "fee",
        "is_active",
        "display_order",
    )

    ordering = (
        "display_order",
        "name",
    )


# PRODUCT MANAGEMENT
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "is_sale",
        "sale_price",
        "track_inventory",
        "stock_quantity",
        "stock_status",
        "image_preview",
    )

    list_filter = ("category", "is_sale", "track_inventory")
    search_fields = ("name", "description")
    list_editable = ("price", "is_sale", "sale_price")
    ordering = ("name",)

    fieldsets = (
        ("Product Information", {"fields": ("name", "category", "description")}),
        ("Pricing & Discounts", {"fields": ("price", "is_sale", "sale_price")}),
        (
            "Inventory Management",
            {
                "fields": (
                    "track_inventory",
                    "stock_quantity",
                    "low_stock_threshold",
                )
            },
        ),
        ("Product Photography", {"fields": ("image", "image_preview")}),
    )

    readonly_fields = ("image_preview",)

    # STOCK STATUS DISPLAY
    @admin.display(description="Stock Status", ordering="stock_quantity")
    def stock_status(self, obj):

        if not obj.track_inventory:
            return "Not tracked"

        if obj.stock_quantity == 0:
            return format_html(
                '<strong style="color:{};">{}</strong>', "#B3262D", "Out of stock"
            )

        if obj.stock_quantity <= obj.low_stock_threshold:
            return format_html(
                '<strong style="color:{};">{}</strong>', "#B7791F", "Low stock"
            )

        return format_html(
            '<strong style="color:{};">{}</strong>', "#15803D", "In stock"
        )

    # AUTOMATIC STOCK MOVEMENT RECORDING
    def save_model(self, request, obj, form, change):

        if change:
            previous = Product.objects.get(pk=obj.pk)
            was_tracked = previous.track_inventory

            stock_before = previous.stock_quantity if was_tracked else 0
        else:
            was_tracked = False
            stock_before = 0

        super().save_model(request, obj, form, change)

        if obj.track_inventory and (
            not was_tracked or stock_before != obj.stock_quantity
        ):
            quantity_change = obj.stock_quantity - stock_before

            if quantity_change != 0:
                StockMovement.objects.create(
                    product=obj,
                    movement_type="ADJUSTMENT",
                    quantity_change=quantity_change,
                    stock_before=stock_before,
                    stock_after=obj.stock_quantity,
                    reason=(
                        "Opening stock recorded."
                        if not was_tracked
                        else "Manual stock adjustment from product admin."
                    ),
                    created_by=request.user,
                )

    # PRODUCT IMAGE PREVIEW
    @admin.display(description="Product Image")
    def image_preview(self, obj):

        if obj and obj.image:
            return format_html(
                '<img src="{}" style="max-height:90px; max-width:120px; object-fit:contain;" />',
                obj.image.url,
            )

        return "No image uploaded"


# CUSTOMER MANAGEMENT
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "email",
        "phone",
    )

    search_fields = (
        "first_name",
        "last_name",
        "email",
        "phone",
    )

    exclude = ("password",)


# ORDER MANAGEMENT


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False

    fields = (
        "product",
        "product_name",
        "quantity",
        "unit_price",
        "line_total",
    )

    readonly_fields = (
        "product",
        "product_name",
        "quantity",
        "unit_price",
        "line_total",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer_name",
        "phone",
        "fulfilment_method",
        "delivery_zone_name",
        "total",
        "status",
        "payment_status",
        "created_at",
    )

    list_filter = (
        "status",
        "payment_status",
        "delivery_method",
        "delivery_zone",
        "created_at",
    )

    search_fields = (
        "order_number",
        "customer_name",
        "email",
        "phone",
        "delivery_zone_name",
    )

    readonly_fields = (
        "delivery_method",
        "delivery_zone",
        "delivery_zone_name",
        "subtotal",
        "delivery_fee",
        "total",
        "created_at",
        "updated_at",
    )

    inlines = (OrderItemInline,)

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    @admin.display(description="Fulfilment", ordering="delivery_method")
    def fulfilment_method(self, obj):
        return obj.get_delivery_method_display()


# PROFILE MANAGEMENT
admin.site.register(Profile)


class ProfileInline(admin.StackedInline):
    model = Profile


# USER MANAGEMENT
class UserAdmin(admin.ModelAdmin):
    model = User

    fields = [
        "username",
        "first_name",
        "last_name",
        "email",
    ]

    list_display = (
        "username",
        "first_name",
        "last_name",
        "email",
        "is_active",
        "is_staff",
    )

    list_filter = ("is_staff", "is_superuser", "is_active")

    search_fields = (
        "username",
        "first_name",
        "last_name",
        "email",
    )

    ordering = ("username",)
    inlines = [ProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# STOCK MOVEMENT HISTORY
@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "product",
        "movement_type",
        "quantity_change",
        "stock_before",
        "stock_after",
        "created_by",
    )

    list_filter = ("movement_type", "created_at")

    search_fields = (
        "product__name",
        "reason",
        "created_by__username",
    )

    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
