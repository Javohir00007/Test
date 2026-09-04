"""Xavfsizlik yordamchilari testlari (kalitlarsiz, tarmoqsiz ishlaydi)."""
import base64
import hashlib
import hmac
import sys

sys.path.insert(0, "src")

from voicebot import security  # noqa: E402
from voicebot.config import settings  # noqa: E402


def _set_auth_token(monkeypatch, value: str) -> None:
    monkeypatch.setattr(settings, "twilio_auth_token", value)


# --- Dev rejimi: auth token yo'q bo'lsa tekshiruvlar o'tkazib yuboriladi ---

def test_dev_mode_allows_everything(monkeypatch):
    _set_auth_token(monkeypatch, "")
    assert security.auth_enabled() is False
    assert security.validate_twilio_signature("https://x/twiml", {}, None) is True
    assert security.verify_stream_token("CA123", None) is True


# --- Stream token: yaratish va tekshirish ---

def test_valid_token_round_trip(monkeypatch):
    _set_auth_token(monkeypatch, "secret-token")
    token = security.mint_stream_token("CA123")
    assert security.verify_stream_token("CA123", token) is True


def test_token_bound_to_call_sid(monkeypatch):
    _set_auth_token(monkeypatch, "secret-token")
    token = security.mint_stream_token("CA123")
    # Boshqa qo'ng'iroq uchun ishlamasin.
    assert security.verify_stream_token("CA999", token) is False


def test_expired_token_rejected(monkeypatch):
    _set_auth_token(monkeypatch, "secret-token")
    token = security.mint_stream_token("CA123", ttl=-1)
    assert security.verify_stream_token("CA123", token) is False


def test_tampered_token_rejected(monkeypatch):
    _set_auth_token(monkeypatch, "secret-token")
    token = security.mint_stream_token("CA123")
    exp, _ = token.split(".", 1)
    forged = f"{exp}.{'0' * 64}"
    assert security.verify_stream_token("CA123", forged) is False


def test_malformed_token_rejected(monkeypatch):
    _set_auth_token(monkeypatch, "secret-token")
    for bad in ["", "no-dot", "notanumber.sig", None]:
        assert security.verify_stream_token("CA123", bad) is False


def test_token_signed_with_different_secret_rejected(monkeypatch):
    _set_auth_token(monkeypatch, "secret-A")
    token = security.mint_stream_token("CA123")
    _set_auth_token(monkeypatch, "secret-B")
    assert security.verify_stream_token("CA123", token) is False


# --- Twilio imzosi ---

def _twilio_signature(token: str, url: str, params: dict) -> str:
    data = url + "".join(f"{k}{params[k]}" for k in sorted(params))
    digest = hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def test_valid_twilio_signature(monkeypatch):
    _set_auth_token(monkeypatch, "auth-tok")
    url = "https://example.com/twiml"
    params = {"CallSid": "CA123", "From": "+998901112233"}
    sig = _twilio_signature("auth-tok", url, params)
    assert security.validate_twilio_signature(url, params, sig) is True


def test_invalid_twilio_signature_rejected(monkeypatch):
    _set_auth_token(monkeypatch, "auth-tok")
    url = "https://example.com/twiml"
    params = {"CallSid": "CA123"}
    assert security.validate_twilio_signature(url, params, "wrong-signature") is False
    assert security.validate_twilio_signature(url, params, None) is False
