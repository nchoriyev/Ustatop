# Server yangilash ko'rsatmalari (v2 — Katta yangilanish)

Bu yangilanishda qo'shilgan funksiyalar:
- Dark mode to'liq qo'llab-quvvatlash
- Usta portfolio (rasm/video, max 15MB)
- Profil rasm kompressiyasi (Pillow)
- Custom Admin Panel (statistika, CRM, buyurtmalar boshqaruvi)
- Usta ish jadvali (schedule)
- Ish narxi kalkulyator
- Top ustalar sahifasi (reyting, kategoriya, hudud filtri)
- Qurilish mollari do'konlari xaritasi (Leaflet.js)
- Buyurtma tizimi: bot notification, accept/reject, complete
- To'lov tizimi rejasi (model tayyor, hozircha ishlamaydi)

---

## 1. Serverdagi kodni yangilash

```bash
cd ~/ustatop/Ustatop

# Yangi kodni olish
git pull origin main
```

## 2. Yangi paketlarni o'rnatish

```bash
source ../venv/bin/activate

# Pillow allaqachon o'rnatilgan bo'lishi kerak, agar yo'q bo'lsa:
pip install Pillow
```

## 3. Migratsiyalarni bajarish

```bash
python manage.py makemigrations
python manage.py migrate
```

Bu migratsiyalar qo'shadi:
- `PortfolioItem` — usta portfolio fayllari
- `Shop` — qurilish mollari do'konlari
- `ShopReview` — do'kon izohlari
- `Payment` — to'lov rejasi modeli
- `MasterProfile.schedule` — ish jadvali (JSONField)
- `MasterProfile.price_per_unit` — birlik narxi
- `Category.price_unit` — narx birligi
- `Order.master_response` — usta javobi

## 4. Media papkalarni yaratish

```bash
mkdir -p media/portfolio media/shops media/shop_reviews
sudo chown -R deploy:www-data media/
sudo chmod -R 775 media/
```

## 5. Statik fayllarni yig'ish

```bash
python manage.py collectstatic --noinput
```

## 6. Xizmatlarni qayta ishga tushirish

```bash
sudo systemctl restart ustatop
sudo systemctl restart ustatop-bot
```

## 7. Nginx konfiguratsiyasi

Agar yangi xarita (Leaflet.js) sahifalari ishlamasa, Nginx konfiguratsiyasida CSP headerlari bo'lsa, quyidagilarni ruxsat berish kerak:
- `unpkg.com` (Leaflet CSS/JS)
- `tile.openstreetmap.org` (xarita tile'lari)

## 8. Admin foydalanuvchini sozlash

Admin panelga kirish uchun foydalanuvchini ADMIN qilish kerak:

```bash
python manage.py shell
```

```python
from apps.users.models import User
user = User.objects.get(telegram_id=YOUR_TELEGRAM_ID)
user.user_type = 'ADMIN'
user.is_staff = True
user.save()
```

Shundan keyin bosh sahifada "Admin panel" tugmasi paydo bo'ladi.

## 9. Do'konlar qo'shish (Django Admin)

```
https://ustatopamiz.uz/admin/
```

Users > Shops bo'limiga kirib, Qumqo'rg'on tumanidagi do'konlarni qo'shing:
- Nomi
- Manzil
- Telefon
- Latitude / Longitude (Google Maps'dan oling)
- Rasm (ixtiyoriy)

## 10. Kategoriya narx birliklarini sozlash

Django Admin > Categories > har bir kategoriyaga `price_unit` qo'shing:
- Kafelchi: `m2`
- Elektrik: `soat`
- Bo'yoqchi: `m2`
- va h.k.

Ustalar o'z narxlarini profilda belgilaydi, kalkulyator avtomatik ishlaydi.

## 11. Tekshirish

Yangilanishdan keyin quyidagi sahifalarni tekshiring:
- `/` — Bosh sahifa (admin tugmasi ko'rinishi)
- `/top-ustalar/` — Top ustalar sahifasi
- `/dokonlar/` — Do'konlar xaritasi
- `/profil/YOUR_TG_ID/` — Profil sahifasi (portfolio yuklash, ish jadvali)
- `/panel/?tg_id=YOUR_TG_ID` — Admin panel

## 12. Loglarni tekshirish

```bash
sudo journalctl -u ustatop -n 50 --no-pager
sudo journalctl -u ustatop-bot -n 50 --no-pager
tail -f /var/log/ustatop/error.log
```
