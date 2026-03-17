from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/usta-tasdiqlash/<int:pk>/', views.approve_master, name='approve_master'),
    path('dashboard/usta-rad-etish/<int:pk>/', views.reject_master, name='reject_master'),
]
