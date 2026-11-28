from django.core.management.base import BaseCommand

from shop.models import Category, Product

DEMO = {
    "Ko'ylaklar": [
        ("Oq klassik ko'ylak", 189000, "S,M,L,XL", "Sof paxtadan, klassik kesim."),
        ("Ko'k chiziqli ko'ylak", 219000, "S,M,L,XL", "Yengil mato, yoz uchun."),
    ],
    "Shimlar": [
        ("Qora chinos shim", 259000, "30,32,34,36", "Har kuni kiyishga qulay."),
        ("Jinsi shim (slim)", 289000, "30,32,34,36", "Elastik denim."),
    ],
    "Ustki kiyim": [
        ("Bej palto", 749000, "S,M,L", "Sovuq mavsum uchun issiq palto."),
        ("Qora kurtka", 549000, "S,M,L,XL", "Shamol o'tkazmaydi."),
    ],
}


class Command(BaseCommand):
    help = "Demo kategoriya va mahsulotlarni qo'shadi (takroran ishlatsa ham xavfsiz)."

    def handle(self, *args, **options):
        from django.utils.text import slugify

        created = 0
        for cat_name, items in DEMO.items():
            cat, _ = Category.objects.get_or_create(
                slug=slugify(cat_name), defaults={"name": cat_name}
            )
            for name, price, sizes, desc in items:
                _, was_created = Product.objects.get_or_create(
                    slug=slugify(name),
                    defaults={
                        "category": cat, "name": name, "price": price,
                        "sizes": sizes, "description": desc,
                    },
                )
                created += was_created
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {created} ta yangi mahsulot qo'shildi."))
