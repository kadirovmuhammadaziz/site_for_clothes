"""Yangi buyurtmani Telegram botga yuborish."""

import logging

import requests
from django.conf import settings

log = logging.getLogger(__name__)


def format_order(order):
    lines = [f"🛍 Yangi buyurtma #{order.pk}", ""]
    lines.append(f"👤 {order.full_name}")
    lines.append(f"📞 {order.phone}")
    lines.append(f"📍 {order.address}")
    if order.comment:
        lines.append(f"💬 {order.comment}")
    lines.append("")
    for item in order.items.all():
        parts = [p for p in (item.size, item.color) if p]
        size = f" ({', '.join(parts)})" if parts else ""
        lines.append(f"• {item.name}{size} × {item.quantity} = {item.subtotal:,} so'm")
    lines.append("")
    lines.append(f"💰 Jami: {order.total:,} so'm")
    return "\n".join(lines)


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
