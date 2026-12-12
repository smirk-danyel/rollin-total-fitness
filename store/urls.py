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
]
