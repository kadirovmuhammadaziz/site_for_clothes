from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import get_language

from .colors import describe


def _localized(obj, field):
    """Ruscha tilda ruscha matn (bo'sh bo'lmasa), aks holda o'zbekcha."""
    if get_language() == "ru":
        value = getattr(obj, f"{field}_ru", "")
        if value:
            return value
    return getattr(obj, field)


class Category(models.Model):
    name = models.CharField("Nomi", max_length=80)
    name_ru = models.CharField("Nomi (ruscha)", max_length=80, blank=True)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def title(self):
        return _localized(self, "name")

    def get_absolute_url(self):
        return f"{reverse('shop:home')}?cat={self.slug}"


class Product(models.Model):
    category = models.ForeignKey(
        Category, related_name="products", on_delete=models.CASCADE, verbose_name="Kategoriya"
    )
    name = models.CharField("Nomi", max_length=160)
    name_ru = models.CharField("Nomi (ruscha)", max_length=160, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField("Tavsif", blank=True)
    description_ru = models.TextField("Tavsif (ruscha)", blank=True)
    price = models.PositiveIntegerField("Narxi (so'm)")
    image = models.ImageField("Asosiy rasm", upload_to="products/", blank=True)
    sizes = models.CharField(
        "O'lchamlar (vergul bilan)", max_length=80, default="S,M,L,XL",
        help_text="Masalan: S,M,L,XL",
    )
    colors = models.CharField(
        "Ranglar (vergul bilan)", max_length=120, blank=True,
        help_text="Masalan: Qora, Oq, Ko'k. Bo'sh qolsa, rang tanlanmaydi.",
    )
    is_active = models.BooleanField("Sotuvda", default=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ["-created"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("shop:product", args=[self.slug])

    @property
    def title(self):
        return _localized(self, "name")

    @property
    def text(self):
        return _localized(self, "description")

    @property
    def size_list(self):
        return [s.strip() for s in self.sizes.split(",") if s.strip()]

    @property
    def color_list(self):
        return [c.strip() for c in self.colors.split(",") if c.strip()]

    @property
    def color_options(self):
        lang = get_language()
        return [describe(c, lang) for c in self.color_list]

    def clean(self):
        # ":" va "/" savat kaliti va manzilni buzadi
        for field in ("sizes", "colors"):
            if any(ch in getattr(self, field) for ch in ":/"):
                raise ValidationError({field: 'Bu maydonda ":" va "/" belgilari bo\'lmasligi kerak.'})

    @property
    def images(self):
        """Asosiy rasm + galereya rasmlari (tartib bilan)."""
        result = []
        if self.image:
            result.append(self.image)
        result.extend(g.image for g in self.gallery.all() if g.image)
        return result


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, related_name="gallery", on_delete=models.CASCADE, verbose_name="Mahsulot"
    )
    image = models.ImageField("Rasm", upload_to="products/gallery/")
    position = models.PositiveSmallIntegerField("Tartib", default=0)

    class Meta:
        verbose_name = "Qo'shimcha rasm"
        verbose_name_plural = "Qo'shimcha rasmlar"
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.product.name} — rasm #{self.pk}"


class Order(models.Model):
    STATUS = [
        ("new", "Yangi"),
        ("confirmed", "Tasdiqlangan"),
        ("delivered", "Yetkazilgan"),
        ("cancelled", "Bekor qilingan"),
    ]
    full_name = models.CharField("Ism", max_length=120)
    phone = models.CharField("Telefon", max_length=32)
    address = models.TextField("Manzil")
    comment = models.TextField("Izoh", blank=True)
    status = models.CharField("Holati", max_length=12, choices=STATUS, default="new")
    total = models.PositiveIntegerField("Jami (so'm)", default=0)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ["-created"]

    def __str__(self):
        return f"Buyurtma #{self.pk} — {self.full_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, null=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=160)
    size = models.CharField(max_length=16, blank=True)
    color = models.CharField(max_length=32, blank=True)
    price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(default=1)

    @property
    def subtotal(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.name} x{self.quantity}"
