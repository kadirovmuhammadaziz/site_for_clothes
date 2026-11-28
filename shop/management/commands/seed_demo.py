from django.core.management.base import BaseCommand
from django.utils.text import slugify

from shop.models import Category, Product

# kategoriya (uz, ru): [(nomi uz, nomi ru, narx, o'lchamlar, tavsif uz, tavsif ru)]
DEMO = {
    ("Ko'ylaklar", "Рубашки"): [
        ("Oq klassik ko'ylak", "Белая классическая рубашка", 189000, "S,M,L,XL",
         "Sof paxtadan, klassik kesim.", "Из чистого хлопка, классический крой."),
        ("Ko'k chiziqli ko'ylak", "Синяя рубашка в полоску", 219000, "S,M,L,XL",
         "Yengil mato, yoz uchun.", "Лёгкая ткань, для лета."),
    ],
    ("Shimlar", "Брюки"): [
        ("Qora chinos shim", "Чёрные брюки чинос", 259000, "30,32,34,36",
         "Har kuni kiyishga qulay.", "Удобны для ежедневной носки."),
        ("Jinsi shim (slim)", "Джинсы (slim)", 289000, "30,32,34,36",
         "Elastik denim.", "Эластичный деним."),
    ],
    ("Ustki kiyim", "Верхняя одежда"): [
        ("Bej palto", "Бежевое пальто", 749000, "S,M,L",
         "Sovuq mavsum uchun issiq palto.", "Тёплое пальто для холодного сезона."),
        ("Qora kurtka", "Чёрная куртка", 549000, "S,M,L,XL",
         "Shamol o'tkazmaydi.", "Не продувается ветром."),
    ],
}


class Command(BaseCommand):
    help = "Demo kategoriya va mahsulotlarni (uz + ru) qo'shadi. Takroran ishlatsa ham xavfsiz."

    def handle(self, *args, **options):
        created = 0
        for (cat_uz, cat_ru), items in DEMO.items():
            cat, _ = Category.objects.get_or_create(
                slug=slugify(cat_uz), defaults={"name": cat_uz, "name_ru": cat_ru}
            )
            if not cat.name_ru:
                cat.name_ru = cat_ru
                cat.save(update_fields=["name_ru"])
            for name, name_ru, price, sizes, desc, desc_ru in items:
                product, was_created = Product.objects.get_or_create(
                    slug=slugify(name),
                    defaults={
                        "category": cat, "name": name, "name_ru": name_ru, "price": price,
                        "sizes": sizes, "description": desc, "description_ru": desc_ru,
                    },
                )
                created += was_created
                if not product.name_ru:  # avval qo'shilgan demo mahsulotlarga ham ruscha beramiz
                    product.name_ru, product.description_ru = name_ru, desc_ru
                    product.save(update_fields=["name_ru", "description_ru"])
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {created} ta yangi mahsulot qo'shildi."))
