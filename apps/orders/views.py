from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse

from apps.users.models import User, MasterProfile, Category
from .models import Order


@csrf_exempt
def order_action(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method != 'POST':
        return redirect('home')

    action = request.POST.get('action')
    tg_id = request.POST.get('telegram_id')

    if not tg_id:
        messages.error(request, "Telegram ID topilmadi.")
        return redirect('home')

    try:
        user = User.objects.get(telegram_id=int(tg_id))
    except (User.DoesNotExist, ValueError):
        messages.error(request, "Foydalanuvchi topilmadi.")
        return redirect('home')

    if action == 'accept' and order.master == user:
        order.status = Order.Status.ACCEPTED
        order.save(update_fields=['status'])
        _notify_client(order.client.telegram_id, order, 'accepted')
        messages.success(request, "Buyurtma qabul qilindi!")

    elif action == 'reject' and order.master == user:
        order.status = Order.Status.CANCELLED
        order.save(update_fields=['status'])
        _notify_client(order.client.telegram_id, order, 'rejected')
        messages.success(request, "Buyurtma rad etildi.")

    elif action == 'complete' and order.master == user:
        order.status = Order.Status.COMPLETED
        order.save(update_fields=['status'])
        mp = getattr(user, 'master_profile', None)
        if mp:
            mp.completed_orders += 1
            mp.save(update_fields=['completed_orders'])
        _notify_client(order.client.telegram_id, order, 'completed')
        messages.success(request, "Buyurtma bajarildi deb belgilandi!")

    elif action == 'cancel' and order.client == user:
        order.status = Order.Status.CANCELLED
        order.save(update_fields=['status'])
        messages.success(request, "Buyurtma bekor qilindi.")

    return redirect('profile', telegram_id=int(tg_id))


def _notify_client(client_tg_id, order, status):
    import threading
    import asyncio

    status_texts = {
        'accepted': "Buyurtmangiz qabul qilindi! Usta tez orada bog'lanadi.",
        'rejected': "Afsuski, usta buyurtmangizni qabul qila olmadi.",
        'completed': "Buyurtmangiz muvaffaqiyatli bajarildi!",
    }

    def _run():
        try:
            from bot.main import bot
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(bot.send_message(
                chat_id=client_tg_id,
                text=f"<b>Buyurtma #{order.pk}</b>\n\n{status_texts.get(status, '')}",
                parse_mode="HTML",
            ))
            loop.close()
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


def admin_panel(request):
    tg_id = request.GET.get('tg_id')
    if not tg_id:
        messages.error(request, "Kirish taqiqlangan.")
        return redirect('home')

    try:
        user = User.objects.get(telegram_id=int(tg_id))
    except (User.DoesNotExist, ValueError):
        messages.error(request, "Foydalanuvchi topilmadi.")
        return redirect('home')

    if not user.is_admin_user:
        messages.error(request, "Sizda admin huquqi yo'q.")
        return redirect('home')

    total_users = User.objects.count()
    total_masters = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.APPROVED
    ).count()
    total_orders = Order.objects.count()
    active_orders = Order.objects.filter(
        status__in=[Order.Status.PENDING, Order.Status.ACCEPTED]
    ).count()
    completed_orders = Order.objects.filter(status=Order.Status.COMPLETED).count()

    pending_applications = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.PENDING
    ).select_related('user', 'category')

    top_masters = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.APPROVED
    ).select_related('user', 'category').order_by('-rating')[:10]

    recent_orders = Order.objects.select_related(
        'client', 'master', 'category'
    ).order_by('-created_at')[:20]

    orders_by_category = Category.objects.annotate(
        order_count=Count('order')
    ).order_by('-order_count')

    orders_by_status = {
        'pending': Order.objects.filter(status=Order.Status.PENDING).count(),
        'accepted': Order.objects.filter(status=Order.Status.ACCEPTED).count(),
        'completed': completed_orders,
        'cancelled': Order.objects.filter(status=Order.Status.CANCELLED).count(),
    }

    context = {
        'admin_user': user,
        'total_users': total_users,
        'total_masters': total_masters,
        'total_orders': total_orders,
        'active_orders': active_orders,
        'completed_orders': completed_orders,
        'pending_applications': pending_applications,
        'top_masters': top_masters,
        'recent_orders': recent_orders,
        'orders_by_category': orders_by_category,
        'orders_by_status': orders_by_status,
    }
    return render(request, 'web/admin_panel.html', context)


@csrf_exempt
def admin_approve_master(request, pk):
    tg_id = request.POST.get('telegram_id') or request.GET.get('tg_id')
    if not tg_id:
        return redirect('home')
    try:
        admin_user = User.objects.get(telegram_id=int(tg_id))
    except (User.DoesNotExist, ValueError):
        return redirect('home')
    if not admin_user.is_admin_user:
        return redirect('home')

    profile = get_object_or_404(MasterProfile, pk=pk)
    profile.application_status = MasterProfile.ApplicationStatus.APPROVED
    profile.save(update_fields=['application_status'])
    profile.user.is_verified_master = True
    profile.user.save(update_fields=['is_verified_master'])
    messages.success(request, f"{profile.user.full_name} tasdiqlandi!")
    return redirect(f'/panel/?tg_id={tg_id}')


@csrf_exempt
def admin_reject_master(request, pk):
    tg_id = request.POST.get('telegram_id') or request.GET.get('tg_id')
    if not tg_id:
        return redirect('home')
    try:
        admin_user = User.objects.get(telegram_id=int(tg_id))
    except (User.DoesNotExist, ValueError):
        return redirect('home')
    if not admin_user.is_admin_user:
        return redirect('home')

    profile = get_object_or_404(MasterProfile, pk=pk)
    profile.application_status = MasterProfile.ApplicationStatus.REJECTED
    profile.save(update_fields=['application_status'])
    messages.success(request, f"{profile.user.full_name} rad etildi.")
    return redirect(f'/panel/?tg_id={tg_id}')


@csrf_exempt
def admin_order_update(request, pk):
    tg_id = request.POST.get('telegram_id') or request.GET.get('tg_id')
    if not tg_id:
        return redirect('home')
    try:
        admin_user = User.objects.get(telegram_id=int(tg_id))
    except (User.DoesNotExist, ValueError):
        return redirect('home')
    if not admin_user.is_admin_user:
        return redirect('home')

    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    if new_status in dict(Order.Status.choices):
        order.status = new_status
        order.save(update_fields=['status'])
        messages.success(request, f"Buyurtma #{pk} holati o'zgartirildi.")
    return redirect(f'/panel/?tg_id={tg_id}')
