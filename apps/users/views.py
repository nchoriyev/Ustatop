from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages

from .models import User, Category, MasterProfile
from .telegram_auth import verify_telegram_init_data


def get_or_create_telegram_user(telegram_user: dict) -> User:
    """Telegram foydalanuvchisini bazadan oladi yoki yaratadi."""
    tg_id = telegram_user['id']
    user, created = User.objects.get_or_create(
        telegram_id=tg_id,
        defaults={
            'username': f'tg_{tg_id}',
            'full_name': (
                f"{telegram_user.get('first_name', '')} "
                f"{telegram_user.get('last_name', '')}"
            ).strip(),
        }
    )
    if not created and not user.full_name:
        user.full_name = (
            f"{telegram_user.get('first_name', '')} "
            f"{telegram_user.get('last_name', '')}"
        ).strip()
        user.save(update_fields=['full_name'])
    return user


def home(request):
    """Bosh sahifa — kategoriyalar ro'yxati."""
    categories = Category.objects.all()
    context = {'categories': categories}
    return render(request, 'web/home.html', context)


def master_list(request, category_id):
    """Tanlangan kategoriya bo'yicha ustalar ro'yxati."""
    category = get_object_or_404(Category, pk=category_id)
    masters = MasterProfile.objects.filter(
        category=category,
        application_status=MasterProfile.ApplicationStatus.APPROVED,
    ).select_related('user')
    context = {'category': category, 'masters': masters}
    return render(request, 'web/master_list.html', context)


def master_detail(request, pk):
    """Usta haqida batafsil ma'lumot."""
    profile = get_object_or_404(
        MasterProfile.objects.select_related('user', 'category'),
        pk=pk,
        application_status=MasterProfile.ApplicationStatus.APPROVED,
    )
    context = {'profile': profile}
    return render(request, 'web/master_detail.html', context)


@csrf_exempt
def become_master(request):
    """Usta bo'lish uchun ariza topshirish formasi."""
    if request.method == 'POST':
        tg_id = request.POST.get('telegram_id')
        if not tg_id:
            messages.error(request, 'Telegram ID topilmadi.')
            return redirect('become_master')

        try:
            user = User.objects.get(telegram_id=int(tg_id))
        except (User.DoesNotExist, ValueError):
            messages.error(request, 'Foydalanuvchi topilmadi.')
            return redirect('become_master')

        if hasattr(user, 'master_profile'):
            messages.info(request, 'Siz allaqachon ariza topshirgansiz.')
            return redirect('home')

        category_id = request.POST.get('category')
        category = get_object_or_404(Category, pk=category_id)

        MasterProfile.objects.create(
            user=user,
            category=category,
            bio=request.POST.get('bio', ''),
            skills=request.POST.get('skills', ''),
            experience_years=int(request.POST.get('experience_years', 0)),
            location_subdistrict=request.POST.get('location_subdistrict', ''),
            application_status=MasterProfile.ApplicationStatus.PENDING,
        )
        phone = request.POST.get('phone_number', '').strip()
        user.user_type = User.UserType.MASTER
        if phone:
            user.phone_number = phone
            user.save(update_fields=['user_type', 'phone_number'])
        else:
            user.save(update_fields=['user_type'])

        messages.success(request, "Arizangiz qabul qilindi! Admin tasdiqlashini kuting.")
        return redirect('home')

    categories = Category.objects.all()
    return render(request, 'web/become_master.html', {'categories': categories})


@csrf_exempt
def create_order(request, master_profile_id):
    """Ustaga buyurtma berish."""
    from apps.orders.models import Order

    profile = get_object_or_404(MasterProfile, pk=master_profile_id)

    if request.method == 'POST':
        tg_id = request.POST.get('telegram_id')
        description = request.POST.get('description', '').strip()

        if not tg_id or not description:
            messages.error(request, "Ma'lumotlarni to'ldiring.")
            return redirect('master_detail', pk=master_profile_id)

        try:
            client = User.objects.get(telegram_id=int(tg_id))
        except (User.DoesNotExist, ValueError):
            messages.error(request, 'Foydalanuvchi topilmadi.')
            return redirect('master_detail', pk=master_profile_id)

        Order.objects.create(
            client=client,
            master=profile.user,
            category=profile.category,
            description=description,
        )
        messages.success(request, "Buyurtmangiz yuborildi!")
        return redirect('home')

    return redirect('master_detail', pk=master_profile_id)


@csrf_exempt
def telegram_auth_view(request):
    """Telegram WebApp initData orqali foydalanuvchini aniqlash (AJAX)."""
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'POST only'}, status=405)

    init_data = request.POST.get('initData', '')
    telegram_user = verify_telegram_init_data(init_data)

    if not telegram_user:
        return JsonResponse({'ok': False, 'error': 'Auth failed'}, status=403)

    user = get_or_create_telegram_user(telegram_user)
    return JsonResponse({
        'ok': True,
        'user': {
            'id': user.pk,
            'telegram_id': user.telegram_id,
            'full_name': user.full_name,
            'user_type': user.user_type,
        }
    })
