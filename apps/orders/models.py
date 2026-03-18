from django.db import models
from django.conf import settings
from apps.users.models import Category


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Kutilmoqda'
        ACCEPTED = 'ACCEPTED', 'Qabul qilindi'
        COMPLETED = 'COMPLETED', 'Bajarildi'
        CANCELLED = 'CANCELLED', 'Bekor qilindi'

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='client_orders', verbose_name='Mijoz',
    )
    master = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='master_orders', verbose_name='Usta',
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL,
        null=True, verbose_name='Kategoriya',
    )
    description = models.TextField(verbose_name='Tavsif')
    client_phone = models.CharField(max_length=20, blank=True, default='', verbose_name='Telefon raqam')
    client_address = models.CharField(max_length=500, blank=True, default='', verbose_name='Manzil')
    preferred_date = models.CharField(max_length=100, blank=True, default='', verbose_name='Qulay vaqt')
    master_response = models.TextField(blank=True, default='', verbose_name='Usta javobi')
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Holat',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Yangilangan')

    class Meta:
        verbose_name = 'Buyurtma'
        verbose_name_plural = 'Buyurtmalar'
        ordering = ['-created_at']

    def __str__(self):
        return f"#{self.pk} — {self.client} → {self.master}"
