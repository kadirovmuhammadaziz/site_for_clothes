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


# ---------------------------------------------------------------------------
# Yangi imkoniyatlar: telefon, spam, tillar, SEO, galereya, admin
# ---------------------------------------------------------------------------
import json
import re

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from .forms import OrderForm
from .models import ProductImage

PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4"
    b"\x89\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa7\x9a\xa0\xa0\x00\x00\x00\x00IEND\xaeB`\x82"
)


def make_shop():
    cat = Category.objects.create(name="Ko'ylaklar", name_ru="Рубашки", slug="koylaklar")
    prod = Product.objects.create(
        category=cat, name="Oq ko'ylak", name_ru="Белая рубашка", slug="oq-koylak",
        description="Paxtadan", description_ru="Из хлопка", price=150000, sizes="S,M",
    )
    return cat, prod


def order_data(**kw):
    data = {"full_name": "Ali Valiyev", "phone": "+998 90 123 45 67", "address": "Toshkent"}
    data.update(kw)
    return data


class PhoneAndSpamTests(TestCase):
    def check_phone(self, raw):
        form = OrderForm(order_data(phone=raw))
        return form.cleaned_data["phone"] if form.is_valid() else None

    def test_phone_formats_are_normalized(self):
        for raw in ["+998 90 123 45 67", "998901234567", "90 123-45-67", "(90) 1234567", "+998901234567"]:
            self.assertEqual(self.check_phone(raw), "+998901234567", raw)

    def test_bad_phones_rejected(self):
        for raw in ["abc", "123", "+7 999 123 45 67", "+998 90 123 45", "99890123456789"]:
            self.assertIsNone(self.check_phone(raw), raw)

    def test_name_is_cleaned_and_min_length(self):
        form = OrderForm(order_data(full_name="  Ali   Valiyev "))
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["full_name"], "Ali Valiyev")
        self.assertFalse(OrderForm(order_data(full_name="A")).is_valid())

    def test_honeypot_blocks_bot_without_creating_order(self):
        _, prod = make_shop()
        self.client.post(reverse("shop:cart_add", args=[prod.id]), {"size": "S"})
        r = self.client.post(reverse("shop:checkout"), order_data(website="http://spam.example"))
        self.assertRedirects(r, reverse("shop:home"), fetch_redirect_response=False)
        self.assertEqual(Order.objects.count(), 0)

    @patch("shop.views.notify_order")
    def test_phone_is_saved_normalized(self, _):
        _, prod = make_shop()
        self.client.post(reverse("shop:cart_add", args=[prod.id]), {"size": "S"})
        self.client.post(reverse("shop:checkout"), order_data(phone="90 123 45 67"))
        self.assertEqual(Order.objects.get().phone, "+998901234567")


class ThanksPrivacyTests(TestCase):
    @patch("shop.views.notify_order")
    def test_thanks_only_for_own_order(self, _):
        _, prod = make_shop()
        self.client.post(reverse("shop:cart_add", args=[prod.id]), {"size": "S"})
        self.client.post(reverse("shop:checkout"), order_data())
        order = Order.objects.get()
        self.assertContains(self.client.get(reverse("shop:thanks", args=[order.pk])), "Ali Valiyev")
        # boshqa brauzer (sessiyasiz) boshqaning ma'lumotini ko'ra olmaydi
        from django.test import Client

        stranger = Client().get(reverse("shop:thanks", args=[order.pk]))
        self.assertRedirects(stranger, reverse("shop:home"), fetch_redirect_response=False)


