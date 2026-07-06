from .models import WishlistItem

def wishlist_processor(request):
    if request.user.is_authenticated:
        count = WishlistItem.objects.filter(wishlist__user=request.user).count()
        return {'wishlist_count': count}
    return {'wishlist_count': 0}
