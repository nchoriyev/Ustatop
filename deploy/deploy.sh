#!/bin/bash
# =============================================
#  Qumqo'rg'on Ustalar — Auto-Deploy Script
#  GitHub push bo'lganda avtomatik ishga tushadi
# =============================================

set -e

PROJECT_DIR="/home/deploy/ustatop"
VENV="$PROJECT_DIR/venv/bin"
LOG="/var/log/ustatop/deploy.log"

echo "========================================" >> $LOG
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Deploy boshlandi..." >> $LOG

cd $PROJECT_DIR

# 1. Oxirgi kodni GitHub dan tortib olish
echo "[$(date '+%H:%M:%S')] Git pull..." >> $LOG
git pull origin main >> $LOG 2>&1

# 2. Virtual environment paketlarini yangilash
echo "[$(date '+%H:%M:%S')] pip install..." >> $LOG
$VENV/pip install -r requirements.txt --quiet >> $LOG 2>&1

# 3. Migratsiyalar
echo "[$(date '+%H:%M:%S')] migrate..." >> $LOG
$VENV/python manage.py migrate --noinput >> $LOG 2>&1

# 4. Static fayllarni yig'ish
echo "[$(date '+%H:%M:%S')] collectstatic..." >> $LOG
$VENV/python manage.py collectstatic --noinput >> $LOG 2>&1

# 5. Gunicorn va Bot ni qayta ishga tushirish
echo "[$(date '+%H:%M:%S')] Servislarni qayta ishga tushirish..." >> $LOG
sudo systemctl restart ustatop
sudo systemctl restart ustatop-bot

echo "[$(date '+%H:%M:%S')] Deploy TUGADI muvaffaqiyatli!" >> $LOG
echo "========================================" >> $LOG
