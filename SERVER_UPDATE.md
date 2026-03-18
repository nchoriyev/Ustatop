# Serverdagi kodni yangilash ko'rsatmalari

> Bu faylda oxirgi o'zgarishlar va serverda nima qilish kerakligi yozilgan.
> Sayt: **ustatopamiz.uz**
> Yo'l: `/home/deploy/ustatop/Ustatop`

---

## O'zgarishlar ro'yxati

### 1. Yangi sahifalar
- **Profil sahifasi** (`/profil/<telegram_id>/`) — foydalanuvchi profili, buyurtmalar tarixi
- **Profil tahrirlash** (`/profil/<telegram_id>/tahrirlash/`) — avatar yuklash, ism va telefon o'zgartirish

### 2. Order modeliga yangi maydonlar
- `client_phone` — mijoz telefon raqami
- `client_address` — mijoz manzili
- `preferred_date` — qulay vaqt

### 3. Yangi templatelar
- `templates/web/profile.html` — profil sahifasi
- `templates/web/profile_edit.html` — profil tahrirlash

### 4. Yangilangan fayllar
- `apps/users/views.py` — profile_view, profile_edit, create_order yangilandi
- `apps/users/urls.py` — yangi URL'lar qo'shildi
- `apps/orders/models.py` — yangi maydonlar
- `apps/orders/admin.py` — admin panel yangilandi
- `templates/base.html` — pastki navigatsiya (Bosh sahifa + Profil)
- `templates/web/master_detail.html` — order formasi kengaytirildi

---

## Serverda bajarish kerak bo'lgan buyruqlar

SSH orqali serverga kiring:

```bash
ssh deploy@YOUR_VPS_IP
```

### Agar auto-deploy (webhook) sozlangan bo'lsa:

Faqat push qiling — hammasi avtomatik:

```bash
# Lokal kompyuterda:
git add .
git commit -m "Profil sahifasi va order formasini qo'shish"
git push origin main
```

Webhook avtomatik ravishda quyidagilarni bajaradi:
- `git pull`
- `pip install -r requirements.txt`
- `python manage.py migrate` (yangi maydonlar uchun)
- `python manage.py collectstatic`
- servislarni qayta ishga tushirish

### Agar qo'lda yangilash kerak bo'lsa:

```bash
cd ~/ustatop/Ustatop
git pull origin main

source venv/bin/activate
pip install -r requirements.txt

# MUHIM: Yangi migration'larni qo'llash
python manage.py migrate

python manage.py collectstatic --noinput

sudo systemctl restart ustatop
sudo systemctl restart ustatop-bot
```

---

## Media fayllar (avatar yuklash)

Avatar yuklash ishlashi uchun `media/` papkasiga yozish huquqi bo'lishi kerak:

```bash
mkdir -p ~/ustatop/Ustatop/media/avatars
chmod -R 775 ~/ustatop/Ustatop/media
chown -R deploy:www-data ~/ustatop/Ustatop/media
```

Nginx `media/` papkasini serve qilishi kerak (avvalgi nginx.conf da allaqachon bor):

```nginx
location /media/ {
    alias /home/deploy/ustatop/Ustatop/media/;
    expires 7d;
}
```

---

## Tekshirish

Yangilanishdan so'ng tekshiring:

```bash
# Servislar ishlayaptimi
sudo systemctl status ustatop
sudo systemctl status ustatop-bot

# Migration qo'llanganmi
cd ~/ustatop/Ustatop && source venv/bin/activate
python manage.py showmigrations orders

# Sayt ishlayaptimi
curl -I https://ustatopamiz.uz
```

Brauzerda tekshiring:
- `https://ustatopamiz.uz` — bosh sahifa (pastki navda Profil tugmasi)
- Telegram botda /start bosing, keyin WebApp oching
- Profil sahifasiga kiring, rasm yuklang
- Ustaning sahifasiga kirib buyurtma bering (telefon, manzil so'raladi)
