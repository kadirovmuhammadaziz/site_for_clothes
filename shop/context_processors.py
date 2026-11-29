from .cart import Cart
from .models import Category


def cart(request):
    return {"cart_count": len(Cart(request))}


def search_categories(request):
    """Qidiruv paneli uchun barcha kategoriyalar (har sahifada)."""
    return {
        "search_categories": list(Category.objects.all()),
        "search_cat": request.GET.get("cat", ""),
    }
