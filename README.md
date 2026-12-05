# ATELIER — kiyim do'koni (Django)

Katalog, savat, buyurtma berish, ikki til (uz/ru), SEO, buyurtmalarni Telegram botga yuborish (holatni tugmalar bilan o'zgartirish), promokodlar, sevimlilar va o'lchamlar jadvali.

## Ishga tushirish

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # demo mahsulotlar (ixtiyoriy)
python manage.py createsuperuser    # /admin/ uchun
python manage.py runserver
```

## Mahsulotlarni qo'shish (admin panel)

`/admin/` → **Kategoriyalar** (avval) → **Mahsulotlar**.

- Asosiy rasm + **qo'shimcha rasmlar** (galereya) shu yerda yuklanadi.
- Narx va "Sotuvda" belgisini mahsulotlar ro'yxatining o'zida o'zgartirsa bo'ladi.
- "Ruscha tarjima" bo'limi ixtiyoriy: bo'sh qolsa, ruscha sahifada o'zbekcha matn ko'rinadi.
- Buyurtmalar faqat saytdan keladi; holatini ro'yxatda yoki "Action" orqali bir nechtasini birdan o'zgartirish mumkin.

## Promokodlar

`/admin/` → **Promokodlar**. Turi: foiz (1–100) yoki aniq summa (so'm). Ixtiyoriy: minimal buyurtma summasi,
necha marta ishlatilishi, amal qilish muddati. Mijoz promokodni savat sahifasida kiritadi; kod katta-kichik
harfga befarq. Har bir buyurtmada promokod va chegirma saqlanadi, Telegram xabarida ham ko'rinadi.
Promokod tekshiruvdan o'tmay qolsa (muddat tugadi, limit to'ldi), buyurtma jimgina qimmat narxda yaratilmaydi:
mijozga yangi summa ko'rsatiladi.

## Sevimlilar

Yurakcha tugmasi kartochkada va mahsulot sahifasida. Akkaunt kerak emas, brauzer sessiyasida saqlanadi
(`/favorites/` sahifasi). JavaScript o'chiq bo'lsa ham ishlaydi.

## O'lchamlar jadvali

Mahsulot sahifasida (faqat harfli o'lchamlar: XS–XXL). Raqamlar umumiy; o'z brendingizga moslab
`shop/sizes.py` faylida o'zgartiring.

## Tillar (uz / ru)

Manzillar: `/uz/...` va `/ru/...`. Sayt matnlari `locale/ru/LC_MESSAGES/django.po` faylida.
Tarjimani o'zgartirgach `.mo` ni qayta yig'ing (gettext bo'lmasa ham ishlaydi):

```bash
python -c "import polib; polib.pofile('locale/ru/LC_MESSAGES/django.po').save_as_mofile('locale/ru/LC_MESSAGES/django.mo')"
```

(`pip install polib`; gettext o'rnatilgan bo'lsa `python manage.py compilemessages` ham bo'ladi.)

## SEO

`/sitemap.xml` (ikkala til, faqat sotuvdagi mahsulotlar), `/robots.txt`, har sahifada canonical + hreflang +
Open Graph, mahsulot sahifasida Google uchun narx va rasm bilan strukturali ma'lumot.
Savat, buyurtma va "Rahmat" sahifalari qidiruvdan yopilgan.

## Telegram'ga buyurtma yuborish

Token kodga yozilmaydi, muhit o'zgaruvchilari orqali beriladi:

```bash
export TELEGRAM_BOT_TOKEN="<BotFather bergan token>"
export TELEGRAM_CHAT_ID="<buyurtmalar keladigan chat id>"
```

Telegram ishlamasa ham buyurtma saqlanadi (admin panelda ko'rinadi).

Botga har bir buyurtma bilan birga mijozning ismi, telefoni, **manzili** (va xaritada ochadigan havola),
izohi, mahsulotlar (o'lcham va rang bilan) hamda jami summa yuboriladi.

`TELEGRAM_CHAT_ID` ni topish: botga biror xabar yozing (yoki `/start` bosing), so'ng brauzerda
`https://api.telegram.org/bot<TOKEN>/getUpdates` ni oching: javobdagi `"chat":{"id": ...}` shu raqam.
Guruhga yuborish uchun botni guruhga qo'shing; guruh id si `-` bilan boshlanadi.

### Buyurtma xabari ostidagi tugmalar (Tasdiqlash / Yetkazildi / Bekor qilish)

Tugmalar Telegram'dan sayt manziliga (webhook) keladi, shuning uchun sayt **https** orqali internetda
ochiq bo'lishi kerak (localhost'da ishlamaydi). Qo'shimcha muhit o'zgaruvchilari:

```bash
export TELEGRAM_WEBHOOK_SECRET="<tasodifiy qator: harf, raqam, _ va - dan, masalan 32 belgi>"
export TELEGRAM_ADMIN_IDS="123456789,987654321"   # ixtiyoriy: tugmani faqat shu Telegram id'lar bosa oladi
```

Sayt joylangach, bir marta webhook'ni ulang:

```bash
python manage.py set_telegram_webhook https://mysite.onrender.com
python manage.py set_telegram_webhook --delete    # o'chirish
```

Sir sozlanmagan bo'lsa tugmalar ko'rsatilmaydi va webhook manzili hamma so'rovni rad etadi (403).
`TELEGRAM_ADMIN_IDS` bo'sh bo'lsa, buyurtmalar kelayotgan chatdagi istalgan kishi tugmani bosa oladi.
O'z Telegram id'ingizni botga `/start` yozib, `getUpdates` javobidagi `"from":{"id": ...}` dan topasiz.

## Production uchun muhit o'zgaruvchilari

| O'zgaruvchi | Izoh |
|---|---|
| `DJANGO_SECRET_KEY` | maxfiy kalit (majburiy) |
| `DJANGO_DEBUG` | production'da `0` |
| `DJANGO_ALLOWED_HOSTS` | vergul bilan, masalan `mysite.onrender.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | masalan `https://mysite.onrender.com` |

Statik fayllar: `python manage.py collectstatic --noinput`, ishga tushirish: `gunicorn config.wsgi`.

> Tekin hostinglarda SQLite fayli va yuklangan rasmlar server qayta ishga tushganda o'chib ketishi mumkin:
> joylashdan oldin PostgreSQL va doimiy rasm saqlash (masalan Cloudinary) ulanishi kerak.

## Testlar

```bash
python manage.py test
```
