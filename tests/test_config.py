"""Asosiy konfiguratsiya va prompt testlari (kalitlarsiz ishlaydi)."""
import sys

sys.path.insert(0, "src")

from voicebot.config import AZURE_VOICES, Settings  # noqa: E402
from voicebot.prompts import greeting, system_prompt  # noqa: E402


def test_voices_exist_for_both_languages():
    assert "uz" in AZURE_VOICES
    assert "ru" in AZURE_VOICES


def test_system_prompt_switches_language():
    uz = system_prompt("uz")
    ru = system_prompt("ru")
    assert uz != ru
    # O'zbekcha promptda o'zbekcha kalit so'z bo'lishi kerak
    assert "call-markaz" in uz
    # Ruscha promptda ruscha
    assert "call-центра" in ru


def test_greeting_switches_language():
    assert greeting("uz") != greeting("ru")
    assert "Assalomu" in greeting("uz")


def test_validate_reports_missing_keys():
    s = Settings(anthropic_api_key="", azure_speech_api_key="")
    missing = s.validate()
    assert "ANTHROPIC_API_KEY" in missing
    assert "AZURE_SPEECH_API_KEY" in missing


def test_use_elevenlabs_requires_both_key_and_voice():
    assert Settings(elevenlabs_api_key="x", elevenlabs_voice_id="").use_elevenlabs() is False
    assert Settings(elevenlabs_api_key="x", elevenlabs_voice_id="y").use_elevenlabs() is True
