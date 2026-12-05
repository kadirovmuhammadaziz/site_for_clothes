from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from shop.sitemaps import CategorySitemap, HomeSitemap, ProductSitemap
from shop.views_seo import robots_txt
from shop.views_telegram import telegram_webhook

sitemaps = {
    "home": HomeSitemap,
    "categories": CategorySitemap,
    "products": ProductSitemap,
}

# Tilga bog'liq bo'lmagan manzillar
urlpatterns = [
    path("admin/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots"),
    path("telegram/webhook/", telegram_webhook, name="telegram_webhook"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# /uz/... va /ru/... — har tilning o'z manzili (SEO uchun ham to'g'ri)
urlpatterns += i18n_patterns(
    path("", include("shop.urls")),
    prefix_default_language=True,
)
