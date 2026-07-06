import razorpay
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseBadRequest
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse

from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from app_cart.utils import merge_carts, calculate_shipping
from app_cart.models import Cart
from django.utils import timezone
from decimal import Decimal
from .models import Address, Order, OrderItem, Coupon, CouponUsage
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
import random
from .models import Product, Category, Brand, UserProfile, EmailOTP

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    brands = Brand.objects.all()
    products = Product.objects.select_related('category', 'brand').filter(is_archived=False)

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    brand_slug = request.GET.get('brand')
    if brand_slug:
        products = products.filter(brand__slug=brand_slug)

    sort_by = request.GET.get('sort')
    if sort_by == 'price_asc':
        products = products.order_by('selling_price')
    elif sort_by == 'price_desc':
        products = products.order_by('-selling_price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    else:
        products = products.order_by('-created_at')

    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    user_wishlist_ids = WishlistItem.objects.filter(wishlist__user=request.user).values_list('product_id', flat=True) if request.user.is_authenticated else []

    context = {
        'category': category,
        'categories': categories,
        'brands': brands,
        'products': page_obj,
        'current_brand': brand_slug,
        'current_sort': sort_by,
        'user_wishlist_ids': user_wishlist_ids,
    }
    return render(request, 'products/product_list.html', context)

def generate_otp():
    return str(random.randint(100000, 999999))

def send_otp_email(email, otp):
    subject = 'Your AR Dropify Verification Code'
    message = f'Your verification code is: {otp}'
    try:
        send_mail(subject, message, settings.EMAIL_HOST_USER, [email])
        return True
    except Exception as e:
        print("Email sending failed:", e)
        return False

def signup_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        mobile_number = request.POST.get('mobile_number')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('signup')
        
        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'Email already registered.')
            return redirect('signup')
        
        user = User.objects.create_user(username=email, email=email, password=password)
        profile = user.profile
        profile.full_name = full_name
        profile.mobile_number = mobile_number
        profile.is_verified = True
        profile.save()

        old_session_key = request.session.session_key
        auth_login(request, user, backend="app_accounts.backends.EmailAuthBackend")
        merge_carts(request, user, old_session_key)
        
        messages.success(request, 'Account created successfully! Welcome to AR Dropify.')
        return redirect('home')
        
    return render(request, 'accounts/signup.html')

def verify_email_view(request):
    user_id = request.session.get('verify_user_id')
    email = request.session.get('verify_email')
    
    if not user_id:
        messages.error(request, 'Session expired. Please log in to verify.')
        return redirect('login')

    if request.method == 'POST':
        otp_entered = request.POST.get('otp')
        otp_obj = EmailOTP.objects.filter(user_id=user_id, otp=otp_entered).last()
        
        if otp_obj:
            user = User.objects.get(id=user_id)
            user.profile.is_verified = True
            user.profile.save()
            EmailOTP.objects.filter(user_id=user_id).delete()
            
            auth_login(request, user, backend="app_accounts.backends.EmailAuthBackend")
            
            request.session.pop("verify_user_id", None)
            request.session.pop("verify_email", None)
            
            messages.success(request, "Email verified successfully! Welcome to AR Dropify.")
            return redirect("product_list")
        else:
            messages.error(request, "Invalid OTP. Please try again.")
            
    return render(request, "accounts/verify_otp.html", {"email": email})

def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        remember_me = request.POST.get("remember_me")

        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            old_session_key = request.session.session_key
            auth_login(request, user)
            merge_carts(request, user, old_session_key)
            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)
            messages.success(request, "Logged in successfully.")
            next_url = request.GET.get("next") or request.POST.get("next")
            if next_url:
                return redirect(next_url)
            if user.is_staff or user.is_superuser:
                return redirect('dashboard_home')
            return redirect("home")
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "accounts/login.html")

def logout_view(request):
    auth_logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect("home")

