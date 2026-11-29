"""Yangi buyurtmani Telegram botga yuborish."""

import logging
from urllib.parse import quote

import requests
from django.conf import settings
from django.utils import timezone

log = logging.getLogger(__name__)


def format_order(order):
    lines = [f"🛍 Yangi buyurtma #{order.pk}"]
    if order.created:
        lines.append(f"🕒 {timezone.localtime(order.created):%d.%m.%Y %H:%M}")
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
    lines.append(f"💰 Jami: {order.total:,} so'm")
    text = "\n".join(lines)
    return text if len(text) <= 4000 else text[:3990] + "…"  # Telegram chegarasi: 4096 belgi


def notify_order(order):
    """Xabar yuborilsa True. Xato bo'lsa buyurtma baribir saqlanadi."""
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        log.warning("Telegram sozlanmagan (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID).")
        return False
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": format_order(order)},
            timeout=10,
        )
        resp.raise_for_status()
        return True
    except requests.RequestException:
        log.exception("Telegramga yuborib bo'lmadi (buyurtma #%s)", order.pk)
        return False
