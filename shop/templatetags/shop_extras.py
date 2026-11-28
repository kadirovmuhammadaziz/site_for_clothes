import json

from django import template
from django.conf import settings
from django.urls import translate_url
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def lang_url(context, lang_code):
    """Joriy sahifaning boshqa tildagi manzili (so'rov parametrlari bilan)."""
    request = context["request"]
    url = translate_url(request.get_full_path(), lang_code)
    return url


@register.simple_tag(takes_context=True)
def abs_lang_url(context, lang_code):
    """hreflang uchun to'liq manzil. Faqat kategoriya filtri saqlanadi."""
    request = context["request"]
    url = translate_url(request.path, lang_code)
    cat = request.GET.get("cat")
    if cat:
        url += f"?cat={cat}"
    return request.build_absolute_uri(url)


@register.simple_tag(takes_context=True)
def canonical_url(context):
    request = context["request"]
    url = request.path
    cat = request.GET.get("cat")
    if cat:
        url += f"?cat={cat}"
    return request.build_absolute_uri(url)


@register.simple_tag(takes_context=True)
def abs_media(context, file_field):
    """Rasmning to'liq manzili (Open Graph / JSON-LD uchun)."""
    return context["request"].build_absolute_uri(file_field.url)


@register.simple_tag(takes_context=True)
def product_jsonld(context, product):
    """Google qidiruvida narx va rasm bilan ko'rinishi uchun strukturali ma'lumot."""
    request = context["request"]
    data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.title,
        "description": product.text or product.title,
        "category": product.category.title,
        "offers": {
            "@type": "Offer",
            "url": request.build_absolute_uri(product.get_absolute_url()),
            "priceCurrency": "UZS",
            "price": str(product.price),
            "availability": "https://schema.org/InStock",
        },
    }
    if product.images:  # bo'sh "image" Google'da ogohlantirish beradi
        data["image"] = [request.build_absolute_uri(i.url) for i in product.images]
    raw = json.dumps(data, ensure_ascii=False)
    # <script> ichida xavfsiz bo'lishi uchun
    raw = raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return mark_safe(f'<script type="application/ld+json">{raw}</script>')


@register.simple_tag
def languages():
    return settings.LANGUAGES
