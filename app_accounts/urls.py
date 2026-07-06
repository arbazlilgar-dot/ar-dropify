from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('category/<slug:category_slug>/', views.product_list, name='category_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    
    # Auth URLs
    path('signup/', views.signup_view, name='signup'),
    path('verify-email/', views.verify_email_view, name='verify_email'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('profile/', views.profile_view, name='profile'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('place-order/', views.place_order_view, name='place_order'),
    path('payment/callback/', views.payment_callback_view, name='payment_callback'),
    path('cart/apply-coupon/', views.apply_coupon_view, name='apply_coupon'),
    path('cart/remove-coupon/', views.remove_coupon_view, name='remove_coupon'),
    path('payment/verify/', views.verify_payment_view, name='verify_payment'),
    path('my-orders/', views.my_orders_view, name='my_orders'),
    path('orders/<str:order_number>/', views.order_detail_view, name='order_detail'),
    path('orders/<str:order_number>/cancel/', views.cancel_order_view, name='cancel_order'),
    path('orders/<str:order_number>/reorder/', views.reorder_view, name='reorder'),
    path('orders/<str:order_number>/invoice/', views.invoice_view, name='invoice'),
    path('wishlist/toggle/', views.toggle_wishlist_view, name='toggle_wishlist'),
    path('wishlist/', views.wishlist_page_view, name='wishlist_page'),
    path('api/search/autocomplete/', views.search_autocomplete_view, name='search_autocomplete'),
    path('api/products/<int:product_id>/quick-view/', views.quick_view_modal_view, name='quick_view_modal'),
    path('products/<int:product_id>/review/', views.add_review_view, name='add_review'),
    path('reviews/<int:review_id>/delete/', views.delete_review_view, name='delete_review'),
]