class LanguageTests(TestCase):
    def setUp(self):
        self.cat, self.prod = make_shop()

    def test_root_redirects_to_language_prefix(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertRegex(r["Location"], r"^/(uz|ru)/$")

    def test_uz_and_ru_pages(self):
        uz = self.client.get("/uz/")
        self.assertContains(uz, "Savat")
        self.assertContains(uz, "Oq ko&#x27;ylak")
        ru = self.client.get("/ru/")
        self.assertContains(ru, "Корзина")
        self.assertContains(ru, "Белая рубашка")
        self.assertContains(ru, 'lang="ru"')
        self.assertNotContains(ru, "Oq ko&#x27;ylak")

    def test_ru_falls_back_to_uz_when_translation_empty(self):
        Product.objects.filter(pk=self.prod.pk).update(name_ru="")
        self.assertContains(self.client.get("/ru/"), "Oq ko&#x27;ylak")

    def test_language_switch_links_keep_the_same_page(self):
        r = self.client.get(f"/uz/product/{self.prod.slug}/")
        self.assertContains(r, f'href="/ru/product/{self.prod.slug}/"')

    def test_ru_search_by_russian_name(self):
        self.assertContains(self.client.get("/ru/", {"q": "рубашка"}), "Белая рубашка")

    def test_ru_validation_messages_and_labels(self):
        self.client.post("/ru/cart/add/%d/" % self.prod.id, {"size": "S"})
        r = self.client.post("/ru/checkout/", order_data(phone="123"))
        self.assertContains(r, "Введите номер телефона правильно")
        self.assertContains(r, "Телефон")


class SeoTests(TestCase):
    def setUp(self):
        self.cat, self.prod = make_shop()

    def test_head_has_canonical_hreflang_and_og(self):
        r = self.client.get("/uz/")
        self.assertContains(r, 'rel="canonical" href="http://testserver/uz/"')
        self.assertContains(r, 'hreflang="ru" href="http://testserver/ru/"')
        self.assertContains(r, 'hreflang="x-default"')
        self.assertContains(r, 'property="og:title"')

    def test_product_page_jsonld_and_og(self):
        r = self.client.get(f"/ru/product/{self.prod.slug}/")
        html = r.content.decode()
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        data = json.loads(m.group(1))
        self.assertEqual(data["@type"], "Product")
        self.assertEqual(data["name"], "Белая рубашка")
        self.assertEqual(data["offers"]["price"], "150000")
        self.assertEqual(data["offers"]["priceCurrency"], "UZS")
        self.assertContains(r, 'property="og:type" content="product"')

    def test_jsonld_escapes_script_breakers(self):
        Product.objects.filter(pk=self.prod.pk).update(description="x</script><script>alert(1)</script>")
        html = self.client.get(f"/uz/product/{self.prod.slug}/").content.decode()
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        self.assertNotIn("<", m.group(1))

    def test_private_pages_are_noindex(self):
        for url in ["/uz/cart/"]:
            self.assertContains(self.client.get(url), 'name="robots" content="noindex,nofollow"')
        self.assertContains(self.client.get("/uz/", {"q": "x"}), 'content="noindex,follow"')

    def test_sitemap_lists_products_in_both_languages(self):
        r = self.client.get("/sitemap.xml")
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertIn(f"/uz/product/{self.prod.slug}/", body)
        self.assertIn(f"/ru/product/{self.prod.slug}/", body)
        Product.objects.filter(pk=self.prod.pk).update(is_active=False)
        self.assertNotIn("/product/oq-koylak/", self.client.get("/sitemap.xml").content.decode())

    def test_robots_txt(self):
        r = self.client.get("/robots.txt")
        self.assertEqual(r["Content-Type"].split(";")[0], "text/plain")
        self.assertContains(r, "Disallow: /admin/")
        self.assertContains(r, "Sitemap: http://testserver/sitemap.xml")


class GalleryTests(TestCase):
    def test_images_property_and_gallery_rendering(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            _, prod = make_shop()
            prod.image = SimpleUploadedFile("main.png", PNG, content_type="image/png")
            prod.save()
            ProductImage.objects.create(
                product=prod, position=2, image=SimpleUploadedFile("b.png", PNG, content_type="image/png")
            )
            ProductImage.objects.create(
                product=prod, position=1, image=SimpleUploadedFile("a.png", PNG, content_type="image/png")
            )
            prod.refresh_from_db()
            names = [i.name for i in prod.images]
            self.assertEqual(len(names), 3)
            self.assertIn("gallery/a", names[1])  # tartib: position bo'yicha
            r = self.client.get(f"/uz/product/{prod.slug}/")
            self.assertContains(r, "data-gallery-thumb", count=3)
            self.assertContains(r, "gallery.js")

    def test_single_image_has_no_thumbs(self):
        _, prod = make_shop()
        r = self.client.get(f"/uz/product/{prod.slug}/")
        self.assertNotContains(r, "data-gallery-thumb")


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat, cls.prod = make_shop()
        cls.order = Order.objects.create(full_name="Ali", phone="+998901234567", address="x", total=150000)
        cls.admin = get_user_model().objects.create_superuser("boss", "b@x.uz", "pass12345")

    def setUp(self):
        self.client.force_login(self.admin)

    def test_all_admin_pages_load(self):
        for url in [
            "/admin/shop/category/", "/admin/shop/product/", "/admin/shop/order/",
            "/admin/shop/product/add/", f"/admin/shop/product/{self.prod.pk}/change/",
            f"/admin/shop/order/{self.order.pk}/change/", "/admin/shop/category/add/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_orders_cannot_be_added_in_admin(self):
        self.assertEqual(self.client.get("/admin/shop/order/add/").status_code, 403)

    def test_bulk_status_action(self):
        r = self.client.post(
            "/admin/shop/order/",
            {"action": "mark_confirmed", "_selected_action": [self.order.pk]},
            follow=True,
        )
        self.assertEqual(r.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "confirmed")

    def test_product_list_shows_editable_price(self):
        self.assertContains(self.client.get("/admin/shop/product/"), 'name="form-0-price"')


class ProductColorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Ko'ylaklar", slug="koylaklar")
        cls.p = Product.objects.create(
            category=cat, name="Rangli ko'ylak", slug="rangli-koylak", price=100000,
            sizes="S,M", colors="Qora, Oq, Ko'k",
        )
        cls.plain = Product.objects.create(
            category=cat, name="Rangsiz ko'ylak", slug="rangsiz-koylak", price=90000, sizes="S,M",
        )

    def test_product_page_shows_color_choices(self):
        r = self.client.get(reverse("shop:product", args=[self.p.slug]))
        self.assertContains(r, 'name="color"', count=3)
        r = self.client.get(reverse("shop:product", args=[self.plain.slug]))
        self.assertNotContains(r, 'name="color"')

    def test_same_size_different_color_are_separate_lines(self):
        url = reverse("shop:cart_add", args=[self.p.id])
        self.client.post(url, {"size": "M", "color": "Qora"})
        self.client.post(url, {"size": "M", "color": "Oq"})
        self.client.post(url, {"size": "M", "color": "Oq"})
        items = self.client.get(reverse("shop:cart")).context["items"]
        self.assertEqual(sorted((i["color"], i["quantity"]) for i in items), [("Oq", 2), ("Qora", 1)])

    def test_invalid_color_falls_back_and_plain_product_has_no_color(self):
        self.client.post(reverse("shop:cart_add", args=[self.p.id]), {"size": "S", "color": "Yo'q"})
        self.client.post(reverse("shop:cart_add", args=[self.plain.id]), {"size": "S", "color": "Qora"})
        colors = {i["product"].slug: i["color"] for i in self.client.get(reverse("shop:cart")).context["items"]}
        self.assertEqual(colors, {"rangli-koylak": "Qora", "rangsiz-koylak": ""})

    @patch("shop.views.notify_order")
    def test_color_saved_in_order_and_telegram_text(self, notify):
        self.client.post(reverse("shop:cart_add", args=[self.p.id]), {"size": "M", "color": "Ko'k"})
        self.client.post(
            reverse("shop:checkout"),
            {"full_name": "Ali", "phone": "+998901234567", "address": "Toshkent"},
        )
        order = Order.objects.get()
        self.assertEqual(order.items.get().color, "Ko'k")
        from shop.telegram import format_order
        self.assertIn("(M, Ko'k)", format_order(order))

    def test_cart_quantity_update_and_remove_work_with_color_keys(self):
        self.client.post(reverse("shop:cart_add", args=[self.p.id]), {"size": "M", "color": "Qora"})
        key = self.client.get(reverse("shop:cart")).context["items"][0]["key"]
        self.client.post(reverse("shop:cart_update", args=[key]), {"quantity": 4})
        self.assertEqual(self.client.get(reverse("shop:cart")).context["items"][0]["quantity"], 4)
        self.client.post(reverse("shop:cart_remove", args=[key]))
        self.assertEqual(self.client.get(reverse("shop:cart")).context["items"], [])

    def test_colon_or_slash_in_colors_is_rejected(self):
        from django.core.exceptions import ValidationError
        self.p.colors = "Qora/Oq"
        with self.assertRaises(ValidationError):
            self.p.full_clean()

    def test_russian_page_translates_known_color_names(self):
        r = self.client.get("/ru/product/%s/" % self.p.slug)
        self.assertContains(r, "Чёрный")


class SearchCategoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Category.objects.create(name="Ko'ylaklar", name_ru="Рубашки", slug="koylaklar")
        cls.b = Category.objects.create(name="Shimlar", name_ru="Брюки", slug="shimlar")
        Category.objects.create(name="Bo'sh kategoriya", slug="bosh")  # mahsulotsiz ham ko'rinadi
        Product.objects.create(category=cls.a, name="Oq ko'ylak", slug="oq", price=1000)
        Product.objects.create(category=cls.b, name="Qora shim", slug="qora-shim", price=2000)

    def test_search_box_lists_all_categories_on_every_page(self):
        for url in (reverse("shop:home"), reverse("shop:cart"), reverse("shop:product", args=["oq"])):
            r = self.client.get(url)
            self.assertContains(r, 'name="cat"')
            for slug in ("koylaklar", "shimlar", "bosh"):
                self.assertContains(r, f'value="{slug}"')

    def test_selected_category_and_text_search_work_together(self):
        r = self.client.get(reverse("shop:home"), {"cat": "shimlar", "q": "qora"})
        self.assertEqual([p.slug for p in r.context["products"]], ["qora-shim"])
        r = self.client.get(reverse("shop:home"), {"cat": "koylaklar", "q": "qora"})
        self.assertEqual(list(r.context["products"]), [])
        r = self.client.get(reverse("shop:home"), {"cat": "shimlar"})
        self.assertContains(r, 'value="shimlar" selected')

    def test_russian_category_names_in_search_box(self):
        self.assertContains(self.client.get("/ru/"), "Рубашки")

    def test_home_category_chips_show_active_product_counts(self):
        Product.objects.create(category=self.a, name="Yashirin ko'ylak", slug="yashirin-k", price=5, is_active=False)
        r = self.client.get(reverse("shop:home"))
        counts = {c.slug: c.n for c in r.context["categories"]}
        self.assertEqual(counts, {"koylaklar": 1, "shimlar": 1, "bosh": 0})
        self.assertEqual(r.context["total_count"], 2)

    def test_dropdown_script_is_loaded_and_native_select_kept_as_fallback(self):
        r = self.client.get(reverse("shop:home"))
        self.assertContains(r, "shop/dropdown.js")
        self.assertContains(r, '<select name="cat"')


class SuggestAndSearchButtonTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Category.objects.create(name="Shimlar", name_ru="Брюки", slug="shimlar")
        cls.b = Category.objects.create(name="Ko'ylaklar", name_ru="Рубашки", slug="koylaklar")
        Product.objects.create(category=cls.a, name="Qora chinos shim", slug="chinos", price=259000)
        Product.objects.create(category=cls.a, name="Shim jinsi", name_ru="Джинсы", slug="jinsi", price=289000)
        Product.objects.create(category=cls.b, name="Oq ko'ylak", name_ru="Белая рубашка", slug="oq", price=189000)
        Product.objects.create(category=cls.a, name="Yashirin shim", slug="yashirin", price=1, is_active=False)

    def test_search_form_has_submit_button_and_suggest_url(self):
        r = self.client.get(reverse("shop:home"))
        self.assertContains(r, 'class="search-btn"')
        self.assertContains(r, 'type="submit" class="search-btn"')
        self.assertContains(r, "data-suggest-url=")
        self.assertContains(r, "shop/suggest.js")

    def test_suggest_returns_matching_categories_and_active_products_prefix_first(self):
        data = self.client.get(reverse("shop:suggest"), {"q": "shim"}).json()
        self.assertEqual([c["title"] for c in data["categories"]], ["Shimlar"])
        self.assertTrue(data["categories"][0]["url"].endswith("?cat=shimlar"))
        titles = [p["title"] for p in data["products"]]
        self.assertEqual(titles, ["Shim jinsi", "Qora chinos shim"])  # "shim" bilan boshlanadigani birinchi
        self.assertNotIn("Yashirin shim", titles)
        self.assertEqual(data["products"][0]["price"], "289 000 so'm")

    def test_suggest_empty_query_and_no_match(self):
        self.assertEqual(self.client.get(reverse("shop:suggest")).json(), {"categories": [], "products": []})
        data = self.client.get(reverse("shop:suggest"), {"q": "zzzz"}).json()
        self.assertEqual(data, {"categories": [], "products": []})

    def test_suggest_respects_selected_category(self):
        data = self.client.get(reverse("shop:suggest"), {"q": "o", "cat": "koylaklar"}).json()
        self.assertEqual([p["title"] for p in data["products"]], ["Oq ko'ylak"])

    def test_suggest_russian_is_case_insensitive(self):
        data = self.client.get("/ru/suggest/", {"q": "РУБАШ"}).json()
        self.assertEqual([c["title"] for c in data["categories"]], ["Рубашки"])
        self.assertEqual([p["title"] for p in data["products"]], ["Белая рубашка"])
        data = self.client.get("/ru/suggest/", {"q": "джинс"}).json()
        self.assertEqual([p["title"] for p in data["products"]], ["Джинсы"])


class AdminCategoryTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        get_user_model().objects.create_superuser("boss", "b@b.uz", "pw12345!")
        self.client.login(username="boss", password="pw12345!")

    def test_category_can_be_created_in_admin_and_appears_in_search(self):
        r = self.client.get("/admin/shop/category/add/")
        self.assertEqual(r.status_code, 200)
        r = self.client.post(
            "/admin/shop/category/add/",
            {"name": "Poyabzal", "name_ru": "Обувь", "slug": "poyabzal"},
        )
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Category.objects.filter(slug="poyabzal").exists())
        self.assertContains(self.client.get(reverse("shop:home")), 'value="poyabzal"')

    def test_product_form_has_add_category_shortcut(self):
        r = self.client.get("/admin/shop/product/add/")
        self.assertContains(r, "add_id_category")  # Kategoriya yonidagi "+" belgisi


class TelegramOrderMessageTests(TestCase):
    def _order(self, address="Toshkent sh., Chilonzor 7, 12-uy"):
        from .models import OrderItem

        order = Order.objects.create(full_name="Ali Valiyev", phone="+998901234567", address=address,
                                     comment="Kechqurun", total=300000)
        OrderItem.objects.create(order=order, name="Ko'ylak", size="M", color="Oq", price=150000, quantity=2)
        return order

    def test_message_contains_address_phone_map_link_and_time(self):
        from .telegram import format_order

        text = format_order(self._order())
        self.assertIn("📍 Manzil: Toshkent sh., Chilonzor 7, 12-uy", text)
        self.assertIn("📞 +998901234567", text)
        self.assertIn("https://www.google.com/maps/search/?api=1&query=Toshkent%20sh.%2C%20Chilonzor%207%2C%2012-uy", text)
        self.assertRegex(text, r"🕒 \d{2}\.\d{2}\.\d{4} \d{2}:\d{2}")
        self.assertIn("Ko'ylak (M, Oq) × 2", text)

    def test_notify_posts_message_with_address_to_telegram(self):
        from .telegram import notify_order

        with self.settings(TELEGRAM_BOT_TOKEN="123:abc", TELEGRAM_CHAT_ID="555"):
            with patch("shop.telegram.requests.post") as post:
                post.return_value.raise_for_status.return_value = None
                self.assertTrue(notify_order(self._order()))
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.telegram.org/bot123:abc/sendMessage")
        self.assertEqual(kwargs["json"]["chat_id"], "555")
        self.assertIn("Chilonzor 7", kwargs["json"]["text"])

    def test_very_long_comment_is_truncated_to_telegram_limit(self):
        from .telegram import format_order

        order = self._order()
        order.address = "x" * 5000
        self.assertLessEqual(len(format_order(order)), 4000)

    @patch("shop.telegram.requests.post")
    def test_full_checkout_sends_address_to_bot(self, post):
        post.return_value.raise_for_status.return_value = None
        cat = Category.objects.create(name="K", slug="k")
        prod = Product.objects.create(category=cat, name="Oq ko'ylak", slug="oq-k", price=1000, sizes="M")
        self.client.post(reverse("shop:cart_add", args=[prod.id]), {"size": "M"})
        with self.settings(TELEGRAM_BOT_TOKEN="1:t", TELEGRAM_CHAT_ID="9"):
            self.client.post(
                reverse("shop:checkout"),
                {"full_name": "Ali", "phone": "+998901234567", "address": "Samarqand, Registon 1"},
            )
        self.assertEqual(post.call_count, 1)
        self.assertIn("Samarqand, Registon 1", post.call_args.kwargs["json"]["text"])
