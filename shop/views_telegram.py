import hmac
import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .telegram import handle_callback


@csrf_exempt
@require_POST
def telegram_webhook(request):
    """Telegram shu manzilga tugma bosilishlarini yuboradi.

    Sir (TELEGRAM_WEBHOOK_SECRET) sozlanmagan yoki sarlavhadagi sir mos kelmasa — rad etiladi,
    shuning uchun begona odam buyurtma holatini o'zgartira olmaydi.
    """
    secret = settings.TELEGRAM_WEBHOOK_SECRET
    given = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not secret or not hmac.compare_digest(given.encode(), secret.encode()):
        return HttpResponse(status=403)
    try:
        update = json.loads(request.body)
    except ValueError:
        return HttpResponse(status=400)
    callback = update.get("callback_query") if isinstance(update, dict) else None
    if isinstance(callback, dict):
        # Xato bo'lsa ham 200 qaytaramiz, aks holda Telegram bir xil so'rovni qayta-qayta yuboradi
        try:
            handle_callback(callback)
        except Exception:  # noqa: BLE001
            import logging

            logging.getLogger(__name__).exception("Telegram callback ishlov berishda xato")
    return JsonResponse({"ok": True})
