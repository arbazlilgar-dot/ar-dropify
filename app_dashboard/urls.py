from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.admin_login, name='dashboard_login'),
    path('logout/', views.admin_logout, name='dashboard_logout'),
    path('', views.dashboard_home, name='dashboard_home'),
    path('users/', views.user_management, name='dashboard_users'),
    path('users/<int:id>/', views.user_detail, name='dashboard_user_detail'),
    path('orders/', views.order_management, name='dashboard_orders'),
    path('orders/<int:id>/', views.order_detail, name='dashboard_order_detail'),
    path('orders/update/', views.update_order_status_bulk, name='dashboard_order_bulk'),
    path('inventory/', views.inventory_management, name='dashboard_inventory'),
    path('products/', views.product_management, name='dashboard_products'),
    path('products/<int:id>/duplicate/', views.duplicate_product, name='dashboard_product_duplicate'),
    path('products/toggle-archive/<int:id>/', views.toggle_product_archive, name='dashboard_product_archive'),
    path('analytics/', views.sales_analytics, name='dashboard_analytics'),
    path('search/', views.global_search, name='dashboard_search'),
    path('export/<str:export_type>/', views.export_csv, name='dashboard_export'),
]
