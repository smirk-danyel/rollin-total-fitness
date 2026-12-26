from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("login/", views.login_user, name="login"),
    path("logout/", views.logout_user, name="logout"),
    path("register/", views.register_user, name="register"),
    path("update_user/<int:pk>/", views.update_user, name="update_user"),
    path("update_info/<int:pk>/", views.update_info, name="update_info"),
    path("product/<int:pk>/", views.product, name="product"),
    path("category/<int:category_id>/", views.category, name="category"),
    path("category_summary/", views.category_summary, name="category_summary"),
    path("search/", views.search, name="search"),
    path("body-assessment/", views.body_assessment, name="body_assessment"),
    path(
        "customized-meal-plan/", views.customized_meal_plan, name="customized_meal_plan"
    ),
    # Main management entry point
    path("management/", views.management_dashboard, name="management_dashboard"),
    # Staff inventory management
    path(
        "management/inventory/", views.inventory_dashboard, name="inventory_dashboard"
    ),
    path(
        "management/inventory/<int:product_id>/adjust/",
        views.inventory_adjust,
        name="inventory_adjust",
    ),
    # Custom Product Management
    path("management/products/", views.management_products, name="management_products"),
    path(
        "management/products/add/",
        views.management_product_form,
        name="management_product_add",
    ),
    path(
        "management/products/<int:product_id>/edit/",
        views.management_product_form,
        name="management_product_edit",
    ),
    # Category Management
    path(
        "management/categories/",
        views.management_categories,
        name="management_categories",
    ),
    path(
        "management/categories/add/",
        views.management_category_form,
        name="management_category_add",
    ),
    path(
        "management/categories/<int:category_id>/edit/",
        views.management_category_form,
        name="management_category_edit",
    ),
    # Delivery Zone Management
    path(
        "management/delivery-zones/",
        views.management_delivery_zones,
        name="management_delivery_zones",
    ),
    path(
        "management/delivery-zones/add/",
        views.management_delivery_zone_form,
        name="management_delivery_zone_add",
    ),
    path(
        "management/delivery-zones/<int:zone_id>/edit/",
        views.management_delivery_zone_form,
        name="management_delivery_zone_edit",
    ),
    path(
        "management/delivery-zones/<int:zone_id>/toggle/",
        views.management_delivery_zone_toggle,
        name="management_delivery_zone_toggle",
    ),
    # Custom Stock Movement History
    path(
        "management/stock-history/",
        views.management_stock_history,
        name="management_stock_history",
    ),
    # Custom Order Management
    path(
        "management/orders/",
        views.management_orders,
        name="management_orders",
    ),
    path(
        "management/orders/<int:order_id>/",
        views.management_order_detail,
        name="management_order_detail",
    ),
    path(
        "management/orders/<int:order_id>/update-status/",
        views.management_order_update_status,
        name="management_order_update_status",
    ),
    path(
        "management/orders/<int:order_id>/cancel/",
        views.management_order_cancel,
        name="management_order_cancel",
    ),
    path(
        "management/orders/<int:order_id>/mark-paid/",
        views.management_order_mark_paid,
        name="management_order_mark_paid",
    ),
    path(
        "management/orders/<int:order_id>/mark-refunded/",
        views.management_order_mark_refunded,
        name="management_order_mark_refunded",
    ),
    # Customer Management
    path(
        "management/customers/",
        views.management_customers,
        name="management_customers",
    ),
    path(
        "management/customers/<int:customer_id>/",
        views.management_customer_detail,
        name="management_customer_detail",
    ),
    # Customer Order History
    path(
        "my-orders/",
        views.customer_order_history,
        name="customer_order_history",
    ),
    path(
        "my-orders/<int:order_id>/",
        views.customer_order_detail,
        name="customer_order_detail",
    ),
    # Customer Wishlist
    path("wishlist/", views.wishlist, name="wishlist"),
    path("wishlist/add/<int:product_id>/", views.wishlist_add, name="wishlist_add"),
    path(
        "wishlist/remove/<int:product_id>/",
        views.wishlist_remove,
        name="wishlist_remove",
    ),
]
