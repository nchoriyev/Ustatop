from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages

from .models import User, Category, MasterProfile
from .telegram_auth import verify_telegram_init_data


def get_or_create_telegram_user(telegram_user: dict) -> User:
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


def _get_user_from_tg_id(request):
    """Request dan telegram_id orqali userni olish. GET yoki POST."""
    tg_id = request.GET.get('tg_id') or request.POST.get('telegram_id')
    if not tg_id:
        return None
    try:
        return User.objects.get(telegram_id=int(tg_id))
    except (User.DoesNotExist, ValueError, TypeError):
        return None


def home(request):
    categories = Category.objects.all()
    user = _get_user_from_tg_id(request)
    return render(request, 'web/home.html', {'categories': categories, 'current_user': user})


def master_list(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    masters = MasterProfile.objects.filter(
        category=category,
        application_status=MasterProfile.ApplicationStatus.APPROVED,
    ).select_related('user')
    return render(request, 'web/master_list.html', {'category': category, 'masters': masters})


def master_detail(request, pk):
    profile = get_object_or_404(
        MasterProfile.objects.select_related('user', 'category'),
        pk=pk,
        application_status=MasterProfile.ApplicationStatus.APPROVED,
    )
    user = _get_user_from_tg_id(request)
    return render(request, 'web/master_detail.html', {'profile': profile, 'current_user': user})


def profile_view(request, telegram_id):
    user = get_object_or_404(User, telegram_id=telegram_id)
    master_profile = getattr(user, 'master_profile', None)

    from apps.orders.models import Order
    my_orders = Order.objects.filter(client=user).select_related('master', 'category').order_by('-created_at')[:10]
    received_orders = []
    if master_profile and master_profile.application_status == MasterProfile.ApplicationStatus.APPROVED:
        received_orders = Order.objects.filter(master=user).select_related('client', 'category').order_by('-created_at')[:10]

    return render(request, 'web/profile.html', {
        'profile_user': user,
        'master_profile': master_profile,
        'my_orders': my_orders,
        'received_orders': received_orders,
    })


@csrf_exempt
def profile_edit(request, telegram_id):
    user = get_object_or_404(User, telegram_id=telegram_id)

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone_number', '').strip()

        if full_name:
            user.full_name = full_name
        if phone:
            user.phone_number = phone

        if request.FILES.get('avatar'):
            user.avatar = request.FILES['avatar']

        user.save()
        messages.success(request, "Profil yangilandi!")
        return redirect('profile', telegram_id=telegram_id)

    return render(request, 'web/profile_edit.html', {'profile_user': user})


@csrf_exempt
def become_master(request):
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
            return redirect('profile', telegram_id=user.telegram_id)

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
        return redirect('profile', telegram_id=user.telegram_id)

    categories = Category.objects.all()
    return render(request, 'web/become_master.html', {'categories': categories})


@csrf_exempt
def create_order(request, master_profile_id):
    from apps.orders.models import Order

    profile = get_object_or_404(MasterProfile, pk=master_profile_id)

    if request.method == 'POST':
        tg_id = request.POST.get('telegram_id')
        description = request.POST.get('description', '').strip()
        client_phone = request.POST.get('client_phone', '').strip()
        client_address = request.POST.get('client_address', '').strip()
        preferred_date = request.POST.get('preferred_date', '').strip()

        if not tg_id or not description or not client_phone or not client_address:
            messages.error(request, "Barcha majburiy maydonlarni to'ldiring.")
            return redirect('master_detail', pk=master_profile_id)

        try:
            client = User.objects.get(telegram_id=int(tg_id))
        except (User.DoesNotExist, ValueError):
            messages.error(request, 'Avval botda /start bosing.')
            return redirect('master_detail', pk=master_profile_id)

        if not client.phone_number and client_phone:
            client.phone_number = client_phone
            client.save(update_fields=['phone_number'])

        Order.objects.create(
            client=client,
            master=profile.user,
            category=profile.category,
            description=description,
            client_phone=client_phone,
            client_address=client_address,
            preferred_date=preferred_date,
        )
        messages.success(request, "Buyurtmangiz yuborildi! Usta tez orada bog'lanadi.")
        return redirect('profile', telegram_id=client.telegram_id)

    return redirect('master_detail', pk=master_profile_id)


@csrf_exempt
def telegram_auth_view(request):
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
