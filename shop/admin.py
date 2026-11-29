from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from .models import Category, Order, OrderItem, Product, ProductImage

admin.site.site_header = "ATELIER boshqaruvi"
admin.site.site_title = "ATELIER"
admin.site.index_title = "Do'kon boshqaruvi"


def _thumb(image, height=56):
    if not image:
        return "—"
    return format_html(
        '<img src="{}" style="height:{}px;width:auto;border-radius:4px;object-fit:cover">',
        image.url,
        height,
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "name_ru", "slug", "product_count"]
    prepopulated_fields = {"slug": ("name",)}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_count=Count("products"))

    @admin.display(description="Mahsulotlar soni", ordering="_count")
    def product_count(self, obj):
        return obj._count


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ["image", "preview", "position"]
    readonly_fields = ["preview"]

    @admin.display(description="Ko'rinishi")
    def preview(self, obj):
        return _thumb(obj.image) if obj.pk else "—"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["preview", "name", "category", "price", "is_active", "created"]
    list_display_links = ["preview", "name"]
    list_editable = ["price", "is_active"]  # ro'yxatning o'zida tezkor tahrirlash
    list_filter = ["is_active", "category"]
    search_fields = ["name", "name_ru"]
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ["preview_large"]
    inlines = [ProductImageInline]
    list_per_page = 30
    fieldsets = [
        ("Asosiy", {"fields": ["name", "slug", "category", "price", "sizes", "colors", "is_active"]}),
        ("Rasm", {"fields": ["image", "preview_large"]}),
        ("Tavsif", {"fields": ["description"]}),
        (
            "Ruscha tarjima (ixtiyoriy — bo'sh qolsa o'zbekcha ko'rinadi)",
            {"fields": ["name_ru", "description_ru"], "classes": ["collapse"]},
        ),
    ]

    @admin.display(description="Rasm")
    def preview(self, obj):
        return _thumb(obj.image)

    @admin.display(description="Joriy rasm")
    def preview_large(self, obj):
        return _thumb(obj.image, 160) if obj.pk else "—"


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ["name", "size", "color", "price", "quantity"]
    readonly_fields = ["name", "size", "color", "price", "quantity"]
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "full_name", "phone", "total", "items_count", "status", "created"]
    list_display_links = ["id", "full_name"]
    list_editable = ["status"]  # holatni ro'yxatning o'zida almashtirish
    list_filter = ["status", "created"]
    search_fields = ["full_name", "phone", "id"]
    date_hierarchy = "created"
    readonly_fields = ["full_name", "phone", "address", "comment", "total", "created"]
    fields = ["status", "full_name", "phone", "address", "comment", "total", "created"]
    inlines = [OrderItemInline]
    actions = ["mark_confirmed", "mark_delivered", "mark_cancelled"]

    def has_add_permission(self, request):
        # Buyurtmalar faqat saytdan keladi
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_items=Count("items"))

    @admin.display(description="Mahsulot soni", ordering="_items")
    def items_count(self, obj):
        return obj._items

    @admin.action(description="Tanlanganlarni «Tasdiqlangan» qilish")
    def mark_confirmed(self, request, queryset):
        n = queryset.update(status="confirmed")
        self.message_user(request, f"{n} ta buyurtma tasdiqlandi.")

    @admin.action(description="Tanlanganlarni «Yetkazilgan» qilish")
    def mark_delivered(self, request, queryset):
        n = queryset.update(status="delivered")
        self.message_user(request, f"{n} ta buyurtma yetkazilgan deb belgilandi.")

    @admin.action(description="Tanlanganlarni «Bekor qilingan» qilish")
    def mark_cancelled(self, request, queryset):
        n = queryset.update(status="cancelled")
        self.message_user(request, f"{n} ta buyurtma bekor qilindi.")
