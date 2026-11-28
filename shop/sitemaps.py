from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Category, Product


class HomeSitemap(Sitemap):
    i18n = True
    changefreq = "daily"
    priority = 1.0

    def items(self):
        return ["shop:home"]

    def location(self, item):
        return reverse(item)


class CategorySitemap(Sitemap):
    i18n = True
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Category.objects.filter(products__is_active=True).distinct()


class ProductSitemap(Sitemap):
    i18n = True
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Product.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.created
