"""Pipecat ovozli suhbat pipeline'i.

Oqim: Twilio audio -> VAD -> STT (Azure) -> LLM (Claude) -> TTS -> Twilio.
Pipecat barge-in (gapni bo'lish), VAD va past kechikishni o'zi boshqaradi —
aynan shu narsalar suhbatni tabiiy (odamdek) qiladi.

Eslatma: Pipecat API versiyalar orasida biroz farq qiladi. Bu kod
pipecat-ai >= 0.0.60 uchun yozilgan. O'rnatilgan versiyangizga qarab
import yo'llarini moslashtirishingiz kerak bo'lishi mumkin.
"""
from __future__ import annotations

from loguru import logger

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext
from pipecat.serializers.twilio import TwilioFrameSerializer
from pipecat.services.anthropic.llm import AnthropicLLMService
from pipecat.services.azure.stt import AzureSTTService
from pipecat.services.azure.tts import AzureTTSService
from pipecat.transports.network.fastapi_websocket import (
    FastAPIWebsocketParams,
    FastAPIWebsocketTransport,
)

from voicebot.config import AZURE_VOICES, settings
from voicebot.prompts import greeting, system_prompt


def _build_tts(language: str):
    """Tilga mos TTS xizmatini quradi.

    ElevenLabs kaliti bo'lsa (sifatliroq, ayniqsa rus tilida) — undan,
    aks holda Azure neyron ovozidan foydalanamiz (o'zbek tilini ham qo'llaydi).
    """
    if settings.use_elevenlabs():
        from pipecat.services.elevenlabs.tts import ElevenLabsTTSService

        logger.info("TTS: ElevenLabs")
        return ElevenLabsTTSService(
            api_key=settings.elevenlabs_api_key,
            voice_id=settings.elevenlabs_voice_id,
            model="eleven_multilingual_v2",
        )

    voice = AZURE_VOICES.get(language, AZURE_VOICES["uz"])
    logger.info(f"TTS: Azure ({voice})")
    return AzureTTSService(
        api_key=settings.azure_speech_api_key,
        region=settings.azure_speech_region,
        voice=voice,
    )


async def run_bot(websocket, stream_sid: str, call_sid: str) -> None:
    """Bitta qo'ng'iroq uchun suhbat pipeline'ini ishga tushiradi."""
    language = settings.default_language

    # --- Transport: Twilio Media Stream (μ-law 8kHz) <-> Pipecat ---
    serializer = TwilioFrameSerializer(
        stream_sid=stream_sid,
        call_sid=call_sid,
        account_sid=settings.twilio_account_sid,
        auth_token=settings.twilio_auth_token,
    )
    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            add_wav_header=False,
            # VAD — kim qachon gapirayotganini aniqlaydi (barge-in uchun ham kerak)
            vad_analyzer=SileroVADAnalyzer(),
            serializer=serializer,
        ),
    )

    # --- STT: Azure, ikki tilni avtomatik aniqlash (uz + ru) ---
    stt = AzureSTTService(
        api_key=settings.azure_speech_api_key,
        region=settings.azure_speech_region,
        language="ru-RU" if language == "ru" else "uz-UZ",
    )

    # --- LLM: Claude ---
    llm = AnthropicLLMService(
        api_key=settings.anthropic_api_key,
        model=settings.anthropic_model,
    )

    # --- TTS: Azure yoki ElevenLabs ---
    tts = _build_tts(language)

    # --- Suhbat konteksti ---
    messages = [{"role": "system", "content": system_prompt(language)}]
    context = OpenAILLMContext(messages)
    context_aggregator = llm.create_context_aggregator(context)

    pipeline = Pipeline(
        [
            transport.input(),          # Twilio'dan audio
            stt,                        # ovoz -> matn
            context_aggregator.user(),  # foydalanuvchi gapini kontekstga qo'shish
            llm,                        # Claude javobi
            tts,                        # matn -> ovoz
            transport.output(),         # Twilio'ga audio
            context_aggregator.assistant(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            allow_interruptions=True,   # barge-in: foydalanuvchi gapirsa AI to'xtaydi
            enable_metrics=True,
        ),
    )

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        # Qo'ng'iroq ulanishi bilan AI birinchi salomlashadi.
        messages.append({"role": "system", "content": f"Mijozga shunday salom ber: {greeting(language)}"})
        await task.queue_frames([context_aggregator.user().get_context_frame()])

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Mijoz uzildi")
        await task.cancel()

    runner = PipelineRunner(handle_sigint=False)
    await runner.run(task)
