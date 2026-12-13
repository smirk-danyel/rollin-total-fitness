from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('register/', views.register_user, name='register'),
    path('update_user/<int:pk>/', views.update_user, name='update_user'),
    path('update_info/<int:pk>/', views.update_info, name='update_info'),
    path('product/<int:pk>/', views.product, name='product'),
    path('category/<str:foo>/', views.category, name='category'),
    path('category_summary/', views.category_summary, name='category_summary'),
    path('search/', views.search, name='search'),
    path('body-assessment/', views.body_assessment, name='body_assessment'),
    path('customized-meal-plan/', views.customized_meal_plan, name='customized_meal_plan'),

    # Main management entry point
path(
    'management/',
    views.management_dashboard,
    name='management_dashboard'
),

        # Staff inventory management
    path(
        'management/inventory/',
        views.inventory_dashboard,
        name='inventory_dashboard'
    ),
    path(
        'management/inventory/<int:product_id>/adjust/',
        views.inventory_adjust,
        name='inventory_adjust'
    ),

    # Custom Product Management
path(
    'management/products/',
    views.management_products,
    name='management_products'
),

path(
    'management/products/add/',
    views.management_product_form,
    name='management_product_add'
),

path(
    'management/products/<int:product_id>/edit/',
    views.management_product_form,
    name='management_product_edit'
),

# Custom Stock Movement History
path(
    'management/stock-history/',
    views.management_stock_history,
    name='management_stock_history'
),

    # Customer Wishlist
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/add/<int:product_id>/', views.wishlist_add, name='wishlist_add'),
    path('wishlist/remove/<int:product_id>/', views.wishlist_remove, name='wishlist_remove'),
]