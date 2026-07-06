from .models import Cart, CartItem
from decimal import Decimal

def _get_or_create_cart(request):
    """
    Returns the Cart object for the current user or session.
    Creates a new cart if one doesn't exist.
    """
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        # Force the session to be marked as modified so the middleware sends the cookie
        request.session['cart_initialized'] = True
        cart, created = Cart.objects.get_or_create(session_key=request.session.session_key)
    return cart

def merge_carts(request, user, old_session_key=None):
    """
    Merges a guest cart (via session) into the logged-in user's cart.
    Called upon user login.
    """
    session_key = old_session_key or request.session.session_key
    if not session_key:
        return

    try:
        guest_cart = Cart.objects.get(session_key=session_key, user__isnull=True)
        user_cart, created = Cart.objects.get_or_create(user=user)

        # Merge items
        for guest_item in guest_cart.items.all():
            user_item, item_created = CartItem.objects.get_or_create(
                cart=user_cart,
                product=guest_item.product,
                defaults={'quantity': guest_item.quantity}
            )
            if not item_created:
                # If product already in user cart, preserve latest cart state by adding quantities
                user_item.quantity += guest_item.quantity
                user_item.save()
        
        # Delete the guest cart after merge
        guest_cart.delete()
    except Cart.DoesNotExist:
        pass

def calculate_shipping(cart):
    """
    Reusable helper to calculate shipping.
    Currently hardcoded to 0 for extensibility later.
    """
    return Decimal('0.00')
