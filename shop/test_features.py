"""2-bosqich: promokod, sevimlilar, o'lchamlar jadvali va Telegram tugmalari."""

import json
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation

from .models import Category, Order, OrderItem, Product, PromoCode
from .sizes import size_rows
from .tests import make_shop, order_data

TG = {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "555", "TELEGRAM_WEBHOOK_SECRET": "s3cret_-X"}


class UzTestCase(TestCase):
    """Boshqa testlardagi /ru/ so'rovlari faol tilni o'zgartirib qo'yadi: har test o'zbekchadan boshlanadi."""

    def setUp(self):
        super().setUp()
        translation.activate("uz")
        self.addCleanup(translation.deactivate)


def add_to_cart(client, product, size="M"):
    client.post(reverse("shop:cart_add", args=[product.id]), {"size": size})


# ---------------------------------------------------------------------------
# Promokod
# ---------------------------------------------------------------------------
class PromoModelTests(UzTestCase):
    def test_code_is_normalized_to_uppercase(self):
        promo = PromoCode.objects.create(code="  yangi10 ", value=10)
        self.assertEqual(promo.code, "YANGI10")

    def test_percent_discount_and_fixed_discount_never_exceed_subtotal(self):
        percent = PromoCode(code="P", kind=PromoCode.PERCENT, value=10)
        self.assertEqual(percent.discount_for(150000), 15000)
        fixed = PromoCode(code="F", kind=PromoCode.FIXED, value=50000)
        self.assertEqual(fixed.discount_for(150000), 50000)
        self.assertEqual(fixed.discount_for(30000), 30000)  # jamidan oshmaydi

    def test_rules_inactive_expired_used_up_and_minimum(self):
        now = timezone.now()
        self.assertFalse(PromoCode(code="A", value=5, is_active=False).applicable(1000)[0])
        self.assertFalse(
            PromoCode(code="B", value=5, valid_until=now - timedelta(minutes=1)).applicable(1000)[0]
        )
        self.assertFalse(PromoCode(code="C", value=5, max_uses=3, used_count=3).applicable(1000)[0])
        ok, reason = PromoCode(code="D", value=5, min_order=200000).applicable(150000)
        self.assertFalse(ok)
        self.assertIn("200 000", reason)
        self.assertTrue(PromoCode(code="E", value=5, max_uses=3, used_count=2).applicable(1000)[0])

    def test_admin_validation_of_value(self):
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            PromoCode(code="X", kind=PromoCode.PERCENT, value=150).clean()
        with self.assertRaises(ValidationError):
            PromoCode(code="X", kind=PromoCode.FIXED, value=0).clean()
        PromoCode(code="X", kind=PromoCode.PERCENT, value=100).clean()


