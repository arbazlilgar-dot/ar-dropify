from django.db.models import Sum
from .utils import _get_or_create_cart

def cart_count(request):
    """
    Returns the total number of items in the cart globally for all templates.
    """
    if request.user.is_authenticated or request.session.session_key:
        cart = _get_or_create_cart(request)
        total_quantity = cart.items.aggregate(total=Sum('quantity'))['total']
        return {'cart_count': total_quantity or 0}
    return {'cart_count': 0}
