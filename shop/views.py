from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import OrderForm
from .models import Category, Order, OrderItem, Product
from .telegram import notify_order


def home(request):
    products = Product.objects.filter(is_active=True).select_related("category")
    category = None
    slug = request.GET.get("cat")
    if slug:
        category = get_object_or_404(Category, slug=slug)
        products = products.filter(category=category)
    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(name__icontains=q)
    return render(
        request,
        "shop/home.html",
        {
            "products": products,
            "categories": Category.objects.all(),
            "active_category": category,
            "q": q,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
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
    Cart(request).add(product, size)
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
                        price=i["product"].price,
                        quantity=i["quantity"],
                    )
                    for i in items
                )
            cart.clear()
            notify_order(order)
            return redirect("shop:thanks", order_id=order.pk)
    else:
        form = OrderForm()
    return render(
        request, "shop/checkout.html", {"form": form, "items": items, "total": cart.total}
    )


def thanks(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    return render(request, "shop/thanks.html", {"order": order})