def forgot_password_view(request):
    if request.method == "POST":
        action = request.POST.get("action")
        
        if action == "send_otp":
            email = request.POST.get("email")
            user = User.objects.filter(email__iexact=email).first()
            if user:
                EmailOTP.objects.filter(user=user).delete()  # Clean old OTPs
                otp = generate_otp()
                EmailOTP.objects.create(user=user, otp=otp)
                send_otp_email(email, otp)
                request.session["reset_email"] = email
                messages.success(request, "OTP sent to your email. It expires in 10 minutes.")
            else:
                messages.error(request, "Email not found.")
        
        elif action == "verify_otp":
            email = request.session.get("reset_email")
            otp_entered = request.POST.get("otp")
            user = User.objects.filter(email__iexact=email).first()
            
            if user:
                otp_obj = EmailOTP.objects.filter(user_id=user.id, otp=otp_entered).last()
                if otp_obj:
                    from django.utils import timezone
                    from datetime import timedelta
                    if timezone.now() - otp_obj.created_at > timedelta(minutes=10):
                        messages.error(request, "OTP has expired. Please request a new one.")
                    else:
                        request.session["reset_verified"] = True
                        messages.success(request, "OTP Verified. Please set a new password.")
                else:
                    messages.error(request, "Invalid OTP.")
                    
        elif action == "reset_password":
            if request.session.get("reset_verified"):
                email = request.session.get("reset_email")
                password = request.POST.get("password")
                confirm_password = request.POST.get("confirm_password")
                
                if password == confirm_password:
                    user = User.objects.filter(email__iexact=email).first()
                    user.set_password(password)
                    user.save()
                    
                    request.session.pop("reset_email", None)
                    request.session.pop("reset_verified", None)
                    EmailOTP.objects.filter(user_id=user.id).delete()
                    
                    messages.success(request, "Password reset successfully. Please log in.")
                    return redirect("login")
                else:
                    messages.error(request, "Passwords do not match.")
            else:
                messages.error(request, "Please verify OTP first.")
                
    return render(request, "accounts/forgot_password.html")

