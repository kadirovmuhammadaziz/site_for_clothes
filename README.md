# ATELIER — kiyim do'koni (Django)

Katalog, savat, buyurtma berish, ikki til (uz/ru), SEO va buyurtmalarni Telegram botga yuborish.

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
