from django.contrib import admin
from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'master', 'category', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('client__full_name', 'master__full_name', 'description')
    readonly_fields = ('created_at', 'updated_at')
