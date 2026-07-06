from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib import messages
from django.urls import reverse
from django.shortcuts import render, redirect, get_object_or_404


def admin_login(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect('dashboard_home')
        
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        # Check if email is staff/superuser before authenticate to provide better error or just rely on authenticate
        user = authenticate(request, email=email, password=password)
        if user is not None:
            if user.is_staff or user.is_superuser:
                auth_login(request, user)
                return redirect('dashboard_home')
            else:
                messages.error(request, 'You do not have permission to access the control center.')
        else:
            messages.error(request, 'Invalid email or password.')
            
    return render(request, 'dashboard/login.html')

def admin_logout(request):
    auth_logout(request)
    return redirect('dashboard_login')


from django.contrib.auth.models import User
from django.db.models import Sum, Count, Q, F, FloatField, ExpressionWrapper
from django.utils import timezone
from datetime import timedelta
from django.core.paginator import Paginator
from django.http import HttpResponse, JsonResponse
import csv

from app_accounts.models import Order, Product, Category, Coupon, CouponUsage
from .models import ActivityLog
from .decorators import admin_required

@admin_required
def dashboard_home(request):
    now = timezone.now()
    today = now.date()
    start_of_month = today.replace(day=1)
    
    # Aggregations
    total_revenue = Order.objects.filter(payment_status='Success').aggregate(total=Sum('total_amount'))['total'] or 0
    today_revenue = Order.objects.filter(payment_status='Success', created_at__date=today).aggregate(total=Sum('total_amount'))['total'] or 0
    month_revenue = Order.objects.filter(payment_status='Success', created_at__date__gte=start_of_month).aggregate(total=Sum('total_amount'))['total'] or 0

    # Profit calculations
    total_cost = Order.objects.filter(payment_status='Success').annotate(
        order_cost=Sum(F('items__cost_at_purchase') * F('items__quantity'), output_field=FloatField())
    ).aggregate(total=Sum('order_cost'))['total'] or 0
    net_profit = float(total_revenue) - float(total_cost)

    today_cost = Order.objects.filter(payment_status='Success', created_at__date=today).annotate(
        order_cost=Sum(F('items__cost_at_purchase') * F('items__quantity'), output_field=FloatField())
    ).aggregate(total=Sum('order_cost'))['total'] or 0
    today_profit = float(today_revenue) - float(today_cost)
    
    total_orders = Order.objects.count()
    today_orders = Order.objects.filter(created_at__date=today).count()
    
    pending_orders_count = Order.objects.filter(status='Pending').count()
    delivered_orders_count = Order.objects.filter(status='Delivered').count()
    cancelled_orders_count = Order.objects.filter(status='Cancelled').count()
    
    total_users = User.objects.count()
    active_users = User.objects.filter(last_login__gte=now - timedelta(days=30)).count()
    
    total_products = Product.objects.filter(is_archived=False).count()
    low_stock_products = Product.objects.filter(is_archived=False, stock__lt=10).count()
    
    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
    recent_activities = ActivityLog.objects.select_related('user').order_by('-created_at')[:10]
    
    context = {
        'total_revenue': total_revenue,
        'net_profit': net_profit,
        'today_revenue': today_revenue,
        'today_profit': today_profit,
        'month_revenue': month_revenue,
        'total_orders': total_orders,
        'today_orders': today_orders,
        'pending_orders_count': pending_orders_count,
        'delivered_orders_count': delivered_orders_count,
        'cancelled_orders_count': cancelled_orders_count,
        'total_users': total_users,
        'active_users': active_users,
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'recent_activities': recent_activities,
        'page_title': 'Dashboard',
    }
    return render(request, 'dashboard/home.html', context)

@admin_required
def user_management(request):
    users_qs = User.objects.annotate(
        total_spend=Sum('orders__total_amount', filter=Q(orders__payment_status='Success')),
        total_orders=Count('orders')
    ).order_by('-date_joined')
    
    paginator = Paginator(users_qs, 50)
    page_number = request.GET.get('page')
    users = paginator.get_page(page_number)
    
    return render(request, 'dashboard/users_list.html', {'users': users, 'page_title': 'Customers'})

@admin_required
def user_detail(request, id):
    user_obj = get_object_or_404(User.objects.annotate(
        total_spend=Sum('orders__total_amount', filter=Q(orders__payment_status='Success')),
        total_orders_count=Count('orders')
    ), id=id)
    
    orders = Order.objects.filter(user=user_obj).order_by('-created_at')
    
    # Calculate Average Order Value safely
    aov = 0
    if user_obj.total_orders_count > 0 and user_obj.total_spend:
        aov = user_obj.total_spend / user_obj.total_orders_count
        
    context = {
        'user_obj': user_obj,
        'orders': orders,
        'aov': aov,
        'page_title': f'Customer: {user_obj.get_full_name() or user_obj.username}'
    }
    return render(request, 'dashboard/user_detail.html', context)

@admin_required
def order_detail(request, id):
    order = get_object_or_404(Order, id=id)
    return render(request, 'dashboard/order_detail.html', {
        'order': order,
        'page_title': f'Order #{order.order_number}'
    })

@admin_required
def order_management(request):
    status_filter = request.GET.get('status', '')
    orders_qs = Order.objects.select_related('user').prefetch_related('items').order_by('-created_at')
    
    if status_filter:
        orders_qs = orders_qs.filter(status=status_filter)
        
    paginator = Paginator(orders_qs, 50)
    page_number = request.GET.get('page')
    orders = paginator.get_page(page_number)
    
    return render(request, 'dashboard/orders_list.html', {
        'orders': orders, 
        'current_status': status_filter,
        'page_title': 'Orders'
    })

from django.http import JsonResponse
import json

@admin_required
def update_order_status_bulk(request):
    if request.method == 'POST':
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
                action = data.get('action')
                order_ids = data.get('order_ids', [])
            except:
                action = request.POST.get('action')
                order_ids = request.POST.getlist('order_ids[]')
        else:
            action = request.POST.get('action')
            order_ids = request.POST.getlist('order_ids')
        
        status_map = {
            'confirm': 'Confirmed',
            'pack': 'Packed',
            'ship': 'Shipped',
            'deliver': 'Delivered',
            'cancel': 'Cancelled'
        }
        
        new_status = status_map.get(action)
        if new_status and order_ids:
            orders = Order.objects.filter(id__in=order_ids)
            for order in orders:
                order.status = new_status
                order.save() # triggers signals/emails
                
            ActivityLog.objects.create(
                user=request.user,
                action_type='Bulk Update',
                description=f'Updated {len(order_ids)} orders to {new_status}'
            )
            
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'status': 'success', 'message': f'Updated {len(order_ids)} orders'})
            
    return redirect(request.META.get('HTTP_REFERER', 'order_management'))

