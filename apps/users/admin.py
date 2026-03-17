from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Category, MasterProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'full_name', 'telegram_id', 'user_type', 'is_verified_master')
    list_filter = ('user_type', 'is_verified_master')
    search_fields = ('username', 'full_name', 'telegram_id')
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Telegram ma'lumotlari", {
            'fields': ('telegram_id', 'phone_number', 'full_name', 'avatar', 'user_type', 'is_verified_master'),
        }),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon_slug', 'sort_order', 'color')
    list_editable = ('sort_order', 'color')


@admin.register(MasterProfile)
class MasterProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'experience_years', 'rating', 'completed_orders', 'application_status')
    list_filter = ('application_status', 'category')
    list_editable = ('application_status',)
