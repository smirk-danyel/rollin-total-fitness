
from .models import Product, Category, Customer, Order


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
                "total_customers": Customer.objects.count(),
                "total_orders": Order.objects.count(),
            }
        }

    return {}
