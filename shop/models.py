from django.db import models
from django.urls import reverse


class Category(models.Model):
    name = models.CharField("Nomi", max_length=80)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category, related_name="products", on_delete=models.CASCADE, verbose_name="Kategoriya"
    )
    name = models.CharField("Nomi", max_length=160)
    slug = models.SlugField(unique=True)
    description = models.TextField("Tavsif", blank=True)
    price = models.PositiveIntegerField("Narxi (so'm)")
    image = models.ImageField("Rasm", upload_to="products/", blank=True)
    sizes = models.CharField(
        "O'lchamlar (vergul bilan)", max_length=80, default="S,M,L,XL",
        help_text="Masalan: S,M,L,XL",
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
    def size_list(self):
        return [s.strip() for s in self.sizes.split(",") if s.strip()]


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
    price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(default=1)

    @property
    def subtotal(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.name} x{self.quantity}"