@login_required
def profile_view(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name")
        mobile_number = request.POST.get("mobile_number")
        
        request.user.profile.full_name = full_name
        request.user.profile.mobile_number = mobile_number
        request.user.profile.save()
        
        messages.success(request, "Profile updated successfully.")
        return redirect("profile")
        
    return render(request, "accounts/profile.html")


from django.contrib.auth.decorators import login_required

@login_required

def send_order_email(order, template_name, subject):
    try:
        html_message = render_to_string(template_name, {'order': order})
        plain_message = strip_tags(html_message)
        send_mail(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@ardropify.com',
            [order.user.email],
            html_message=html_message,
            fail_silently=True,
        )
    except Exception as e:
        print("Failed to send email:", e)

@login_required
def apply_coupon_view(request):
    if request.method == 'POST':
        code = request.POST.get('coupon_code')
        try:
            coupon = Coupon.objects.get(code__iexact=code)
            if not coupon.is_valid():
                messages.error(request, 'Coupon is expired or inactive.')
                return redirect('checkout')
            
            usage_count = CouponUsage.objects.filter(user=request.user, coupon=coupon).count()
            if usage_count >= coupon.user_limit:
                messages.error(request, 'You have reached the maximum usage limit for this coupon.')
                return redirect('checkout')
                
            request.session['coupon_id'] = coupon.id
            messages.success(request, 'Coupon applied successfully!')
        except Coupon.DoesNotExist:
            messages.error(request, 'Invalid coupon code.')
            
    return redirect('checkout')

@login_required
def remove_coupon_view(request):
    if 'coupon_id' in request.session:
        del request.session['coupon_id']
        messages.success(request, 'Coupon removed.')
    return redirect('checkout')

@login_required

def get_cart_totals(cart, coupon=None):
    from decimal import Decimal
    subtotal = Decimal('0.00')
    total_discount = Decimal('0.00')
    items = cart.items.select_related('product').all()
    for item in items:
        sell_price = Decimal(str(item.product.selling_price))
        orig_price = Decimal(str(item.product.original_price))
        quantity = Decimal(str(item.quantity))
        subtotal += orig_price * quantity
        if orig_price > sell_price:
            total_discount += (orig_price - sell_price) * quantity
    shipping = calculate_shipping(cart)
    cart_total = subtotal - total_discount + shipping
    coupon_discount = Decimal('0.00')
    if coupon and coupon.is_valid() and cart_total >= coupon.minimum_order_amount:
        if coupon.discount_type == 'Flat':
            coupon_discount = Decimal(str(coupon.discount_value))
        else:
            coupon_discount = cart_total * (Decimal(str(coupon.discount_value)) / Decimal('100.00'))
        if coupon.maximum_discount and coupon_discount > coupon.maximum_discount:
            coupon_discount = Decimal(str(coupon.maximum_discount))
    final_total = cart_total - coupon_discount
    return items, subtotal, total_discount, shipping, cart_total, coupon_discount, final_total
def checkout_view(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart or not cart.items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('cart_detail')
    
    coupon = None
    if 'coupon_id' in request.session:
        try:
            coupon = Coupon.objects.get(id=request.session['coupon_id'])
        except Coupon.DoesNotExist:
            del request.session['coupon_id']
            
    items, subtotal, total_discount, shipping, cart_total, coupon_discount, final_total = get_cart_totals(cart, coupon)
    
    for item in items:
        if item.quantity > item.product.stock:
            messages.error(request, f'Not enough stock for {item.product.name}. Only {item.product.stock} left.')
            return redirect('cart_detail')
            
    addresses = Address.objects.filter(user=request.user)

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        phone_number = request.POST.get('phone_number')
        address_line_1 = request.POST.get('address_line_1')
        address_line_2 = request.POST.get('address_line_2', '')
        city = request.POST.get('city')
        state = request.POST.get('state')
        pincode = request.POST.get('pincode')
        
        if full_name and phone_number and address_line_1 and city and state and pincode:
            new_address = Address.objects.create(
                user=request.user,
                full_name=full_name,
                phone_number=phone_number,
                address_line_1=address_line_1,
                address_line_2=address_line_2,
                city=city,
                state=state,
                pincode=pincode
            )
            messages.success(request, 'Address added successfully!')
            return redirect('checkout')

    context = {
        'addresses': addresses,
        'items': items,
        'subtotal': subtotal,
        'discount': total_discount,
        'shipping': shipping,
        'cart_total': cart_total,
        'coupon': coupon,
        'coupon_discount': coupon_discount,
        'final_total': final_total,
        'razorpay_key': getattr(settings, 'RAZORPAY_KEY_ID', ''),
    }
    return render(request, 'orders/checkout.html', context)

@login_required
@login_required
def place_order_view(request):
    if request.method != 'POST':
        return redirect('checkout')
        
    address_id = request.POST.get('address_id')
    payment_method = request.POST.get('payment_method', 'COD')
    
    if not address_id:
        messages.error(request, 'Please select a delivery address.')
        return redirect('checkout')
        
    address = Address.objects.filter(id=address_id, user=request.user).first()
    if not address:
        messages.error(request, 'Invalid address selected.')
        return redirect('checkout')
        
    cart = Cart.objects.filter(user=request.user).first()
    if not cart or not cart.items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('cart_detail')
        
    coupon = None
    if 'coupon_id' in request.session:
        try:
            coupon = Coupon.objects.get(id=request.session['coupon_id'])
        except Coupon.DoesNotExist:
            pass
            
    items, subtotal, total_discount, shipping, cart_total, coupon_discount, final_total = get_cart_totals(cart, coupon)
    
    for item in items:
        if item.quantity > item.product.stock:
            messages.error(request, f'Not enough stock for {item.product.name}. Only {item.product.stock} left.')
            return redirect('checkout')
    
    order_number = f"ORD-{timezone.now().strftime('%Y%m%d')}-{request.user.id}{timezone.now().strftime('%H%M%S')}"
    
    # 1. Create Pending Order for ALL methods
    order = Order.objects.create(
        order_number=order_number,
        user=request.user,
        address=address,
        total_amount=final_total,
        coupon=coupon,
        discount_amount=coupon_discount,
        payment_method=payment_method,
        payment_status='Pending',
        status='Pending'
    )
    
    for item in items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            price_at_purchase=item.product.selling_price,
            quantity=item.quantity
        )
        
    if payment_method == 'COD':
        # Apply reductions & increments
        for item in items:
            item.product.stock -= item.quantity
            item.product.save()
            
        if coupon:
            CouponUsage.objects.create(user=request.user, coupon=coupon, order=order)
            coupon.used_count += 1
            coupon.save()
            if 'coupon_id' in request.session:
                del request.session['coupon_id']
                
        cart.items.all().delete()
        order.status = 'Confirmed'
        order.save() # Triggers email
        
        return redirect('order_detail', order_number=order.order_number)
        
    elif payment_method == 'Razorpay':
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        razorpay_amount = int(final_total * 100) # In paise
        
        data = {
            "amount": razorpay_amount,
            "currency": "INR",
            "receipt": order.order_number,
        }
        
        payment = client.order.create(data=data)
        
        context = {
            'order': order,
            'razorpay_order_id': payment['id'],
            'razorpay_merchant_key': settings.RAZORPAY_KEY_ID,
            'razorpay_amount': razorpay_amount,
            'currency': 'INR',
            'callback_url': request.build_absolute_uri('/payment/callback/'),
        }
        
        return render(request, 'orders/razorpay_checkout.html', context)
    
    else:
        messages.error(request, 'Invalid payment method.')
        return redirect('checkout')

@csrf_exempt
def payment_callback_view(request):
    if request.method == "POST":
        payment_id = request.POST.get('razorpay_payment_id', '')
        razorpay_order_id = request.POST.get('razorpay_order_id', '')
        signature = request.POST.get('razorpay_signature', '')
        order_number = request.POST.get('shopping_order_id')
        
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        
        try:
            client.utility.verify_payment_signature(params_dict)
            if order_number:
                order = Order.objects.get(order_number=order_number)
                
                order.payment_status = 'Success'
                order.payment_id = payment_id
                order.status = 'Confirmed'
                order.save() # Triggers email
                
                # Reduce inventory and usage
                cart = Cart.objects.filter(user=order.user).first()
                if cart:
                    for item in cart.items.all():
                        item.product.stock -= item.quantity
                        item.product.save()
                    cart.items.all().delete()
                    
                if order.coupon:
                    CouponUsage.objects.create(user=order.user, coupon=order.coupon, order=order)
                    order.coupon.used_count += 1
                    order.coupon.save()
                    
                return redirect('order_detail', order_number=order.order_number)
            
        except razorpay.errors.SignatureVerificationError:
            if order_number:
                order = Order.objects.get(order_number=order_number)
                order.payment_status = 'Failed'
                order.save()
            return render(request, 'orders/payment_failed.html')
            
    return redirect('home')

def verify_payment_view(request):
    if request.method == "POST":
        data = request.POST
        payment_id = data.get('razorpay_payment_id', '')
        razorpay_order_id = data.get('razorpay_order_id', '')
        signature = data.get('razorpay_signature', '')
        
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        
        try:
            client.utility.verify_payment_signature(params_dict)
            
            # Payment successful, create Order
            checkout_data = request.session.get('razorpay_checkout', {})
            if not checkout_data:
                return JsonResponse({'status': 'Failed', 'message': 'Session expired'}, status=400)
                
            cart = Cart.objects.filter(user=request.user).first()
            address = Address.objects.filter(id=checkout_data.get('address_id')).first()
            coupon = Coupon.objects.filter(id=checkout_data.get('coupon_id')).first() if checkout_data.get('coupon_id') else None
            
            if not cart or not cart.items.exists():
                return JsonResponse({'status': 'Failed', 'message': 'Cart is empty'}, status=400)
                
            order = Order.objects.create(
                order_number=checkout_data.get('order_number'),
                user=request.user,
                address=address,
                total_amount=Decimal(checkout_data.get('final_total')),
                coupon=coupon,
                discount_amount=Decimal(checkout_data.get('coupon_discount', '0.00')),
                payment_method='Razorpay',
                payment_id=payment_id,
                payment_status='Success',
                status='Confirmed'
            )
            
            items = cart.items.select_related('product').all()
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    price_at_purchase=item.product.selling_price,
                    quantity=item.quantity
                )
                item.product.stock -= item.quantity
                item.product.save()
                
            if coupon:
                CouponUsage.objects.create(user=request.user, coupon=coupon, order=order)
                coupon.used_count += 1
                coupon.save()
                
            cart.items.all().delete()
            if 'coupon_id' in request.session:
                del request.session['coupon_id']
            if 'razorpay_checkout' in request.session:
                del request.session['razorpay_checkout']
                
            send_order_email(order, 'orders/emails/order_placed.html', f'Order Confirmation: {order.order_number}')
            return render(request, 'orders/payment_success.html', {'order': order})
            
        except razorpay.errors.SignatureVerificationError:
            # Payment Failed, DO NOT CREATE ORDER
            if 'razorpay_checkout' in request.session:
                del request.session['razorpay_checkout']
            return render(request, 'orders/payment_failed.html')
            
    return redirect('home')

