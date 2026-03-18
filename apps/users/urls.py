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
    path('api/auth/', views.telegram_auth_view, name='telegram_auth'),
]