@admin_required
def inventory_management(request):
    products_qs = Product.objects.filter(is_archived=False).annotate(
        stock_value=ExpressionWrapper(F('stock') * F('selling_price'), output_field=FloatField()),
        sold_qty=Sum('orderitem__quantity'),
        revenue_gen=Sum(F('orderitem__price_at_purchase') * F('orderitem__quantity'), output_field=FloatField()),
        profit_gen=Sum((F('orderitem__price_at_purchase') - F('orderitem__cost_at_purchase')) * F('orderitem__quantity'), output_field=FloatField())
    ).order_by('stock')
    
    paginator = Paginator(products_qs, 50)
    page_number = request.GET.get('page')
    products = paginator.get_page(page_number)
    
    return render(request, 'dashboard/inventory_list.html', {
        'products': products,
        'page_title': 'Inventory Center'
    })

@admin_required
def product_management(request):
    products_qs = Product.objects.all().order_by('-created_at')
    paginator = Paginator(products_qs, 50)
    page_number = request.GET.get('page')
    products = paginator.get_page(page_number)
    
    return render(request, 'dashboard/products_list.html', {
        'products': products,
        'page_title': 'Products'
    })

@admin_required
def duplicate_product(request, id):
    import uuid
    product = get_object_or_404(Product, id=id)
    product.pk = None
    product.name = f'Copy of {product.name}'
    product.slug = f'{product.slug}-copy-{uuid.uuid4().hex[:6]}'
    product.sku = f'{product.sku}-COPY-{uuid.uuid4().hex[:4].upper()}'
    product.save()
    ActivityLog.objects.create(
        user=request.user,
        action_type='Product Duplicated',
        description=f'Duplicated product to {product.name}'
    )
    messages.success(request, 'Product duplicated successfully.')
    return redirect('dashboard_products')

@admin_required
def toggle_product_archive(request, id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=id)
        product.is_archived = not product.is_archived
        product.save()
        
        action = 'Archived' if product.is_archived else 'Restored'
        ActivityLog.objects.create(
            user=request.user,
            action_type=f'Product {action}',
            description=f'{action} product: {product.name}'
        )
    return redirect(request.META.get('HTTP_REFERER', 'product_management'))