@login_required
def my_orders_view(request):
    orders = Order.objects.prefetch_related('items__product').filter(user=request.user).order_by('-created_at')
    return render(request, 'orders/my_orders.html', {'orders': orders})

from django.shortcuts import get_object_or_404
from django.db import transaction

@login_required
def order_detail_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    items = order.items.select_related('product').all()
    
    # Pre-calculate timeline states
    statuses = ['Pending', 'Confirmed', 'Packed', 'Shipped', 'Out For Delivery', 'Delivered']
    
    try:
        current_idx = statuses.index(order.status)
    except ValueError:
        current_idx = -1 # Cancelled, Returned, Refunded
        
    timeline = []
    for idx, status in enumerate(statuses):
        state = 'future'
        if order.status in ['Cancelled', 'Returned', 'Refunded']:
            if idx == 0:
                state = 'completed'
            else:
                state = 'cancelled'
        else:
            if idx < current_idx:
                state = 'completed'
            elif idx == current_idx:
                state = 'current'
            
        timeline.append({'status': status, 'state': state})
        
    context = {
        'order': order,
        'items': items,
        'timeline': timeline,
        'is_cancellable': order.status in ['Pending', 'Confirmed', 'Packed'],
        'total_count': sum(item.quantity for item in items)
    }
    return render(request, 'orders/order_detail.html', context)