class PromoFlowTests(UzTestCase):
    def setUp(self):
        super().setUp()
        _, self.prod = make_shop()  # 150 000 so'm
        self.promo = PromoCode.objects.create(code="YANGI10", kind=PromoCode.PERCENT, value=10)
        add_to_cart(self.client, self.prod)

    def apply(self, code):
        return self.client.post(reverse("shop:promo_apply"), {"code": code}, follow=True)

    def test_apply_is_case_insensitive_and_shows_discount_in_cart(self):
        r = self.apply("yangi10")
        self.assertEqual(r.context["discount"], 15000)
        self.assertEqual(r.context["subtotal"], 150000)
        self.assertEqual(r.context["total"], 135000)
        self.assertContains(r, "YANGI10")

    def test_unknown_code_shows_error_and_no_discount(self):
        r = self.apply("YOQ")
        self.assertEqual(r.context["discount"], 0)
        self.assertContains(r, "Promokod topilmadi")

    def test_russian_error_is_translated(self):
        r = self.client.post("/ru/cart/promo/", {"code": "YOQ"}, follow=True)
        self.assertContains(r, "Промокод не найден")

    def test_remove_promo(self):
        self.apply("YANGI10")
        r = self.client.post(reverse("shop:promo_remove"), follow=True)
        self.assertEqual(r.context["discount"], 0)
        self.assertEqual(r.context["total"], 150000)

    def test_promo_dropped_when_minimum_no_longer_met(self):
        PromoCode.objects.create(code="BIG", kind=PromoCode.FIXED, value=20000, min_order=300000)
        self.assertContains(self.apply("BIG"), "kamida 300 000")  # savat 150 000 — qo'llanmaydi
        PromoCode.objects.filter(code="YANGI10").update(min_order=100000)
        self.apply("YANGI10")
        # Savat kamayib minimaldan pastga tushsa, chegirma o'z-o'zidan olib tashlanadi
        PromoCode.objects.filter(code="YANGI10").update(min_order=200000)
        r = self.client.get(reverse("shop:cart"))
        self.assertEqual(r.context["discount"], 0)
        self.assertIn("kamida 200 000", r.context["promo_error"])

    def test_too_many_wrong_attempts_are_blocked(self):
        for _ in range(8):
            self.apply("NOTO'G'RI")
        r = self.apply("YANGI10")  # to'g'ri kod ham endi qabul qilinmaydi
        self.assertEqual(r.context["discount"], 0)
        self.assertContains(r, "Juda ko")

    @patch("shop.views.notify_order")
    def test_checkout_saves_discount_and_counts_usage(self, notify):
        self.apply("YANGI10")
        r = self.client.get(reverse("shop:checkout"))
        self.assertEqual(r.context["total"], 135000)
        self.assertContains(r, "YANGI10")
        self.client.post(reverse("shop:checkout"), order_data())
        order = Order.objects.get()
        self.assertEqual((order.promo_code, order.discount, order.total), ("YANGI10", 15000, 135000))
        self.promo.refresh_from_db()
        self.assertEqual(self.promo.used_count, 1)
        # Buyurtmadan keyin savat va promokod tozalanadi
        self.assertEqual(self.client.session.get("promo"), None)

    @patch("shop.views.notify_order")
    def test_promo_used_up_between_cart_and_checkout_blocks_order(self, notify):
        PromoCode.objects.filter(pk=self.promo.pk).update(max_uses=1)
        self.apply("YANGI10")
        PromoCode.objects.filter(pk=self.promo.pk).update(used_count=1)  # boshqa mijoz oldi
        r = self.client.post(reverse("shop:checkout"), order_data(), follow=True)
        self.assertEqual(Order.objects.count(), 0)
        self.assertContains(r, "to&#x27;liq ishlatilgan")
        self.promo.refresh_from_db()
        self.assertEqual(self.promo.used_count, 1)  # oshib ketmadi
        self.assertEqual(r.context["discount"], 0)

    def test_order_without_promo_is_unchanged(self):
        with patch("shop.views.notify_order"):
            self.client.post(reverse("shop:checkout"), order_data())
        order = Order.objects.get()
        self.assertEqual((order.promo_code, order.discount, order.total), ("", 0, 150000))

    def test_telegram_message_shows_promo(self):
        from .telegram import format_order

        order = Order.objects.create(
            full_name="Ali", phone="+998", address="T", total=135000, discount=15000, promo_code="YANGI10"
        )
        text = format_order(order)
        self.assertIn("Promokod YANGI10: −15,000", text)
        self.assertIn("135,000", text)


