from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class UserType(models.TextChoices):
        CLIENT = 'CLIENT', 'Mijoz'
        MASTER = 'MASTER', 'Usta'
        ADMIN = 'ADMIN', 'Admin'

    telegram_id = models.BigIntegerField(unique=True, null=True, blank=True, verbose_name='Telegram ID')
    phone_number = models.CharField(max_length=20, blank=True, verbose_name='Telefon raqam')
    full_name = models.CharField(max_length=255, blank=True, verbose_name="To'liq ism")
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='Rasm')
    user_type = models.CharField(
        max_length=10,
        choices=UserType.choices,
        default=UserType.CLIENT,
        verbose_name='Foydalanuvchi turi',
    )
    is_verified_master = models.BooleanField(default=False, verbose_name='Tasdiqlangan usta')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan sana')

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'
        ordering = ['-created_at']

    def __str__(self):
        return self.full_name or self.username

    @property
    def initials(self):
        parts = (self.full_name or self.username).split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return (parts[0][0] if parts else '?').upper()


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name='Nomi')
    icon_slug = models.CharField(max_length=50, blank=True, verbose_name='Ikonka')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='Tartib')
    description = models.CharField(max_length=255, blank=True, verbose_name='Tavsif')
    color = models.CharField(max_length=7, default='#2563eb', verbose_name='Rang (HEX)')

    class Meta:
        verbose_name = 'Kategoriya'
        verbose_name_plural = 'Kategoriyalar'
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class MasterProfile(models.Model):
    class ApplicationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Kutilmoqda'
        APPROVED = 'APPROVED', 'Tasdiqlangan'
        REJECTED = 'REJECTED', 'Rad etilgan'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='master_profile')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='masters', verbose_name='Kategoriya')
    bio = models.TextField(blank=True, verbose_name='Haqida')
    skills = models.CharField(max_length=500, blank=True, verbose_name="Ko'nikmalar (vergul bilan)")
    experience_years = models.PositiveIntegerField(default=0, verbose_name='Tajriba (yil)')
    rating = models.FloatField(default=0.0, verbose_name='Reyting')
    completed_orders = models.PositiveIntegerField(default=0, verbose_name='Bajarilgan ishlar')
    location_subdistrict = models.CharField(max_length=255, blank=True, verbose_name='Hudud (MFY)')
    work_photo_1 = models.ImageField(upload_to='works/', blank=True, null=True, verbose_name='Ish namunasi 1')
    work_photo_2 = models.ImageField(upload_to='works/', blank=True, null=True, verbose_name='Ish namunasi 2')
    work_photo_3 = models.ImageField(upload_to='works/', blank=True, null=True, verbose_name='Ish namunasi 3')
    application_status = models.CharField(
        max_length=10,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.PENDING,
        verbose_name='Ariza holati',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Usta profili'
        verbose_name_plural = 'Usta profillari'

    def __str__(self):
        return f"{self.user.full_name} — {self.category}"

    @property
    def skills_list(self):
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(',') if s.strip()]

    @property
    def work_photos(self):
        photos = []
        for f in [self.work_photo_1, self.work_photo_2, self.work_photo_3]:
            if f:
                photos.append(f)
        return photos

    @property
    def rating_stars(self):
        return range(1, 6)

    @property
    def rating_percent(self):
        return int((self.rating / 5.0) * 100)
