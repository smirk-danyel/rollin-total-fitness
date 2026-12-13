
from django.contrib.auth.models import User
from .models import Product, Category, Customer, Order, WishlistItem
from django.db.models import F


def admin_dashboard_stats(request):
    if (
        request.path.startswith("/admin/")
        and request.user.is_authenticated
        and request.user.is_staff
    ):
        return {
            "dashboard_stats": {
                "total_products": Product.objects.count(),
                "total_categories": Category.objects.count(),
                "total_customers": User.objects.filter(
                         is_staff=False,
                        is_superuser=False
                ).count(),
                "total_orders": Order.objects.count(),
                "tracked_products": Product.objects.filter(
                        track_inventory=True
                ).count(),

                "low_stock_products": Product.objects.filter(
                     track_inventory=True,
                    stock_quantity__gt=0,
                    stock_quantity__lte=F("low_stock_threshold")
                ).count(),

                "out_of_stock_products": Product.objects.filter(
                    track_inventory=True,
                    stock_quantity=0
                ).count(),
            }
        }

    return {}


def wishlist_context(request):
    wishlist_count = 0

    if request.user.is_authenticated:
        wishlist_count = WishlistItem.objects.filter(
            user=request.user
        ).count()

    return {
        "wishlist_count": wishlist_count
    }