@login_required
def cancel_order_view(request, order_number):
    if request.method == 'POST':
        order = Order.objects.filter(order_number=order_number, user=request.user).first()
        if not order:
            messages.error(request, 'Order not found.')
            return redirect('my_orders')
            
        if order.status not in ['Pending', 'Confirmed', 'Packed']:
            messages.error(request, f'Order cannot be cancelled. Current status is {order.status}.')
            return redirect('order_detail', order_number=order_number)
            
        order.status = 'Cancelled'
        order.save()
        
        # Restore stock
        for item in order.items.all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save()
                
        send_order_email(order, 'orders/emails/order_cancelled.html', f'Order Cancelled: {order.order_number}')
        messages.success(request, f'Order {order_number} has been cancelled successfully.')
    return redirect('order_detail', order_number=order_number)

@login_required
def reorder_view(request, order_number):
    if request.method != 'POST':
        return redirect('order_detail', order_number=order_number)
        
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    cart = Cart.objects.filter(user=request.user).first()
    if not cart:
        cart = Cart.objects.create(user=request.user)
        
    added_count = 0
    partial_msg = []
    out_of_stock_msg = []
    
    from app_cart.models import CartItem
    
    for item in order.items.all():
        if not item.product:
            continue
            
        product = item.product
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': 0}
        )
        
        desired_total = cart_item.quantity + item.quantity
        
        if product.stock <= 0:
            out_of_stock_msg.append(product.name)
        elif desired_total <= product.stock:
            cart_item.quantity = desired_total
            cart_item.save()
            added_count += 1
        else:
            # Partial add
            available_to_add = product.stock - cart_item.quantity
            if available_to_add > 0:
                cart_item.quantity += available_to_add
                cart_item.save()
                partial_msg.append(f"{product.name} (Added {available_to_add} max)")
                added_count += 1
            else:
                partial_msg.append(f"{product.name} (Max stock already in cart)")
                
    if added_count > 0:
        msg = 'Items successfully added to your cart.'
        if partial_msg:
            msg += f" Note: {', '.join(partial_msg)}."
        messages.success(request, msg)
    if out_of_stock_msg:
        messages.warning(request, f"Out of stock: {', '.join(out_of_stock_msg)}.")
        if added_count == 0:
            messages.error(request, 'No items could be added to cart.')
            
    return redirect('cart_detail')

