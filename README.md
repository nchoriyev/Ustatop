# Qumqo'rg'on Ustalar

Qumqo'rg'on tumani aholisi va ustalarni bog'lovchi xizmat platformasi.
Telegram Bot orqali ochiladigan Web App (TWA).

## Texnologiyalar

- **Backend:** Django 5.2
- **Bot:** Aiogram 3.x (polling)
- **Frontend:** Django Templates + Tailwind CSS (CDN)
- **Database:** SQLite (dev) / PostgreSQL (prod)

## Loyihani ishga tushirish

```bash
# 1. Paketlarni o'rnatish
pip install -r requirements.txt

# 2. .env faylini sozlash
# TELEGRAM_BOT_TOKEN, WEBAPP_URL, SECRET_KEY

# 3. Migratsiyalar
python manage.py migrate

# 4. Kategoriyalarni yaratish
python manage.py seed_data

# 5. Superuser yaratish
python manage.py createsuperuser

# 6. Django serverni ishga tushirish
python manage.py runserver

# 7. Botni ishga tushirish (alohida terminal)
python bot/main.py
```

## Sahifalar

| URL | Tavsif |
|-----|--------|
| `/` | Bosh sahifa (kategoriyalar) |
| `/kategoriya/<id>/` | Ustalar ro'yxati |
| `/usta/<id>/` | Usta profili |
| `/usta-bolish/` | Ariza topshirish |
| `/dashboard/` | Admin dashboard |
| `/admin/` | Django admin |

## Admin kirish

- **Username:** admin
- **Parol:** admin123
