import json
from io import BytesIO

from PIL import Image
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.db.models import Q, Avg, Count

from .models import User, Category, MasterProfile, PortfolioItem, Shop, ShopReview
from .telegram_auth import verify_telegram_init_data


def compress_image(image_file, max_size=800, quality=85):
    img = Image.open(image_file)
    if img.mode in ('RGBA', 'P'):
        img = img.convert('RGB')
    ratio = min(max_size / img.width, max_size / img.height, 1.0)
    if ratio < 1.0:
        new_size = (int(img.width * ratio), int(img.height * ratio))
        img = img.resize(new_size, Image.LANCZOS)
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=quality, optimize=True)
    buffer.seek(0)
    return InMemoryUploadedFile(
        buffer, 'ImageField', image_file.name.rsplit('.', 1)[0] + '.jpg',
        'image/jpeg', buffer.tell(), None
    )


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
    portfolio = PortfolioItem.objects.filter(master=profile)
    user = _get_user_from_tg_id(request)
    return render(request, 'web/master_detail.html', {
        'profile': profile,
        'portfolio': portfolio,
        'current_user': user,
    })


def profile_view(request, telegram_id):
    user = get_object_or_404(User, telegram_id=telegram_id)
    master_profile = getattr(user, 'master_profile', None)

    from apps.orders.models import Order
    my_orders = Order.objects.filter(client=user).select_related('master', 'category').order_by('-created_at')[:10]
    received_orders = []
    if master_profile and master_profile.application_status == MasterProfile.ApplicationStatus.APPROVED:
        received_orders = Order.objects.filter(master=user).select_related('client', 'category').order_by('-created_at')[:10]

    portfolio = []
    if master_profile:
        portfolio = PortfolioItem.objects.filter(master=master_profile)

    return render(request, 'web/profile.html', {
        'profile_user': user,
        'master_profile': master_profile,
        'my_orders': my_orders,
        'received_orders': received_orders,
        'portfolio': portfolio,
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
            user.avatar = compress_image(request.FILES['avatar'], max_size=600, quality=80)

        user.save()
        messages.success(request, "Profil yangilandi!")
        return redirect('profile', telegram_id=telegram_id)

    return render(request, 'web/profile_edit.html', {'profile_user': user})


@csrf_exempt
def portfolio_upload(request, telegram_id):
    user = get_object_or_404(User, telegram_id=telegram_id)
    master_profile = getattr(user, 'master_profile', None)
    if not master_profile:
        messages.error(request, "Siz usta emassiz.")
        return redirect('profile', telegram_id=telegram_id)

    if request.method == 'POST':
        files = request.FILES.getlist('files')
        caption = request.POST.get('caption', '').strip()

        if not files:
            messages.error(request, "Fayl tanlanmadi.")
            return redirect('profile', telegram_id=telegram_id)

        for f in files:
            if f.size > 15 * 1024 * 1024:
                messages.error(request, f"'{f.name}' — 15 MB dan katta. O'tkazib yuborildi.")
                continue
            ext = f.name.rsplit('.', 1)[-1].lower()
            is_image = ext in ('jpg', 'jpeg', 'png', 'webp')
            if is_image:
                f = compress_image(f, max_size=1200, quality=85)
            PortfolioItem.objects.create(master=master_profile, file=f, caption=caption)

        messages.success(request, "Fayllar yuklandi!")
        return redirect('profile', telegram_id=telegram_id)

    return redirect('profile', telegram_id=telegram_id)


@csrf_exempt
def portfolio_delete(request, pk):
    item = get_object_or_404(PortfolioItem, pk=pk)
    tg_id = item.master.user.telegram_id
    item.file.delete(save=False)
    item.delete()
    messages.success(request, "Fayl o'chirildi.")
    return redirect('profile', telegram_id=tg_id)


@csrf_exempt
def schedule_edit(request, telegram_id):
    user = get_object_or_404(User, telegram_id=telegram_id)
    master_profile = getattr(user, 'master_profile', None)
    if not master_profile:
        messages.error(request, "Siz usta emassiz.")
        return redirect('profile', telegram_id=telegram_id)

    if request.method == 'POST':
        days = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
        schedule = {}
        for day in days:
            val = request.POST.get(f'schedule_{day}', '').strip()
            if val:
                schedule[day] = val
        master_profile.schedule = schedule
        master_profile.save(update_fields=['schedule'])
        messages.success(request, "Ish jadvali saqlandi!")
        return redirect('profile', telegram_id=telegram_id)

    return render(request, 'web/schedule_edit.html', {
        'profile_user': user,
        'master_profile': master_profile,
    })


@csrf_exempt
def price_edit(request, telegram_id):
    user = get_object_or_404(User, telegram_id=telegram_id)
    master_profile = getattr(user, 'master_profile', None)
    if not master_profile:
        messages.error(request, "Siz usta emassiz.")
        return redirect('profile', telegram_id=telegram_id)

    if request.method == 'POST':
        try:
            price = int(request.POST.get('price_per_unit', 0))
        except (ValueError, TypeError):
            price = 0
        master_profile.price_per_unit = price
        master_profile.save(update_fields=['price_per_unit'])
        messages.success(request, "Narx saqlandi!")
        return redirect('profile', telegram_id=telegram_id)

    return redirect('profile', telegram_id=telegram_id)


def calculator_view(request, pk):
    profile = get_object_or_404(MasterProfile, pk=pk)
    return render(request, 'web/calculator.html', {'profile': profile})


def top_masters(request):
    category_id = request.GET.get('category')
    location = request.GET.get('location', '').strip()

    masters = MasterProfile.objects.filter(
        application_status=MasterProfile.ApplicationStatus.APPROVED,
    ).select_related('user', 'category').order_by('-rating', '-completed_orders')

    if category_id:
        masters = masters.filter(category_id=category_id)
    if location:
        masters = masters.filter(location_subdistrict__icontains=location)

    categories = Category.objects.all()
    return render(request, 'web/top_masters.html', {
        'masters': masters[:50],
        'categories': categories,
        'selected_category': category_id,
        'selected_location': location,
    })


def shops_map(request):
    shops = Shop.objects.all()
    shops_json = json.dumps([{
        'id': s.id,
        'name': s.name,
        'address': s.address,
        'phone': s.phone,
        'lat': s.latitude,
        'lng': s.longitude,
        'photo': s.photo.url if s.photo else '',
        'description': s.description[:100] if s.description else '',
    } for s in shops])
    return render(request, 'web/shops_map.html', {'shops': shops, 'shops_json': shops_json})


def shop_detail(request, pk):
    shop = get_object_or_404(Shop, pk=pk)
    reviews = ShopReview.objects.filter(shop=shop).select_related('user')
    user = _get_user_from_tg_id(request)
    return render(request, 'web/shop_detail.html', {
        'shop': shop,
        'reviews': reviews,
        'current_user': user,
    })


@csrf_exempt
def shop_review_create(request, pk):
    shop = get_object_or_404(Shop, pk=pk)
    if request.method == 'POST':
        tg_id = request.POST.get('telegram_id')
        text = request.POST.get('text', '').strip()
        rating = request.POST.get('rating', 5)
        if not tg_id or not text:
            messages.error(request, "Izoh yozing.")
            return redirect('shop_detail', pk=pk)
        try:
            user = User.objects.get(telegram_id=int(tg_id))
        except (User.DoesNotExist, ValueError):
            messages.error(request, "Foydalanuvchi topilmadi.")
            return redirect('shop_detail', pk=pk)
        photo = request.FILES.get('photo')
        if photo:
            photo = compress_image(photo, max_size=800, quality=80)
        ShopReview.objects.create(shop=shop, user=user, text=text, rating=int(rating), photo=photo)
        messages.success(request, "Izoh qo'shildi!")
    return redirect('shop_detail', pk=pk)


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

        order = Order.objects.create(
            client=client,
            master=profile.user,
            category=profile.category,
            description=description,
            client_phone=client_phone,
            client_address=client_address,
            preferred_date=preferred_date,
        )

        _send_order_notification_async(profile.user.telegram_id, order, client, order.pk)

        messages.success(request, "Buyurtmangiz yuborildi! Usta tez orada bog'lanadi.")
        return redirect('profile', telegram_id=client.telegram_id)

    return redirect('master_detail', pk=master_profile_id)


def _send_order_notification_async(master_tg_id, order, client, order_id):
    """Fire-and-forget notification to master via bot."""
    import threading
    import asyncio

    def _run():
        try:
            from bot.main import send_notification_to_master
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            text = (
                f"Buyurtma #{order_id}\n"
                f"Mijoz: {client.full_name}\n"
                f"Tel: {order.client_phone}\n"
                f"Manzil: {order.client_address}\n"
                f"Tavsif: {order.description[:200]}"
            )
            loop.run_until_complete(send_notification_to_master(master_tg_id, text))
            loop.close()
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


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
