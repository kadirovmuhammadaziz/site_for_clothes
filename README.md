# ATELIER — kiyim do'koni (Django)

Katalog, savat, buyurtma berish va buyurtmalarni Telegram botga yuborish.

## Ishga tushirish

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # demo mahsulotlar (ixtiyoriy)
python manage.py createsuperuser    # /admin/ uchun
python manage.py runserver
```

## Telegram'ga buyurtma yuborish

Token kodga yozilmaydi, muhit o'zgaruvchilari orqali beriladi:

```bash
export TELEGRAM_BOT_TOKEN="<BotFather bergan token>"
export TELEGRAM_CHAT_ID="<buyurtmalar keladigan chat id>"
```

Telegram ishlamasa ham buyurtma saqlanadi (admin panelda ko'rinadi).

## Production uchun muhit o'zgaruvchilari

| O'zgaruvchi | Izoh |
|---|---|
| `DJANGO_SECRET_KEY` | maxfiy kalit (majburiy) |
| `DJANGO_DEBUG` | production'da `0` |
| `DJANGO_ALLOWED_HOSTS` | vergul bilan, masalan `mysite.onrender.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | masalan `https://mysite.onrender.com` |

Statik fayllar: `python manage.py collectstatic --noinput`, ishga tushirish: `gunicorn config.wsgi`.

## Testlar

```bash
python manage.py test
```
