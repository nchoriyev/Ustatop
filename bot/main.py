"""
Qumqo'rg'on Ustalar — Telegram Bot (Aiogram 3.x)
Polling rejimida ishlaydi.
"""
import os
import sys
import asyncio
import logging

import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, WebAppInfo
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from django.conf import settings

from apps.users.models import User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message):
    tg_user = message.from_user

    user, created = await asyncio.to_thread(
        _get_or_create_user, tg_user.id, tg_user.first_name, tg_user.last_name
    )

    builder = InlineKeyboardBuilder()
    builder.button(
        text="Xizmatlarni ko'rish",
        web_app=WebAppInfo(url=settings.WEBAPP_URL),
    )

    greeting = "Xush kelibsiz" if created else "Qaytganingizdan xursandmiz"

    await message.answer(
        f"<b>{greeting}, {tg_user.first_name}!</b>\n\n"
        f"<b>Qumqo'rg'on Ustalar</b> platformasiga xush kelibsiz.\n"
        f"Bu yerda elektrik, santexnik, kafelchi va boshqa ustalarni topishingiz mumkin.\n\n"
        f"Quyidagi tugmani bosib xizmatlarni ko'ring",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )


def _get_or_create_user(tg_id: int, first_name: str, last_name: str | None) -> tuple:
    full_name = f"{first_name} {last_name or ''}".strip()
    user, created = User.objects.get_or_create(
        telegram_id=tg_id,
        defaults={
            'username': f'tg_{tg_id}',
            'full_name': full_name,
        }
    )
    return user, created


@dp.callback_query(F.data.startswith("order_"))
async def handle_order_action(callback: CallbackQuery):
    """Buyurtmani botdan qabul/rad qilish."""
    parts = callback.data.split("_")
    if len(parts) < 3:
        await callback.answer("Noto'g'ri buyruq")
        return

    action = parts[1]
    order_id = int(parts[2])

    from apps.orders.models import Order

    def _update_order():
        try:
            order = Order.objects.get(pk=order_id)
        except Order.DoesNotExist:
            return None, "not_found"

        if action == "accept":
            order.status = Order.Status.ACCEPTED
            order.save(update_fields=['status'])
            return order, "accepted"
        elif action == "reject":
            order.status = Order.Status.CANCELLED
            order.save(update_fields=['status'])
            return order, "rejected"
        elif action == "complete":
            order.status = Order.Status.COMPLETED
            order.save(update_fields=['status'])
            mp = getattr(order.master, 'master_profile', None)
            if mp:
                mp.completed_orders += 1
                mp.save(update_fields=['completed_orders'])
            return order, "completed"
        return None, "unknown"

    order, result = await asyncio.to_thread(_update_order)

    status_msgs = {
        "accepted": "Buyurtma qabul qilindi!",
        "rejected": "Buyurtma rad etildi.",
        "completed": "Buyurtma bajarildi deb belgilandi!",
        "not_found": "Buyurtma topilmadi.",
        "unknown": "Noma'lum amal.",
    }
    await callback.answer(status_msgs.get(result, ""))

    if order and result in ("accepted", "rejected", "completed"):
        try:
            client_msg = {
                "accepted": f"Buyurtmangiz #{order.pk} qabul qilindi! Usta tez orada bog'lanadi.",
                "rejected": f"Afsuski, buyurtmangiz #{order.pk} rad etildi.",
                "completed": f"Buyurtmangiz #{order.pk} muvaffaqiyatli bajarildi!",
            }
            await bot.send_message(
                chat_id=order.client.telegram_id,
                text=f"<b>Buyurtma #{order.pk}</b>\n\n{client_msg[result]}",
                parse_mode="HTML",
            )
        except Exception as e:
            logger.error(f"Client notification failed: {e}")

    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)


async def send_notification_to_master(master_telegram_id: int, order_text: str):
    """Yangi buyurtma haqida ustaga xabar yuborish."""
    try:
        builder = InlineKeyboardBuilder()

        import re
        order_id_match = re.search(r'#(\d+)', order_text)
        if order_id_match:
            oid = order_id_match.group(1)
        else:
            from apps.orders.models import Order
            last = await asyncio.to_thread(lambda: Order.objects.order_by('-id').first())
            oid = str(last.pk) if last else "0"

        builder.button(text="Qabul qilish", callback_data=f"order_accept_{oid}")
        builder.button(text="Rad etish", callback_data=f"order_reject_{oid}")
        builder.adjust(2)

        await bot.send_message(
            chat_id=master_telegram_id,
            text=(
                f"<b>Yangi buyurtma!</b>\n\n"
                f"{order_text}\n\n"
                f"Qabul qilasizmi?"
            ),
            parse_mode="HTML",
            reply_markup=builder.as_markup(),
        )
    except Exception as e:
        logger.error(f"Xabar yuborib bo'lmadi (TG ID: {master_telegram_id}): {e}")


async def main():
    logger.info("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
