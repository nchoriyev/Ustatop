"""Telegram Web App initData tekshirish moduli."""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qs, unquote

from django.conf import settings


def verify_telegram_init_data(init_data: str, bot_token: str = None) -> dict | None:
    """
    Telegram WebApp initData ni tekshiradi.
    Agar ma'lumot haqiqiy bo'lsa, user dict qaytaradi, aks holda None.
    """
    if not init_data:
        return None

    token = bot_token or settings.TELEGRAM_BOT_TOKEN
    if not token:
        return None

    try:
        parsed = parse_qs(init_data)
        received_hash = parsed.get('hash', [None])[0]
        if not received_hash:
            return None

        data_check_pairs = []
        for key_val in init_data.split('&'):
            key = key_val.split('=')[0]
            if key != 'hash':
                data_check_pairs.append(key_val)
        data_check_pairs.sort()
        data_check_string = '\n'.join(data_check_pairs)

        secret_key = hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            return None

        auth_date = int(parsed.get('auth_date', [0])[0])
        if time.time() - auth_date > 86400:
            return None

        user_data = parsed.get('user', [None])[0]
        if user_data:
            return json.loads(unquote(user_data))
        return None

    except (ValueError, KeyError, json.JSONDecodeError):
        return None
