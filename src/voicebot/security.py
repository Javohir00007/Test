"""Twilio webhook xavfsizligi — imzo tekshirish va stream token.

Muammo: `/twiml` va `/ws` endpointlari ochiq (public) — Twilio ularga
ulanadi, lekin standart holatda *kim ulanayotganini* hech narsa tekshirmaydi.
`/ws` har bir ulanish uchun Anthropic + Azure API'larini ishlatadi (har soniya
puli bor), shuning uchun tekshirilmagan ulanish "moliyaviy DoS" (bill'ni
oshirib yuborish) va suiiste'molga olib keladi.

Bu modul ikki qatlam himoya beradi:
  1. `validate_twilio_signature` — `/twiml` ga kelgan so'rov haqiqatan
     Twilio'dan ekanini `X-Twilio-Signature` orqali tasdiqlaydi.
  2. `mint_stream_token` / `verify_stream_token` — `/twiml` qisqa muddatli,
     imzolangan token yaratadi va uni `<Stream>` parametri sifatida uzatadi;
     `/ws` esa shu tokenni tekshiradi. Shunday qilib `/ws` ga faqat biz
     boshlagan qo'ng'iroq ulana oladi.

Har ikki tekshiruv `TWILIO_AUTH_TOKEN` mavjud bo'lgandagina ishlaydi. Kalit
sozlanmagan bo'lsa (lokal dev / skelet holati) tekshiruv o'tkazib yuboriladi,
shunda repo kalitlarsiz ham ishlab turadi — lekin bu holat log'da ogohlantirish
sifatida ko'rsatiladi (server.py).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time

from voicebot.config import settings

# Stream token qancha vaqt amal qiladi (soniya). Qo'ng'iroq boshlanishiga yetadi.
STREAM_TOKEN_TTL = 300


def auth_enabled() -> bool:
    """Auth token sozlangan bo'lsagina tekshiruvlar faollashadi."""
    return bool(settings.twilio_auth_token)


def validate_twilio_signature(url: str, params: dict[str, str], signature: str | None) -> bool:
    """Twilio `X-Twilio-Signature` sarlavhasini tekshiradi.

    Twilio algoritmi (form-encoded POST uchun): to'liq URL'ga POST
    parametrlarini kalit bo'yicha saralab `key+value` ko'rinishida ulaymiz,
    HMAC-SHA1 (kalit = auth_token) hisoblaymiz, base64 qilamiz va kelgan
    imzo bilan (doimiy vaqtda) solishtiramiz.

    Auth token yo'q bo'lsa dev rejimi deb hisoblanadi -> True.
    """
    if not auth_enabled():
        return True
    if not signature:
        return False

    data = url + "".join(f"{key}{params[key]}" for key in sorted(params))
    digest = hmac.new(
        settings.twilio_auth_token.encode("utf-8"),
        data.encode("utf-8"),
        hashlib.sha1,
    ).digest()
    expected = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(expected, signature)


def mint_stream_token(call_sid: str, ttl: int = STREAM_TOKEN_TTL) -> str:
    """`call_sid` ga bog'langan, muddati chegaralangan imzolangan token yaratadi.

    Format: "<exp>.<hex-hmac-sha256>". Kalit = auth_token.
    """
    secret = settings.twilio_auth_token or "dev"
    exp = int(time.time()) + ttl
    sig = _sign(secret, call_sid, exp)
    return f"{exp}.{sig}"


def verify_stream_token(call_sid: str, token: str | None) -> bool:
    """`/ws` da kelgan tokenni tekshiradi: imzo to'g'ri va muddati o'tmagan.

    Auth token yo'q bo'lsa dev rejimi deb hisoblanadi -> True.
    """
    if not auth_enabled():
        return True
    if not token:
        return False

    try:
        exp_str, sig = token.split(".", 1)
        exp = int(exp_str)
    except (ValueError, AttributeError):
        return False

    if exp < int(time.time()):
        return False

    expected = _sign(settings.twilio_auth_token, call_sid, exp)
    return hmac.compare_digest(expected, sig)


def _sign(secret: str, call_sid: str, exp: int) -> str:
    msg = f"{call_sid}.{exp}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