from django.db.models.functions import TruncDate
@admin_required
def sales_analytics(request):
    from django.db.models import Sum, F, FloatField
    import json
    
    # 7 Days Revenue & Profit for Chart
    now = timezone.now()
    seven_days_ago = now - timedelta(days=7)
    
    daily_stats = Order.objects.filter(payment_status='Success', created_at__gte=seven_days_ago).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        daily_revenue=Sum('total_amount'),
        daily_cost=Sum(F('items__cost_at_purchase') * F('items__quantity'), output_field=FloatField())
    ).order_by('date')
    
    chart_labels = []
    chart_revenue = []
    chart_profit = []
    
    for stat in daily_stats:
        chart_labels.append(stat['date'].strftime('%b %d'))
        rev = float(stat['daily_revenue'] or 0)
        cost = float(stat['daily_cost'] or 0)
        chart_revenue.append(rev)
        chart_profit.append(rev - cost)
        
    # Order Status Distribution
    status_counts = Order.objects.values('status').annotate(count=Count('id'))
    status_labels = [s['status'] for s in status_counts]
    status_data = [s['count'] for s in status_counts]
    
    # Top Products by Revenue
    top_products_revenue = Product.objects.annotate(
        revenue=Sum(F('orderitem__price_at_purchase') * F('orderitem__quantity'), output_field=FloatField())
    ).order_by('-revenue')[:5]
    
    # Top Products by Profit
    top_products_profit = Product.objects.annotate(
        profit=Sum((F('orderitem__price_at_purchase') - F('orderitem__cost_at_purchase')) * F('orderitem__quantity'), output_field=FloatField())
    ).order_by('-profit')[:5]
    
    top_categories = Category.objects.annotate(
        revenue=Sum(F('products__orderitem__price_at_purchase') * F('products__orderitem__quantity'), output_field=FloatField())
    ).order_by('-revenue')[:5]
    
    return render(request, 'dashboard/analytics.html', {
        'chart_labels': json.dumps(chart_labels),
        'chart_revenue': json.dumps(chart_revenue),
        'chart_profit': json.dumps(chart_profit),
        'status_labels': json.dumps(status_labels),
        'status_data': json.dumps(status_data),
        'top_products_revenue': top_products_revenue,
        'top_products_profit': top_products_profit,
        'top_categories': top_categories,
        'page_title': 'Finance & Analytics Center'
    })

@admin_required
def global_search(request):
    query = request.GET.get('q', '').strip()
    results = {}
    
    if query:
        # Users
        results['users'] = User.objects.filter(
            Q(first_name__icontains=query) | 
            Q(last_name__icontains=query) | 
            Q(email__icontains=query) |
            Q(username__icontains=query)
        )[:10]
        
        # Orders
        results['orders'] = Order.objects.filter(
            Q(order_number__icontains=query) |
            Q(full_name__icontains=query)
        )[:10]
        
        # Products
        results['products'] = Product.objects.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query)
        )[:10]
        
        # Coupons
        results['coupons'] = Coupon.objects.filter(
            Q(code__icontains=query)
        )[:10]
        
    return render(request, 'dashboard/search_results.html', {
        'query': query,
        'results': results,
        'page_title': 'Search Results'
    })

@admin_required
def export_csv(request, export_type):
    response = HttpResponse(content_type='text/csv')
    
    if export_type == 'orders':
        response['Content-Disposition'] = 'attachment; filename="orders.csv"'
        writer = csv.writer(response)
        writer.writerow(['Order Number', 'Date', 'Customer', 'Status', 'Payment Status', 'Total'])
        for order in Order.objects.all().order_by('-created_at'):
            writer.writerow([order.order_number, order.created_at, order.user.get_full_name() or order.user.username, order.status, order.payment_status, order.total_amount])
            
    elif export_type == 'products':
        response['Content-Disposition'] = 'attachment; filename="products.csv"'
        writer = csv.writer(response)
        writer.writerow(['SKU', 'Name', 'Stock', 'Price', 'Status'])
        for p in Product.objects.all().order_by('name'):
            status = 'Archived' if p.is_archived else 'Active'
            writer.writerow([p.sku, p.name, p.stock, p.selling_price, status])
            
    elif export_type == 'customers':
        response['Content-Disposition'] = 'attachment; filename="customers.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Username', 'Email', 'Joined'])
        for u in User.objects.all().order_by('-date_joined'):
            writer.writerow([u.id, u.username, u.email, u.date_joined])
            
    return response