# ---------------------------------------------------------------------------
# Sevimlilar
# ---------------------------------------------------------------------------
class FavoritesTests(UzTestCase):
    def setUp(self):
        super().setUp()
        self.cat, self.p1 = make_shop()
        self.p2 = Product.objects.create(category=self.cat, name="Qora shim", slug="qora-shim", price=200000)
        self.hidden = Product.objects.create(
            category=self.cat, name="Yashirin", slug="yashirin", price=1, is_active=False
        )

    def toggle(self, product, **extra):
        return self.client.post(reverse("shop:favorite_toggle", args=[product.id]), **extra)

    def test_toggle_via_json_adds_and_removes(self):
        ajax = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
        r = self.toggle(self.p1, **ajax)
        self.assertEqual(r.json(), {"active": True, "count": 1})
        r = self.toggle(self.p2, **ajax)
        self.assertEqual(r.json(), {"active": True, "count": 2})
        r = self.toggle(self.p1, **ajax)
        self.assertEqual(r.json(), {"active": False, "count": 1})

    def test_favorites_page_lists_active_products_newest_first(self):
        self.toggle(self.p1)
        self.toggle(self.p2)
        r = self.client.get(reverse("shop:favorites"))
        self.assertEqual([p.pk for p in r.context["products"]], [self.p2.pk, self.p1.pk])
        # Sotuvdan olingan mahsulot ro'yxatda ko'rinmaydi
        self.p1.is_active = False
        self.p1.save()
        r = self.client.get(reverse("shop:favorites"))
        self.assertEqual([p.pk for p in r.context["products"]], [self.p2.pk])

    def test_inactive_or_missing_product_cannot_be_added(self):
        self.assertEqual(self.toggle(self.hidden).status_code, 404)

    def test_get_is_not_allowed(self):
        r = self.client.get(reverse("shop:favorite_toggle", args=[self.p1.id]))
        self.assertEqual(r.status_code, 405)

    def test_non_js_redirects_back_but_never_to_other_sites(self):
        r = self.toggle(self.p1)  # next yo'q -> mahsulot sahifasi
        self.assertRedirects(r, self.p1.get_absolute_url(), fetch_redirect_response=False)
        url = reverse("shop:favorite_toggle", args=[self.p1.id])
        r = self.client.post(url, {"next": "/uz/?cat=koylaklar"})
        self.assertRedirects(r, "/uz/?cat=koylaklar", fetch_redirect_response=False)
        r = self.client.post(url, {"next": "https://evil.example/phish"})
        self.assertRedirects(r, self.p1.get_absolute_url(), fetch_redirect_response=False)

    def test_header_count_and_pressed_state_on_cards_and_product_page(self):
        self.toggle(self.p1)
        home = self.client.get(reverse("shop:home"))
        self.assertEqual(home.context["fav_count"], 1)
        self.assertContains(home, 'aria-pressed="true"', count=1)
        self.assertContains(home, 'aria-pressed="false"', count=1)
        page = self.client.get(self.p1.get_absolute_url())
        self.assertContains(page, 'aria-pressed="true"')

    def test_corrupted_session_data_is_ignored(self):
        session = self.client.session
        session["favorites"] = ["x", None, 5, 5, {"a": 1}]
        session.save()
        r = self.client.get(reverse("shop:favorites"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["fav_count"], 1)

    def test_empty_page_and_russian(self):
        r = self.client.get("/ru/favorites/")
        self.assertContains(r, "Избранное")
        self.assertContains(r, "Пока нет избранных товаров")

    def test_favorites_page_is_noindex(self):
        r = self.client.get(reverse("shop:favorites"))
        self.assertContains(r, 'name="robots" content="noindex,nofollow"')


# ---------------------------------------------------------------------------
# O'lchamlar jadvali
# ---------------------------------------------------------------------------
class SizeGuideTests(UzTestCase):
    def test_rows_only_for_known_sizes_case_insensitive(self):
        rows = size_rows(["s", "M", "38", "XXL"])
        self.assertEqual([r["size"] for r in rows], ["s", "M", "XXL"])
        self.assertEqual(rows[1]["chest"], "94–102")

    def test_product_page_shows_only_its_sizes(self):
        _, prod = make_shop()  # sizes="S,M"
        r = self.client.get(prod.get_absolute_url())
        self.assertContains(r, 'class="size-guide"')
        self.assertContains(r, '<th scope="row">S</th>')
        self.assertContains(r, '<th scope="row">M</th>')
        self.assertNotContains(r, '<th scope="row">XL</th>')

    def test_no_guide_for_non_letter_sizes_or_no_sizes(self):
        cat = Category.objects.create(name="Poyabzal", slug="poyabzal")
        shoes = Product.objects.create(category=cat, name="Krossovka", slug="kross", price=1, sizes="40,41,42")
        self.assertNotContains(self.client.get(shoes.get_absolute_url()), 'class="size-guide"')

    def test_russian_guide(self):
        _, prod = make_shop()
        r = self.client.get(f"/ru/product/{prod.slug}/")
        self.assertContains(r, "Таблица размеров")
        self.assertContains(r, "Грудь, см")


# ---------------------------------------------------------------------------
# Telegram inline tugmalar
# ---------------------------------------------------------------------------
def make_order(**kw):
    order = Order.objects.create(
        full_name="Ali", phone="+998901234567", address="Toshkent", total=300000, **kw
    )
    OrderItem.objects.create(order=order, name="Ko'ylak", size="M", price=150000, quantity=2)
    return order


def callback(order, status, chat="555", user=777, message_id=42, data=None):
    return {
        "update_id": 1,
        "callback_query": {
            "id": "cb1",
            "from": {"id": user},
            "message": {"message_id": message_id, "chat": {"id": int(chat)}},
            "data": data if data is not None else f"order:{order.pk}:{status}",
        },
    }


@override_settings(**TG)
class TelegramButtonsTests(UzTestCase):
    url = "/telegram/webhook/"

    def post(self, payload, secret="s3cret_-X"):
        headers = {"HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN": secret} if secret is not None else {}
        return self.client.post(self.url, json.dumps(payload), content_type="application/json", **headers)

    def methods(self, post):
        return [c.args[0].rsplit("/", 1)[1] for c in post.call_args_list]

    def test_keyboard_has_other_statuses_and_short_callback_data(self):
        from .telegram import status_keyboard

        order = make_order()
        buttons = [b for row in status_keyboard(order)["inline_keyboard"] for b in row]
        self.assertEqual(
            sorted(b["callback_data"].rsplit(":", 1)[1] for b in buttons), ["cancelled", "confirmed", "delivered"]
        )
        self.assertTrue(all(len(b["callback_data"].encode()) <= 64 for b in buttons))
        order.status = "confirmed"
        buttons = [b for row in status_keyboard(order)["inline_keyboard"] for b in row]
        self.assertEqual(len(buttons), 3)
        self.assertNotIn("confirmed", [b["callback_data"].rsplit(":", 1)[1] for b in buttons])

    def test_new_order_message_has_buttons_only_when_webhook_secret_set(self):
        from .telegram import notify_order

        order = make_order()
        with patch("shop.telegram.requests.post") as post:
            self.assertTrue(notify_order(order))
        self.assertIn("reply_markup", post.call_args.kwargs["json"])
        with self.settings(TELEGRAM_WEBHOOK_SECRET=""), patch("shop.telegram.requests.post") as post:
            self.assertTrue(notify_order(order))
        self.assertNotIn("reply_markup", post.call_args.kwargs["json"])

    def test_pressing_button_changes_status_answers_and_edits_message(self):
        order = make_order()
        with patch("shop.telegram.requests.post") as post:
            r = self.post(callback(order, "confirmed"))
        self.assertEqual(r.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.methods(post), ["answerCallbackQuery", "editMessageText"])
        edit = post.call_args_list[1].kwargs["json"]
        self.assertEqual((edit["chat_id"], edit["message_id"]), ("555", 42))
        self.assertIn("✅ Tasdiqlangan", edit["text"])
        remaining = [b["callback_data"] for row in edit["reply_markup"]["inline_keyboard"] for b in row]
        self.assertNotIn(f"order:{order.pk}:confirmed", remaining)

    def test_can_move_back_to_new(self):
        order = make_order(status="cancelled")
        with patch("shop.telegram.requests.post"):
            self.post(callback(order, "new"))
        order.refresh_from_db()
        self.assertEqual(order.status, "new")

    def test_wrong_or_missing_secret_is_rejected(self):
        order = make_order()
        with patch("shop.telegram.requests.post") as post:
            self.assertEqual(self.post(callback(order, "delivered"), secret="nope").status_code, 403)
            self.assertEqual(self.post(callback(order, "delivered"), secret=None).status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.status, "new")
        post.assert_not_called()

    def test_webhook_is_closed_when_no_secret_configured(self):
        order = make_order()
        with self.settings(TELEGRAM_WEBHOOK_SECRET=""):
            r = self.post(callback(order, "delivered"), secret="")
        self.assertEqual(r.status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.status, "new")

    def test_other_chat_is_ignored(self):
        order = make_order()
        with patch("shop.telegram.requests.post") as post:
            self.post(callback(order, "delivered", chat="999"))
        order.refresh_from_db()
        self.assertEqual(order.status, "new")
        post.assert_not_called()

    def test_admin_ids_restrict_who_can_press(self):
        order = make_order()
        with self.settings(TELEGRAM_ADMIN_IDS=["111"]), patch("shop.telegram.requests.post") as post:
            self.post(callback(order, "delivered", user=777))
            order.refresh_from_db()
            self.assertEqual(order.status, "new")
            self.assertEqual(self.methods(post), ["answerCallbackQuery"])
            self.assertTrue(post.call_args.kwargs["json"]["show_alert"])
            self.post(callback(order, "delivered", user=111))
        order.refresh_from_db()
        self.assertEqual(order.status, "delivered")

    def test_garbage_callback_data_changes_nothing(self):
        order = make_order()
        for data in ["", "order", f"order:{order.pk}", f"order:{order.pk}:hacked", "order:abc:new",
                     f"x:{order.pk}:delivered", f"order:{order.pk}:delivered:extra"]:
            with patch("shop.telegram.requests.post"):
                r = self.post(callback(order, "", data=data))
            self.assertEqual(r.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "new")

    def test_unknown_order_and_non_callback_updates_are_harmless(self):
        order = make_order()
        with patch("shop.telegram.requests.post"):
            self.assertEqual(self.post(callback(order, "delivered", data="order:99999:delivered")).status_code, 200)
            self.assertEqual(self.post({"update_id": 2, "message": {"text": "salom"}}).status_code, 200)
            self.assertEqual(self.post([1, 2, 3]).status_code, 200)

    def test_bad_json_and_get_method(self):
        r = self.client.post(self.url, "{not json", content_type="application/json",
                             HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN="s3cret_-X")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_telegram_outage_does_not_break_webhook_and_status_still_saved(self):
        import requests

        order = make_order()
        with patch("shop.telegram.requests.post", side_effect=requests.ConnectionError("boom")):
            r = self.post(callback(order, "delivered"))
        self.assertEqual(r.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "delivered")


@override_settings(**TG)
class TelegramTokenLeakTests(UzTestCase):
    def test_token_is_never_written_to_logs_on_failure(self):
        import requests

        order = make_order()
        from .telegram import notify_order

        # requests xato matniga odatda butun manzil (tokeni bilan) tushadi
        err = requests.ConnectionError("HTTPSConnectionPool: url: /bot123:abc/sendMessage")
        with patch("shop.telegram.requests.post", side_effect=err):
            with self.assertLogs("shop.telegram", level="ERROR") as logs:
                self.assertFalse(notify_order(order))
        output = "\n".join(logs.output)
        self.assertNotIn("123:abc", output)
        self.assertIn("ConnectionError", output)


@override_settings(**TG)
class SetWebhookCommandTests(UzTestCase):
    def run_cmd(self, *args):
        out = StringIO()
        call_command("set_telegram_webhook", *args, stdout=out)
        return out.getvalue()

    def test_sets_webhook_with_secret_and_only_callback_updates(self):
        with patch("shop.telegram.requests.post") as post:
            post.return_value.json.return_value = {"ok": True, "result": True, "description": "Webhook was set"}
            out = self.run_cmd("https://mysite.onrender.com/")
        payload = post.call_args.kwargs["json"]
        self.assertTrue(post.call_args.args[0].endswith("/setWebhook"))
        self.assertEqual(payload["url"], "https://mysite.onrender.com/telegram/webhook/")
        self.assertEqual(payload["secret_token"], "s3cret_-X")
        self.assertEqual(payload["allowed_updates"], ["callback_query"])
        self.assertIn("Webhook was set", out)
        self.assertNotIn("123:abc", out)

    def test_requires_https_and_secret(self):
        with self.assertRaises(CommandError):
            self.run_cmd("http://mysite.com")
        with self.settings(TELEGRAM_WEBHOOK_SECRET=""), self.assertRaises(CommandError):
            self.run_cmd("https://mysite.com")

    def test_telegram_rejection_is_reported(self):
        with patch("shop.telegram.requests.post") as post:
            post.return_value.json.return_value = {"ok": False}
            with self.assertRaises(CommandError):
                self.run_cmd("https://mysite.com")

    def test_delete_webhook(self):
        with patch("shop.telegram.requests.post") as post:
            post.return_value.json.return_value = {"ok": True, "description": "Webhook was deleted"}
            self.run_cmd("--delete")
        self.assertTrue(post.call_args.args[0].endswith("/deleteWebhook"))


class AdminPromoTests(UzTestCase):
    def test_promo_admin_pages_load_and_order_shows_discount(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_superuser("admin", "a@a.uz", "pw12345!")
        self.client.login(username="admin", password="pw12345!")
        promo = PromoCode.objects.create(code="ADM", kind=PromoCode.FIXED, value=5000, max_uses=2)
        order = make_order(promo_code="ADM", discount=5000)
        for url in (
            reverse("admin:shop_promocode_changelist"),
            reverse("admin:shop_promocode_add"),
            reverse("admin:shop_promocode_change", args=[promo.pk]),
            reverse("admin:shop_order_change", args=[order.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get(reverse("admin:shop_promocode_changelist")), "0 / 2")