@login_required
def invoice_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    items = order.items.select_related('product').all()
    
    subtotal = sum(item.price_at_purchase * item.quantity for item in items)
    
    context = {
        'order': order,
        'items': items,
        'subtotal': subtotal,
        'shipping': order.total_amount - subtotal,
        'company_name': 'AR Dropify',
        'company_address': '123 E-Commerce St, Tech Park, Mumbai - 400001',
    }
    return render(request, 'orders/invoice.html', context)

from django.http import JsonResponse
from django.db.models import Q
from .models import Wishlist, WishlistItem, ProductReview, RecentlyViewed

def toggle_wishlist_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)
        
    product_id = request.POST.get('product_id')
    if not product_id:
        return JsonResponse({'status': 'error', 'message': 'Product ID required'}, status=400)
        
    product = get_object_or_404(Product, id=product_id)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    
    item = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()
    if item:
        item.delete()
        action = 'removed'
    else:
        WishlistItem.objects.create(wishlist=wishlist, product=product)
        action = 'added'
        
    count = WishlistItem.objects.filter(wishlist__user=request.user).count()
    
    return JsonResponse({'status': 'success', 'action': action, 'count': count})

def search_autocomplete_view(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})
        
    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(description__icontains=query) |
        Q(brand__name__icontains=query) |
        Q(category__name__icontains=query)
    ).distinct()[:8]
    
    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name,
            'price': float(p.selling_price),
            'image_url': p.image.url if p.image else '',
            'url': f'/products/{p.slug}/'
        })
        
    return JsonResponse({'results': results})

def quick_view_modal_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    data = {
        'id': product.id,
        'name': product.name,
        'brand': product.brand.name,
        'price': float(product.selling_price),
        'original_price': float(product.original_price),
        'discount': float(product.discount_percentage),
        'rating': float(product.average_rating),
        'review_count': product.review_count,
        'stock': product.stock,
        'image_url': product.image.url if product.image else '',
        'slug': product.slug,
    }
    return JsonResponse({'product': data})

@login_required
def wishlist_page_view(request):
    wishlist = Wishlist.objects.filter(user=request.user).first()
    items = wishlist.items.select_related('product').all() if wishlist else []
    return render(request, 'accounts/wishlist.html', {'items': items})

@login_required
def add_review_view(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        # Verify purchase
        has_purchased = OrderItem.objects.filter(
            order__user=request.user,
            product=product,
            order__status__in=['Pending', 'Confirmed', 'Packed', 'Shipped', 'Delivered']
        ).exists()
        
        if not has_purchased:
            msg = 'You can only review products you have purchased.'
            if is_ajax: return JsonResponse({'success': False, 'message': msg})
            messages.error(request, msg)
            return redirect('product_detail', slug=product.slug)
            
        rating = int(request.POST.get('rating', 0))
        text = request.POST.get('review_text', '')
        
        if rating < 1 or rating > 5:
            msg = 'Invalid rating.'
            if is_ajax: return JsonResponse({'success': False, 'message': msg})
            messages.error(request, msg)
            return redirect('product_detail', slug=product.slug)
            
        review, created = ProductReview.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={'rating': rating, 'review_text': text}
        )
        
        msg = 'Review added successfully!' if created else 'Review updated successfully!'
        
        if is_ajax:
            return JsonResponse({'success': True, 'message': msg})
            
        messages.success(request, msg)
        return redirect('product_detail', slug=product.slug)
        
    return redirect('home')

@login_required
def delete_review_view(request, review_id):
    review = get_object_or_404(ProductReview, id=review_id, user=request.user)
    slug = review.product.slug
    review.delete()
    messages.success(request, 'Review deleted successfully.')
    return redirect('product_detail', slug=slug)


from django.db.models import Count, Q

