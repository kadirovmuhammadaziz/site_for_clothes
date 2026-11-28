from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .models import Category, Order, Product


class ShopFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Ko'ylaklar", slug="koylaklar")
        cls.p1 = Product.objects.create(
            category=cls.cat, name="Oq ko'ylak", slug="oq-koylak", price=150000, sizes="S,M,L"
        )
        cls.hidden = Product.objects.create(
            category=cls.cat, name="Yashirin", slug="yashirin", price=1000, is_active=False
        )

    def test_home_lists_only_active_products(self):
        r = self.client.get(reverse("shop:home"))
        self.assertContains(r, "Oq ko&#x27;ylak")
        self.assertNotContains(r, "Yashirin")

    def test_search_and_category_filter(self):
        r = self.client.get(reverse("shop:home"), {"q": "zzz"})
        self.assertContains(r, "mahsulot topilmadi")
        r = self.client.get(reverse("shop:home"), {"cat": "koylaklar"})
        self.assertContains(r, "Oq ko&#x27;ylak")

    def test_inactive_product_page_404(self):
        r = self.client.get(reverse("shop:product", args=[self.hidden.slug]))
        self.assertEqual(r.status_code, 404)

    def test_add_to_cart_merges_same_size_and_invalid_size_falls_back(self):
        url = reverse("shop:cart_add", args=[self.p1.id])
        self.client.post(url, {"size": "M"})
        self.client.post(url, {"size": "M"})
        self.client.post(url, {"size": "XXL"})  # noto'g'ri -> birinchi o'lcham (S)
        r = self.client.get(reverse("shop:cart"))
        items = r.context["items"]
        self.assertEqual(len(items), 2)
        self.assertEqual(r.context["total"], 150000 * 3)

    def test_empty_checkout_redirects_to_cart(self):
        r = self.client.get(reverse("shop:checkout"))
        self.assertRedirects(r, reverse("shop:cart"))

    @patch("shop.views.notify_order")
    def test_checkout_creates_order_clears_cart_and_notifies(self, notify):
        self.client.post(reverse("shop:cart_add", args=[self.p1.id]), {"size": "L"})
        r = self.client.post(
            reverse("shop:checkout"),
            {"full_name": "Ali", "phone": "+998901234567", "address": "Toshkent"},
        )
        order = Order.objects.get()
        self.assertRedirects(r, reverse("shop:thanks", args=[order.pk]))
        self.assertEqual(order.total, 150000)
        self.assertEqual(order.items.get().size, "L")
        notify.assert_called_once_with(order)
        self.assertEqual(self.client.get(reverse("shop:cart")).context["items"], [])

    def test_checkout_validation_keeps_cart(self):
        self.client.post(reverse("shop:cart_add", args=[self.p1.id]), {"size": "L"})
        r = self.client.post(reverse("shop:checkout"), {"full_name": "", "phone": "", "address": ""})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    @patch("shop.views.notify_order", return_value=False)
    def test_order_saved_even_if_telegram_fails(self, _):
        self.client.post(reverse("shop:cart_add", args=[self.p1.id]), {"size": "S"})
        self.client.post(
            reverse("shop:checkout"),
            {"full_name": "Ali", "phone": "+998901234567", "address": "Toshkent"},
        )
        self.assertEqual(Order.objects.count(), 1)


class TelegramTests(TestCase):
    def test_not_configured_returns_false(self):
        from .telegram import notify_order

        with self.settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID=""):
            order = Order.objects.create(full_name="A", phone="1", address="x", total=1)
            self.assertFalse(notify_order(order))

    def test_message_format_contains_items_and_total(self):
        from .models import OrderItem
        from .telegram import format_order

        order = Order.objects.create(full_name="Ali", phone="+998", address="Toshkent", total=300000)
        OrderItem.objects.create(order=order, name="Ko'ylak", size="M", price=150000, quantity=2)
        text = format_order(order)
        self.assertIn("Ko'ylak (M) × 2", text)
        self.assertIn("300,000", text)
