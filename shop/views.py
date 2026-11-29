import logging

from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import OrderForm
from .models import Category, Order, OrderItem, Product
from .telegram import notify_order

log = logging.getLogger(__name__)


def home(request):
    products = Product.objects.filter(is_active=True).select_related("category")
    category = None
    slug = request.GET.get("cat")
    if slug:
        category = get_object_or_404(Category, slug=slug)
        products = products.filter(category=category)
    q = request.GET.get("q", "").strip()
    if q:
        # Qidiruv ikkala tilda ham ishlaydi
        products = products.filter(Q(name__icontains=q) | Q(name_ru__icontains=q))
    categories = list(
        Category.objects.annotate(n=Count("products", filter=Q(products__is_active=True)))
    )
    return render(
        request,
        "shop/home.html",
        {
            "products": products,
            "categories": categories,
            "total_count": sum(c.n for c in categories),
            "active_category": category,
            "q": q,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("gallery"),
        slug=slug,
        is_active=True,
    )
    related = Product.objects.filter(category=product.category, is_active=True).exclude(
        pk=product.pk
    )[:4]
    return render(request, "shop/product.html", {"product": product, "related": related})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    size = request.POST.get("size", "")
    if product.size_list and size not in product.size_list:
        size = product.size_list[0]
    color = request.POST.get("color", "")
    if product.color_list and color not in product.color_list:
        color = product.color_list[0]
    if not product.color_list:
        color = ""
    Cart(request).add(product, size, color)
    return redirect("shop:cart")


def cart_detail(request):
    cart = Cart(request)
    return render(request, "shop/cart.html", {"items": cart.items(), "total": cart.total})


@require_POST
def cart_update(request, key):
    cart = Cart(request)
    try:
        qty = int(request.POST.get("quantity", 1))
    except ValueError:
        qty = 1
    cart.set_quantity(key, qty)
    return redirect("shop:cart")


@require_POST
def cart_remove(request, key):
    Cart(request).remove(key)
    return redirect("shop:cart")


def checkout(request):
    cart = Cart(request)
    items = cart.items()
    if not items:
        return redirect("shop:cart")

    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            if form.is_spam:
                # Bot: buyurtma yaratilmaydi, lekin xato ham ko'rsatilmaydi.
                log.warning("Spam (honeypot) aniqlandi, buyurtma yaratilmadi.")
                return redirect("shop:home")
            with transaction.atomic():
                order = form.save(commit=False)
                order.total = sum(i["subtotal"] for i in items)
                order.save()
                OrderItem.objects.bulk_create(
                    OrderItem(
                        order=order,
                        product=i["product"],
                        name=i["product"].name,
                        size=i["size"],
                        color=i["color"],
                        price=i["product"].price,
                        quantity=i["quantity"],
                    )
                    for i in items
                )
            cart.clear()
            request.session["last_order_id"] = order.pk
            notify_order(order)
            return redirect("shop:thanks", order_id=order.pk)
    else:
        form = OrderForm()
    return render(
        request, "shop/checkout.html", {"form": form, "items": items, "total": cart.total}
    )


def thanks(request, order_id):
    # Shaxsiy ma'lumot (ism, telefon) ko'rinadi: faqat shu buyurtmani bergan brauzerga ochiladi.
    if request.session.get("last_order_id") != order_id:
        return redirect("shop:home")
    order = get_object_or_404(Order, pk=order_id)
    return render(request, "shop/thanks.html", {"order": order})