def home(request):
    used_ids = set()
    
    # 1. Trending
    trending_products = list(Product.objects.annotate(order_count=Count('orderitem')).order_by('-order_count')[:8])
    if 'trending_products' not in request.session or True: # Force refresh for now, could use cache
        trending_products = list(Product.objects.select_related('category', 'brand').filter(is_archived=False).order_by('-created_at')[:8])
    
    used_ids.update(p.id for p in trending_products)
    
    # 2. Top Rated (Exclude trending)
    top_rated = list(Product.objects.select_related('category', 'brand').filter(average_rating__gt=0).exclude(id__in=used_ids).order_by('-average_rating', '-review_count')[:8])
    used_ids.update(p.id for p in top_rated)
    
    # 3. Most Wishlisted (Exclude trending & top rated)
    most_wishlisted = list(Product.objects.select_related('category', 'brand').filter(wishlist_count__gt=0).exclude(id__in=used_ids).order_by('-wishlist_count')[:8])
    
    # 4. Recently Viewed (Allowed to be duplicate, as it reflects user's history, but let's limit it)
    recently_viewed_products = []
    if request.user.is_authenticated:
        recently_viewed_products = [rv.product for rv in RecentlyViewed.objects.select_related('product').filter(user=request.user)[:8]]
    else:
        rv_ids = request.session.get('recently_viewed', [])
        recently_viewed_qs = Product.objects.select_related('category', 'brand').filter(id__in=rv_ids)
        recently_viewed_products = sorted(recently_viewed_qs, key=lambda x: rv_ids.index(x.id)) if rv_ids else []

    user_wishlist_ids = WishlistItem.objects.filter(wishlist__user=request.user).values_list('product_id', flat=True) if request.user.is_authenticated else []

    context = {
        'trending_products': trending_products,
        'top_rated': top_rated,
        'most_wishlisted': most_wishlisted,
        'recently_viewed_products': recently_viewed_products,
        'user_wishlist_ids': user_wishlist_ids
    }
    return render(request, 'index.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product.objects.prefetch_related('reviews__user'), slug=slug)
    
    # Track recently viewed
    if request.user.is_authenticated:
        rv, created = RecentlyViewed.objects.get_or_create(user=request.user, product=product)
        if not created:
            rv.save() # Update viewed_at
        
        # Keep only last 10
        rvs = RecentlyViewed.objects.filter(user=request.user)
        if rvs.count() > 10:
            for old_rv in rvs[10:]:
                old_rv.delete()
    else:
        rv_ids = request.session.get('recently_viewed', [])
        if product.id in rv_ids:
            rv_ids.remove(product.id)
        rv_ids.insert(0, product.id)
        rv_ids = rv_ids[:10]
        request.session['recently_viewed'] = rv_ids
        
    # Get recently viewed for display (exclude current)
    recently_viewed_products = []
    if request.user.is_authenticated:
        recently_viewed_products = [rv.product for rv in RecentlyViewed.objects.filter(user=request.user).exclude(product=product)[:4]]
    else:
        rv_ids = request.session.get('recently_viewed', [])
        recently_viewed_products = [p for p in Product.objects.filter(id__in=rv_ids).exclude(id=product.id)]
        recently_viewed_products = sorted(recently_viewed_products, key=lambda x: rv_ids.index(x.id))[:4] if rv_ids else []

    # Related Products
    related_products = Product.objects.select_related('category', 'brand').filter(
        Q(category=product.category) | Q(brand=product.brand)
    ).exclude(id=product.id).distinct()[:4]
    
    # Reviews
    reviews = product.reviews.all().order_by('-created_at')
    
    # Rating Breakdown
    rating_breakdown = {5:0, 4:0, 3:0, 2:0, 1:0}
    total_reviews = reviews.count()
    if total_reviews > 0:
        for r in reviews:
            if r.rating in rating_breakdown:
                rating_breakdown[r.rating] += 1
        for k in rating_breakdown:
            rating_breakdown[k] = int((rating_breakdown[k] / total_reviews) * 100)
            
    # Check if user can review
    can_review = False
    if request.user.is_authenticated:
        # Check if already reviewed
        has_reviewed = reviews.filter(user=request.user).exists()
        if not has_reviewed:
            has_purchased = OrderItem.objects.filter(
                order__user=request.user,
                product=product,
                order__status__in=['Pending', 'Confirmed', 'Packed', 'Shipped', 'Delivered']
            ).exists()
            can_review = has_purchased

    user_wishlist_ids = WishlistItem.objects.filter(wishlist__user=request.user).values_list('product_id', flat=True) if request.user.is_authenticated else []

    context = {
        'product': product,
        'related_products': related_products,
        'recently_viewed_products': recently_viewed_products,
        'reviews': reviews,
        'rating_breakdown': rating_breakdown,
        'can_review': can_review,
        'user_wishlist_ids': user_wishlist_ids
    }
    return render(request, 'products/product_detail.html', context)
