
from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Customer, Product, Order, Profile
from django.contrib.auth.models import User


# Admin dashboard branding
admin.site.site_header = "Rollin Total Fitness | Administration"
admin.site.site_title = "Rollin Total Fitness Admin"
admin.site.index_title = "Store Management Dashboard"


# CATEGORY MANAGEMENT
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


# PRODUCT MANAGEMENT
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "category",
        "price",
        "is_sale",
        "sale_price",
        "image_preview",
    )

    list_filter = ("category", "is_sale")
    search_fields = ("name", "description")
    list_editable = ("price", "is_sale", "sale_price")
    ordering = ("name",)

    fieldsets = (
        ("Product Information", {
            "fields": ("name", "category", "description")
        }),
        ("Pricing & Discounts", {
            "fields": ("price", "is_sale", "sale_price")
        }),
        ("Product Photography", {
            "fields": ("image", "image_preview")
        }),
    )

    readonly_fields = ("image_preview",)

    @admin.display(description="Product Image")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<img src="{}" style="max-height:90px; max-width:120px; object-fit:contain;" />',
                obj.image.url
            )
        return "No image uploaded"


# CUSTOMER MANAGEMENT
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "phone")
    search_fields = ("first_name", "last_name", "email", "phone")
    exclude = ("password",)


# ORDER MANAGEMENT
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "product",
        "customer",
        "quantity",
        "date",
        "status",
    )

    list_filter = ("status", "date")
    search_fields = (
        "product__name",
        "customer__first_name",
        "customer__last_name",
        "phone",
    )

    list_editable = ("status",)
    ordering = ("-date",)
    date_hierarchy = "date"



admin.site.register(Profile)

# Mix profile info and user info
class ProfileInline(admin.StackedInline):
    model = Profile

# Extend the user model
class UserAdmin(admin.ModelAdmin):
    model = User
    fields = ["username", "first_name", "last_name", "email",]
    inlines = [ProfileInline]

# Unregister the old way
admin.site.unregister(User)

#Register the new way
admin.site.register(User, UserAdmin)
