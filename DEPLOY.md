# Qumqo'rg'on Ustalar — VPS ga Deploy Qilish

> Bu qo'llanma loyihani Ubuntu 22.04+ VPS serveriga deploy qilish uchun **bosqichma-bosqich** yozilgan.
> Barcha buyruqlar **root** yoki **sudo** huquqi bilan bajariladi.

---

## Mundarija

| Bosqich | Nima qilinadi |
|---------|---------------|
| [1](#1-vps-ga-kirish-va-tizimni-yangilash) | VPS ga kirish va tizimni yangilash |
| [2](#2-kerakli-dasturlarni-ornatish) | Kerakli dasturlarni o'rnatish |
| [3](#3-postgresql-bazasini-sozlash) | PostgreSQL bazasini sozlash |
| [4](#4-deploy-foydalanuvchisini-yaratish) | Deploy foydalanuvchisini yaratish |
| [5](#5-loyihani-github-dan-klonlash) | Loyihani GitHub dan klonlash |
| [6](#6-virtual-environment-va-paketlar) | Virtual environment va paketlar |
| [7](#7-env-faylini-sozlash) | .env faylini sozlash |
| [8](#8-django-ni-tayyorlash) | Django ni tayyorlash (migrate, static, superuser) |
| [9](#9-gunicorn-systemd-servisi) | Gunicorn systemd servisi |
| [10](#10-telegram-bot-systemd-servisi) | Telegram Bot systemd servisi |
| [11](#11-nginx-ni-sozlash) | Nginx ni sozlash |
| [12](#12-ssl-sertifikat-lets-encrypt) | SSL sertifikat (Let's Encrypt) |
| [13](#13-github-webhook-auto-deploy) | GitHub Webhook — Auto-Deploy |
| [14](#14-github-da-webhook-sozlash) | GitHub da Webhook sozlash |
| [15](#15-xavfsizlik-firewall) | Xavfsizlik (Firewall) |
| [16](#16-tekshirish) | Tekshirish |
| [17](#17-foydali-buyruqlar) | Foydali buyruqlar |

---

## 1. VPS ga kirish va tizimni yangilash

```bash
ssh root@YOUR_VPS_IP
```

```bash
apt update && apt upgrade -y
```

---

## 2. Kerakli dasturlarni o'rnatish

```bash
apt install -y python3 python3-pip python3-venv python3-dev \
    postgresql postgresql-contrib \
    nginx certbot python3-certbot-nginx \
    git webhook \
    build-essential libpq-dev
```

---

## 3. PostgreSQL bazasini sozlash

```bash
sudo -u postgres psql
```

PostgreSQL ichida quyidagilarni yozing:

```sql
CREATE DATABASE ustatop;
CREATE USER ustatop_user WITH PASSWORD 'KUCHLI_PAROL_YOZING';
ALTER ROLE ustatop_user SET client_encoding TO 'utf8';
ALTER ROLE ustatop_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE ustatop_user SET timezone TO 'Asia/Tashkent';
GRANT ALL PRIVILEGES ON DATABASE ustatop TO ustatop_user;
\q
```

> **MUHIM:** `KUCHLI_PAROL_YOZING` o'rniga o'zingiz xohlagan murakkab parolni qo'ying.

---

## 4. Deploy foydalanuvchisini yaratish

```bash
adduser deploy
usermod -aG sudo deploy
usermod -aG www-data deploy
```

Deploy foydalanuvchisiga servislarni boshqarish huquqi berish:

```bash
visudo
```

Faylning oxiriga qo'shing:

```
deploy ALL=(ALL) NOPASSWD: /bin/systemctl restart ustatop, /bin/systemctl restart ustatop-bot, /bin/systemctl status ustatop, /bin/systemctl status ustatop-bot
```

---

## 5. Loyihani GitHub dan klonlash

```bash
su - deploy
```

```bash
git clone https://github.com/YOUR_USERNAME/ustatop.git ~/ustatop
cd ~/ustatop
```

> Agar private repo bo'lsa, avval SSH key yarating:
> ```bash
> ssh-keygen -t ed25519 -C "deploy@vps"
> cat ~/.ssh/id_ed25519.pub
> ```
> Bu kalitni GitHub → Settings → SSH Keys ga qo'shing.

---

## 6. Virtual environment va paketlar

```bash
cd ~/ustatop
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 7. .env faylini sozlash

```bash
cp .env.example .env
nano .env
```

Quyidagi maydonlarni to'ldiring:

```env
SECRET_KEY=python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
DEBUG=False
ALLOWED_HOSTS=yourdomain.uz,www.yourdomain.uz,YOUR_VPS_IP
CSRF_TRUSTED_ORIGINS=https://yourdomain.uz,https://www.yourdomain.uz

DB_NAME=ustatop
DB_USER=ustatop_user
DB_PASSWORD=KUCHLI_PAROL_YOZING
DB_HOST=localhost
DB_PORT=5432

TELEGRAM_BOT_TOKEN=123456:ABC-your-bot-token
WEBAPP_URL=https://yourdomain.uz

GITHUB_WEBHOOK_SECRET=sizning-webhook-secret
```

> **SECRET_KEY** generatsiya qilish:
> ```bash
> python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
> ```

---

## 8. Django ni tayyorlash

```bash
cd ~/ustatop
source venv/bin/activate

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_data
python manage.py createsuperuser
```

> Superuser yaratishda **username** va **parol** so'raladi.

---

## 9. Gunicorn systemd servisi

Log papka yaratish:

```bash
sudo mkdir -p /var/log/ustatop
sudo chown deploy:www-data /var/log/ustatop
```

Service faylni nusxalash:

```bash
sudo cp ~/ustatop/deploy/ustatop.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable ustatop
sudo systemctl start ustatop
```

Tekshirish:

```bash
sudo systemctl status ustatop
```

> `Active: active (running)` ko'rinishi kerak.

---

## 10. Telegram Bot systemd servisi

```bash
sudo cp ~/ustatop/deploy/ustatop-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable ustatop-bot
sudo systemctl start ustatop-bot
```

Tekshirish:

```bash
sudo systemctl status ustatop-bot
```

---

## 11. Nginx ni sozlash

Avvalgi default konfiguratsiyani o'chirish:

```bash
sudo rm /etc/nginx/sites-enabled/default
```

Loyiha nginx config ni nusxalash:

```bash
sudo cp ~/ustatop/deploy/nginx.conf /etc/nginx/sites-available/ustatop
sudo ln -s /etc/nginx/sites-available/ustatop /etc/nginx/sites-enabled/
```

**MUHIM:** Nginx config ichidagi `yourdomain.uz` ni o'zingizning domendingizga almashtiring:

```bash
sudo nano /etc/nginx/sites-available/ustatop
```

> `yourdomain.uz` so'zini **hamma joyda** o'z domeningiz bilan almashtiring.

SSL olishdan OLDIN, vaqtincha HTTP config ishlatish:

```bash
# Avval SSL qatorlarini comment qiling yoki faqat 80-port bilan sinab ko'ring
sudo nginx -t
sudo systemctl restart nginx
```

---

## 12. SSL sertifikat (Let's Encrypt)

```bash
sudo certbot --nginx -d yourdomain.uz -d www.yourdomain.uz
```

> Certbot avtomatik ravishda Nginx konfiguratsiyasini yangilaydi.

Auto-renew tekshirish:

```bash
sudo certbot renew --dry-run
```

---

## 13. GitHub Webhook — Auto-Deploy

### Deploy skriptga ruxsat berish:

```bash
chmod +x ~/ustatop/deploy/deploy.sh
```

### hooks.json dagi secret ni yangilash:

```bash
nano ~/ustatop/deploy/hooks.json
```

`GITHUB_WEBHOOK_SECRET_HERE` ni o'zingiz tanlagan secret bilan almashtiring.

### Webhook servisi:

```bash
sudo cp ~/ustatop/deploy/webhook.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable webhook
sudo systemctl start webhook
```

Tekshirish:

```bash
sudo systemctl status webhook
```

> Webhook 9000-portda tinglab turadi. Nginx uni `/deploy-webhook/` orqali proxy qiladi.

---

## 14. GitHub da Webhook sozlash

1. GitHub repongizga kiring
2. **Settings** → **Webhooks** → **Add webhook**
3. Quyidagilarni to'ldiring:

| Maydon | Qiymat |
|--------|--------|
| **Payload URL** | `https://yourdomain.uz/deploy-webhook/` |
| **Content type** | `application/json` |
| **Secret** | `.env` dagi `GITHUB_WEBHOOK_SECRET` bilan bir xil |
| **Events** | `Just the push event` |
| **Active** | ✅ |

4. **Add webhook** tugmasini bosing.

### Natija:
Endi har safar `main` branchga **push** qilganingizda:
```
GitHub → Webhook → VPS server → deploy.sh → git pull → migrate → collectstatic → restart
```
Loyiha avtomatik yangilanadi!

---

## 15. Xavfsizlik (Firewall)

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

Tekshirish:

```bash
sudo ufw status
```

---

## 16. Tekshirish

### Sayt ishlayaptimi?

```bash
curl -I https://yourdomain.uz
```

> `HTTP/2 200` ko'rinishi kerak.

### Barcha servislar ishlayaptimi?

```bash
sudo systemctl status ustatop        # Django
sudo systemctl status ustatop-bot    # Telegram Bot
sudo systemctl status webhook        # Auto-deploy
sudo systemctl status nginx          # Web server
sudo systemctl status postgresql     # Database
```

### Telegram Bot ishlayaptimi?

Telegram da botga `/start` yuboring.

### Auto-deploy ishlayaptimi?

Lokal kompyuterda biror o'zgarish qilib push qiling:

```bash
git add .
git commit -m "test: deploy tekshiruvi"
git push origin main
```

Serverda logni tekshiring:

```bash
tail -f /var/log/ustatop/deploy.log
```

---

## 17. Foydali buyruqlar

```bash
# === Servislarni boshqarish ===
sudo systemctl restart ustatop       # Django qayta ishga tushirish
sudo systemctl restart ustatop-bot   # Bot qayta ishga tushirish
sudo systemctl restart nginx         # Nginx qayta ishga tushirish

# === Loglarni ko'rish ===
tail -f /var/log/ustatop/gunicorn-error.log   # Django xatoliklari
tail -f /var/log/ustatop/bot-error.log        # Bot xatoliklari
tail -f /var/log/ustatop/deploy.log           # Deploy loglari
sudo tail -f /var/log/nginx/error.log         # Nginx xatoliklari

# === Qo'lda deploy (webhook ishlamasa) ===
cd ~/ustatop
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart ustatop
sudo systemctl restart ustatop-bot

# === Baza bilan ishlash ===
sudo -u postgres psql -d ustatop     # Bazaga kirish

# === Django shell ===
cd ~/ustatop && source venv/bin/activate
python manage.py shell
```

---

## Arxitektura (Deploy qilingandan keyin)

```
Internet
  │
  ▼
[Nginx :443 SSL]
  │
  ├── /static/  →  staticfiles/ (fayl)
  ├── /media/   →  media/ (fayl)
  ├── /deploy-webhook/  →  webhook :9000
  └── /  →  Gunicorn :8000
              │
              ▼
         [Django App]
              │
              ▼
        [PostgreSQL]

[Systemd Services]
  ├── ustatop.service      → Gunicorn (Django)
  ├── ustatop-bot.service  → Aiogram Bot (polling)
  └── webhook.service      → GitHub auto-deploy
```

---

## Muammolar va yechimlari

| Muammo | Yechim |
|--------|--------|
| `502 Bad Gateway` | `sudo systemctl status ustatop` — Gunicorn ishlamayapti |
| Static fayllar yuklanmayapti | `python manage.py collectstatic --noinput` qayta ishga tushiring |
| Bot ishlamayapti | `sudo systemctl status ustatop-bot` va logni tekshiring |
| Auto-deploy ishlamayapti | `sudo systemctl status webhook` va GitHub webhook deliveries tekshiring |
| Permission denied | `chown -R deploy:www-data ~/ustatop` |
| Database connection error | `.env` dagi `DB_*` maydonlarni tekshiring |
