from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('kategoriya/<int:category_id>/', views.master_list, name='master_list'),
    path('usta/<int:pk>/', views.master_detail, name='master_detail'),
    path('usta-bolish/', views.become_master, name='become_master'),
    path('buyurtma/<int:master_profile_id>/', views.create_order, name='create_order'),
    path('profil/<int:telegram_id>/', views.profile_view, name='profile'),
    path('profil/<int:telegram_id>/tahrirlash/', views.profile_edit, name='profile_edit'),
    path('profil/<int:telegram_id>/portfolio/', views.portfolio_upload, name='portfolio_upload'),
    path('portfolio/delete/<int:pk>/', views.portfolio_delete, name='portfolio_delete'),
    path('profil/<int:telegram_id>/jadval/', views.schedule_edit, name='schedule_edit'),
    path('profil/<int:telegram_id>/narx/', views.price_edit, name='price_edit'),
    path('kalkulyator/<int:pk>/', views.calculator_view, name='calculator'),
    path('top-ustalar/', views.top_masters, name='top_masters'),
    path('dokonlar/', views.shops_map, name='shops_map'),
    path('dokon/<int:pk>/', views.shop_detail, name='shop_detail'),
    path('dokon/<int:pk>/izoh/', views.shop_review_create, name='shop_review_create'),
    path('api/auth/', views.telegram_auth_view, name='telegram_auth'),
]
