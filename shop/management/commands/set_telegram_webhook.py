from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from shop.telegram import api_call


class Command(BaseCommand):
    help = "Telegram webhook'ni sozlaydi (buyurtma xabari ostidagi tugmalar ishlashi uchun)."

    def add_arguments(self, parser):
        parser.add_argument("base_url", nargs="?", help="Sayt manzili, masalan https://mysite.onrender.com")
        parser.add_argument("--delete", action="store_true", help="Webhook'ni o'chirish")

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("TELEGRAM_BOT_TOKEN berilmagan.")
        if options["delete"]:
            result = api_call("deleteWebhook", {})
        else:
            base = (options["base_url"] or "").rstrip("/")
            if not base.startswith("https://"):
                raise CommandError("Telegram faqat https manzilni qabul qiladi, masalan: https://mysite.onrender.com")
            if not settings.TELEGRAM_WEBHOOK_SECRET:
                raise CommandError("TELEGRAM_WEBHOOK_SECRET berilmagan (harf, raqam, _ va - dan iborat tasodifiy qator).")
            result = api_call(
                "setWebhook",
                {
                    "url": base + reverse("telegram_webhook"),
                    "secret_token": settings.TELEGRAM_WEBHOOK_SECRET,
                    "allowed_updates": ["callback_query"],
                },
            )
        if not result or not result.get("ok"):
            raise CommandError("Telegram so'rovni qabul qilmadi. Token va manzilni tekshiring.")
        self.stdout.write(self.style.SUCCESS(result.get("description", "Tayyor")))
