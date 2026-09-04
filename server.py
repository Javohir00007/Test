"""FastAPI server — Twilio webhook va WebSocket media stream.

Ikki endpoint:
  POST /twiml           -> Twilio'ga "audio oqimini WebSocket'ga ulang" deydi (TwiML)
  WS   /ws              -> Twilio audio oqimini qabul qiladi, bot.py'ga uzatadi

Xavfsizlik: har ikki endpoint ochiq (public). Shuning uchun:
  * /twiml — Twilio imzosi (X-Twilio-Signature) tekshiriladi.
  * /twiml — qisqa muddatli, imzolangan token yaratib <Stream> ga qo'shadi.
  * /ws    — shu token va Twilio accountSid tekshiriladi.
Bu tekshiruvlar TWILIO_AUTH_TOKEN sozlanganda faollashadi (voicebot.security).
"""
import json
import sys
from xml.sax.saxutils import quoteattr

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from loguru import logger

# src/ ni import yo'liga qo'shamiz
sys.path.insert(0, "src")

from voicebot.bot import run_bot  # noqa: E402
from voicebot.config import settings  # noqa: E402
from voicebot import security  # noqa: E402

app = FastAPI(title="UZ/RU Call Center Voice AI")


@app.get("/health")
async def health():
    missing = settings.validate()
    return {"status": "ok" if not missing else "missing_keys", "missing": missing}


@app.post("/twiml")
async def twiml(request: Request):
    """Twilio qo'ng'iroqni shu yerga yuboradi. Biz unga audio oqimini
    WebSocket'imizga ulashni buyuramiz.

    So'rov haqiqatan Twilio'dan ekanini imzo orqali tekshiramiz, so'ng
    shu qo'ng'iroqqa bog'langan qisqa muddatli token yaratib <Stream> ga
    qo'shamiz — /ws faqat shu tokenni qabul qiladi.
    """
    form = dict(await request.form())

    # 1) Twilio imzosini tekshirish. Twilio to'liq (public) URL bo'yicha imzolaydi.
    scheme = "https" if settings.public_host else request.url.scheme
    public_url = (
        f"{scheme}://{settings.public_host}/twiml"
        if settings.public_host
        else str(request.url)
    )
    signature = request.headers.get("X-Twilio-Signature")
    if not security.validate_twilio_signature(public_url, form, signature):
        logger.warning("Rad etildi: yaroqsiz Twilio imzosi (/twiml)")
        return HTMLResponse(content="Forbidden", status_code=403)

    call_sid = form.get("CallSid", "")
    token = security.mint_stream_token(call_sid)

    host = settings.public_host or "localhost"
    ws_url = f"wss://{host}/ws"
    # Barcha atributlarni XML uchun to'g'ri qochiramiz (injection'dan himoya).
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url={quoteattr(ws_url)}>
      <Parameter name="token" value={quoteattr(token)} />
    </Stream>
  </Connect>
</Response>"""
    return HTMLResponse(content=xml, media_type="application/xml")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("Twilio WebSocket ulandi")

    # Twilio dastlabki ikki xabar yuboradi: "connected" va "start".
    # "start" ichida streamSid, callSid, accountSid va customParameters bo'ladi.
    try:
        await websocket.receive_text()  # "connected"
        start_msg = json.loads(await websocket.receive_text())  # "start"
        start = start_msg.get("start")
        if not isinstance(start, dict):
            logger.warning("Rad etildi: 'start' xabari noto'g'ri (/ws)")
            await websocket.close(code=1008)
            return

        stream_sid = start.get("streamSid")
        call_sid = start.get("callSid")
        account_sid = start.get("accountSid")
        token = (start.get("customParameters") or {}).get("token")

        if not stream_sid or not call_sid:
            logger.warning("Rad etildi: streamSid/callSid yetishmayapti (/ws)")
            await websocket.close(code=1008)
            return

        # Auth: accountSid biznikiga mos kelsin va token yaroqli bo'lsin.
        # (Tekshiruvlar TWILIO_AUTH_TOKEN sozlanganda ishlaydi.)
        if security.auth_enabled():
            if account_sid != settings.twilio_account_sid:
                logger.warning("Rad etildi: notanish accountSid (/ws)")
                await websocket.close(code=1008)
                return
            if not security.verify_stream_token(call_sid, token):
                logger.warning("Rad etildi: yaroqsiz yoki muddati o'tgan token (/ws)")
                await websocket.close(code=1008)
                return

        logger.info(f"Qo'ng'iroq boshlandi: call={call_sid}")
        await run_bot(websocket, stream_sid, call_sid)
    except WebSocketDisconnect:
        logger.info("WebSocket uzildi")
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Bot xatosi: {e}")


if __name__ == "__main__":
    missing = settings.validate()
    if missing:
        logger.warning(f"Diqqat — yetishmayotgan kalitlar: {', '.join(missing)}")
        logger.warning("Server baribir ishga tushadi, lekin qo'ng'iroqlar ishlamaydi.")
    if not security.auth_enabled():
        logger.warning(
            "TWILIO_AUTH_TOKEN sozlanmagan — /twiml va /ws himoyasi O'CHIQ "
            "(faqat lokal dev uchun). Ishlab chiqarishda tokenni sozlang."
        )
    logger.info(f"Server ishga tushyapti: http://{settings.host}:{settings.port}")
    uvicorn.run(app, host=settings.host, port=settings.port)
