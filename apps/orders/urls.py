from django.urls import path
from . import views

urlpatterns = [
    path('buyurtma-action/<int:pk>/', views.order_action, name='order_action'),
    path('panel/', views.admin_panel, name='admin_panel'),
    path('panel/usta-tasdiqlash/<int:pk>/', views.admin_approve_master, name='admin_approve_master'),
    path('panel/usta-rad/<int:pk>/', views.admin_reject_master, name='admin_reject_master'),
    path('panel/buyurtma/<int:pk>/', views.admin_order_update, name='admin_order_update'),
]
