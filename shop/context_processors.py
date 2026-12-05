from .cart import Cart
from .favorites import Favorites
from .models import Category


def cart(request):
    return {"cart_count": len(Cart(request))}


def search_categories(request):
    """Qidiruv paneli uchun barcha kategoriyalar (har sahifada)."""
    return {
        "search_categories": list(Category.objects.all()),
        "search_cat": request.GET.get("cat", ""),
    }


def favorites(request):
    favs = Favorites(request)
    return {"fav_ids": set(favs.ids()), "fav_count": len(favs)}
