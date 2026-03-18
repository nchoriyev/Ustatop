from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Category, MasterProfile, PortfolioItem, Shop, ShopReview, Payment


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
    list_display = ('name', 'icon_slug', 'sort_order', 'color', 'price_unit')
    list_editable = ('sort_order', 'color', 'price_unit')


@admin.register(MasterProfile)
class MasterProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'experience_years', 'rating', 'completed_orders', 'price_per_unit', 'application_status')
    list_filter = ('application_status', 'category')
    list_editable = ('application_status', 'rating', 'price_per_unit')


class PortfolioItemInline(admin.TabularInline):
    model = PortfolioItem
    extra = 1


@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):
    list_display = ('master', 'caption', 'is_video', 'created_at')
    list_filter = ('is_video',)


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'phone', 'latitude', 'longitude')
    search_fields = ('name', 'address')


@admin.register(ShopReview)
class ShopReviewAdmin(admin.ModelAdmin):
    list_display = ('shop', 'user', 'rating', 'created_at')
    list_filter = ('rating',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('master', 'amount', 'payment_type', 'is_paid', 'created_at')
    list_filter = ('payment_type', 'is_paid')
