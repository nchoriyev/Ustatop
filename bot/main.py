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
from aiogram.types import Message, WebAppInfo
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
    """Foydalanuvchini bazaga saqlash va xush kelibsiz xabari."""
    tg_user = message.from_user

    user, created = await asyncio.to_thread(
        _get_or_create_user, tg_user.id, tg_user.first_name, tg_user.last_name
    )

    builder = InlineKeyboardBuilder()
    builder.button(
        text="🔍 Xizmatlarni ko'rish",
        web_app=WebAppInfo(url=settings.WEBAPP_URL),
    )

    greeting = "Xush kelibsiz" if created else "Qaytganingizdan xursandmiz"

    await message.answer(
        f"👋 {greeting}, <b>{tg_user.first_name}</b>!\n\n"
        f"🏘 <b>Qumqo'rg'on Ustalar</b> platformasiga xush kelibsiz.\n"
        f"Bu yerda elektrik, santexnik, kafelchi va boshqa ustalarni topishingiz mumkin.\n\n"
        f"Quyidagi tugmani bosib xizmatlarni ko'ring 👇",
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


async def send_notification_to_master(master_telegram_id: int, order_text: str):
    """Yangi buyurtma haqida ustaga xabar yuborish."""
    try:
        await bot.send_message(
            chat_id=master_telegram_id,
            text=(
                f"📬 <b>Yangi buyurtma!</b>\n\n"
                f"{order_text}\n\n"
                f"Batafsil ko'rish uchun ilovaga kiring."
            ),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Xabar yuborib bo'lmadi (TG ID: {master_telegram_id}): {e}")


async def main():
    logger.info("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
