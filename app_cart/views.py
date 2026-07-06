from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from decimal import Decimal
from app_accounts.models import Product
from .models import CartItem
from .utils import _get_or_create_cart, calculate_shipping

from django.http import JsonResponse

def cart_detail(request):
    """
    Displays the user's cart, subtotal, and summary.
    """
    cart = _get_or_create_cart(request)
    items = cart.items.select_related('product').all()
    
    subtotal = Decimal('0.00')
    total_discount = Decimal('0.00')
    
    for item in items:
        # Calculate totals using Decimal
        sell_price = Decimal(str(item.product.selling_price))
        orig_price = Decimal(str(item.product.original_price))
        quantity = Decimal(str(item.quantity))
        
        # Subtotal should be sum of original prices
        subtotal += orig_price * quantity
        if orig_price > sell_price:
            total_discount += (orig_price - sell_price) * quantity

    shipping = calculate_shipping(cart)
    # Final total is subtotal minus discount plus shipping
    final_total = subtotal - total_discount + shipping

    context = {
        'items': items,
        'subtotal': subtotal,
        'total_discount': total_discount,
        'shipping': shipping,
        'final_total': final_total,
    }
    return render(request, 'cart/cart_detail.html', context)

@require_POST
def add_to_cart(request, product_id):
    """
    Adds a product to the cart or increments its quantity.
    """
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))

    if quantity < 1:
        msg = 'Invalid quantity.'
        messages.error(request, msg)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': msg})
        return redirect('cart_detail')

    if product.stock < quantity:
        msg = 'Not enough stock available.'
        messages.error(request, msg)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': msg})
        return redirect('cart_detail')

    cart = _get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': quantity}
    )

    if not created:
        new_quantity = cart_item.quantity + quantity
        if new_quantity > product.stock:
            msg = f'Cannot add more. Only {product.stock} in stock.'
            messages.error(request, msg)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': msg})
        else:
            cart_item.quantity = new_quantity
            cart_item.save()
            msg = f'{product.name} quantity updated in your cart.'
            messages.success(request, msg)
    else:
        msg = f'{product.name} added to your cart.'
        messages.success(request, msg)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        cart_count = sum(i.quantity for i in cart.items.all())
        return JsonResponse({'success': True, 'cart_count': cart_count, 'message': msg})

    return redirect('cart_detail')

@require_POST
def update_cart(request, item_id):
    """
    Updates the quantity of a specific cart item from the cart page.
    """
    cart = _get_or_create_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    
    action = request.POST.get('action')
    
    if action == 'increment':
        if cart_item.quantity < cart_item.product.stock:
            cart_item.quantity += 1
            cart_item.save()
        else:
            messages.warning(request, f'Maximum stock reached for {cart_item.product.name}.')
    elif action == 'decrement':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            # If quantity becomes 0, we can remove it or keep at 1. Let's keep at 1 as per rules.
            messages.warning(request, 'Minimum quantity is 1. Use remove button to delete.')

    return redirect('cart_detail')

@require_POST
def remove_from_cart(request, item_id):
    """
    Removes a product entirely from the cart.
    """
    cart = _get_or_create_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    cart_item.delete()
    messages.success(request, f'{cart_item.product.name} removed from cart.')
    
    return redirect('cart_detail')

@require_POST
def buy_now(request, product_id):
    """
    Isolates 'Buy Now' flow. Adds item to cart and redirects directly to cart page.
    Future compatible with direct checkout redirect.
    """
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))

    if product.stock < quantity:
        messages.error(request, 'Not enough stock available for Buy Now.')
        return redirect(request.META.get('HTTP_REFERER', 'product_list'))

    cart = _get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': quantity}
    )

    if not created:
        new_quantity = cart_item.quantity + quantity
        if new_quantity > product.stock:
            cart_item.quantity = product.stock
        else:
            cart_item.quantity = new_quantity
        cart_item.save()

    return redirect('cart_detail')
