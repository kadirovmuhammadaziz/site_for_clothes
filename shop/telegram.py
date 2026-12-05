"""Telegram bot: yangi buyurtmani yuborish va xabar ostidagi tugmalar orqali holatni o'zgartirish."""

import logging
from urllib.parse import quote

import requests
from django.conf import settings
from django.utils import timezone

from .models import Order

log = logging.getLogger(__name__)

STATUS_LABELS = {
    "new": "🆕 Yangi",
    "confirmed": "✅ Tasdiqlangan",
    "delivered": "🚚 Yetkazilgan",
    "cancelled": "❌ Bekor qilingan",
}
# Tugma matnlari (joriy holatning tugmasi ko'rsatilmaydi)
BUTTON_LABELS = {
    "confirmed": "✅ Tasdiqlash",
    "delivered": "🚚 Yetkazildi",
    "cancelled": "❌ Bekor qilish",
    "new": "↩️ Yangi",
}
CALLBACK_PREFIX = "order"


def api_call(method, payload):
    """Telegram Bot API. Muvaffaqiyatda javob (dict), xatoda None.

    Xato matniga so'rov manzili (ichida bot tokeni bor) tushib qolmasligi uchun
    loglarga faqat xato turi va status yoziladi.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        return None
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/{method}", json=payload, timeout=10
        )
        resp.raise_for_status()
        return resp.json()
    except (requests.RequestException, ValueError) as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        log.error("Telegram %s bajarilmadi: %s (status=%s)", method, type(exc).__name__, status)
        return None


def status_keyboard(order):
    buttons = [
        {"text": text, "callback_data": f"{CALLBACK_PREFIX}:{order.pk}:{status}"}
        for status, text in BUTTON_LABELS.items()
        if status != order.status
    ]
    return {"inline_keyboard": [buttons[:2], buttons[2:]] if len(buttons) > 2 else [buttons]}


def format_order(order):
    lines = [f"🛍 Yangi buyurtma #{order.pk}"]
    if order.created:
        lines.append(f"🕒 {timezone.localtime(order.created):%d.%m.%Y %H:%M}")
    lines.append(f"📌 Holati: {STATUS_LABELS.get(order.status, order.status)}")
    lines.append("")
    lines.append(f"👤 {order.full_name}")
    lines.append(f"📞 {order.phone}")
    lines.append(f"📍 Manzil: {order.address}")
    # Telegram bu havolani bosiladigan qiladi: xaritada manzilni ochadi
    lines.append(f"🗺 https://www.google.com/maps/search/?api=1&query={quote(order.address)}")
    if order.comment:
        lines.append(f"💬 {order.comment}")
    lines.append("")
    for item in order.items.all():
        parts = [p for p in (item.size, item.color) if p]
        size = f" ({', '.join(parts)})" if parts else ""
        lines.append(f"• {item.name}{size} × {item.quantity} = {item.subtotal:,} so'm")
    lines.append("")
    if order.discount:
        lines.append(f"🏷 Promokod {order.promo_code}: −{order.discount:,} so'm")
    lines.append(f"💰 Jami: {order.total:,} so'm")
    text = "\n".join(lines)
    return text if len(text) <= 4000 else text[:3990] + "…"  # Telegram chegarasi: 4096 belgi


def notify_order(order):
    """Xabar yuborilsa True. Xato bo'lsa buyurtma baribir saqlanadi."""
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        log.warning("Telegram sozlanmagan (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID).")
        return False
    payload = {"chat_id": settings.TELEGRAM_CHAT_ID, "text": format_order(order)}
    if settings.TELEGRAM_WEBHOOK_SECRET:
        # Tugmalar faqat webhook sozlangan bo'lsa ishlaydi, aks holda ularni ko'rsatmaymiz
        payload["reply_markup"] = status_keyboard(order)
    return api_call("sendMessage", payload) is not None


def handle_callback(callback):
    """Inline tugma bosilganda: buyurtma holatini o'zgartirib, xabarni yangilaydi."""
    callback_id = callback.get("id")
    message = callback.get("message") or {}
    chat_id = str((message.get("chat") or {}).get("id", ""))
    user_id = str((callback.get("from") or {}).get("id", ""))

    def answer(text="", alert=False):
        api_call(
            "answerCallbackQuery",
            {"callback_query_id": callback_id, "text": text, "show_alert": alert},
        )

    # Faqat buyurtmalar keladigan chatdan (va ruxsat berilgan foydalanuvchilardan)
    if not settings.TELEGRAM_CHAT_ID or chat_id != str(settings.TELEGRAM_CHAT_ID):
        return
    if settings.TELEGRAM_ADMIN_IDS and user_id not in settings.TELEGRAM_ADMIN_IDS:
        answer("Ruxsat yo'q", alert=True)
        return

    parts = str(callback.get("data", "")).split(":")
    if (
        len(parts) != 3
        or parts[0] != CALLBACK_PREFIX
        or not parts[1].isdigit()
        or parts[2] not in STATUS_LABELS
    ):
        answer()
        return
    order = Order.objects.filter(pk=int(parts[1])).first()
    if order is None:
        answer("Buyurtma topilmadi", alert=True)
        return

    if order.status != parts[2]:
        order.status = parts[2]
        order.save(update_fields=["status"])
    answer(f"#{order.pk}: {STATUS_LABELS[order.status]}")
    api_call(
        "editMessageText",
        {
            "chat_id": chat_id,
            "message_id": message.get("message_id"),
            "text": format_order(order),
            "reply_markup": status_keyboard(order),
        },
    )
