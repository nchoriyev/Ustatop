from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Avg, Q
from django.http import JsonResponse

from apps.users.models import User, MasterProfile, Category
from .models import Order


@staff_member_required
def dashboard(request):
    """Admin dashboard — statistika va usta arizalarini boshqarish."""
    total_users = User.objects.count()
    total_masters = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.APPROVED
    ).count()
    total_orders = Order.objects.count()
    active_orders = Order.objects.filter(
        status__in=[Order.Status.PENDING, Order.Status.ACCEPTED]
    ).count()

    pending_applications = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.PENDING
    ).select_related('user', 'category')

    top_masters = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.APPROVED
    ).select_related('user', 'category').order_by('-rating')[:5]

    recent_orders = Order.objects.select_related(
        'client', 'master', 'category'
    ).order_by('-created_at')[:10]

    orders_by_category = Category.objects.annotate(
        order_count=Count('order')
    ).order_by('-order_count')

    context = {
        'total_users': total_users,
        'total_masters': total_masters,
        'total_orders': total_orders,
        'active_orders': active_orders,
        'pending_applications': pending_applications,
        'top_masters': top_masters,
        'recent_orders': recent_orders,
        'orders_by_category': orders_by_category,
    }
    return render(request, 'dashboard/index.html', context)


@staff_member_required
def approve_master(request, pk):
    """Usta arizasini tasdiqlash."""
    profile = get_object_or_404(MasterProfile, pk=pk)
    profile.application_status = MasterProfile.ApplicationStatus.APPROVED
    profile.save(update_fields=['application_status'])
    profile.user.is_verified_master = True
    profile.user.save(update_fields=['is_verified_master'])
    return redirect('dashboard')


@staff_member_required
def reject_master(request, pk):
    """Usta arizasini rad etish."""
    profile = get_object_or_404(MasterProfile, pk=pk)
    profile.application_status = MasterProfile.ApplicationStatus.REJECTED
    profile.save(update_fields=['application_status'])
    return redirect('dashboard')
