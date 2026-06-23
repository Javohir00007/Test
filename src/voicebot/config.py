"""Konfiguratsiya — barcha sozlamalar va kalitlar shu yerda."""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


# Til -> Azure neyron ovozi xaritasi.
# Tabiiyroq ovoz kerak bo'lsa shu yerni o'zgartiring.
AZURE_VOICES = {
    "uz": "uz-UZ-MadinaNeural",   # ayol ovozi (yoki uz-UZ-SardorNeural)
    "ru": "ru-RU-SvetlanaNeural",  # ayol ovozi (yoki ru-RU-DmitryNeural)
}

# Azure STT avtomatik aniqlash uchun nomzod tillar.
STT_CANDIDATE_LANGUAGES = ["uz-UZ", "ru-RU"]


@dataclass
class Settings:
    # --- LLM ---
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-fable-5")

    # --- Azure Speech (STT + TTS) ---
    azure_speech_api_key: str = os.getenv("AZURE_SPEECH_API_KEY", "")
    azure_speech_region: str = os.getenv("AZURE_SPEECH_REGION", "eastus")

    # --- Twilio ---
    twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")

    # --- ElevenLabs (ixtiyoriy) ---
    elevenlabs_api_key: str = os.getenv("ELEVENLABS_API_KEY", "")
    elevenlabs_voice_id: str = os.getenv("ELEVENLABS_VOICE_ID", "")

    # --- Server ---
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8080"))
    public_host: str = os.getenv("PUBLIC_HOST", "")

    # --- Suhbat ---
    # Boshlang'ich til: "uz" yoki "ru"
    default_language: str = os.getenv("DEFAULT_LANGUAGE", "uz")

    def use_elevenlabs(self) -> bool:
        """ElevenLabs kaliti bo'lsa, undan TTS uchun foydalanamiz."""
        return bool(self.elevenlabs_api_key and self.elevenlabs_voice_id)

    def validate(self) -> list[str]:
        """Yetishmayotgan majburiy kalitlarni qaytaradi."""
        missing = []
        if not self.anthropic_api_key:
            missing.append("ANTHROPIC_API_KEY")
        if not self.azure_speech_api_key:
            missing.append("AZURE_SPEECH_API_KEY")
        return missing


settings = Settings()
