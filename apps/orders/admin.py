from django.contrib import admin
from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'master', 'category', 'status', 'client_phone', 'created_at')
    list_filter = ('status', 'category')
    list_editable = ('status',)
    search_fields = ('client__full_name', 'master__full_name', 'description', 'client_phone', 'client_address')
    readonly_fields = ('created_at', 'updated_at')
