"""FastAPI server — Twilio webhook va WebSocket media stream.

Ikki endpoint:
  POST /twiml           -> Twilio'ga "audio oqimini WebSocket'ga ulang" deydi (TwiML)
  WS   /ws              -> Twilio audio oqimini qabul qiladi, bot.py'ga uzatadi
"""
import json
import sys

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from loguru import logger

# src/ ni import yo'liga qo'shamiz
sys.path.insert(0, "src")

from voicebot.bot import run_bot  # noqa: E402
from voicebot.config import settings  # noqa: E402

app = FastAPI(title="UZ/RU Call Center Voice AI")


@app.get("/health")
async def health():
    missing = settings.validate()
    return {"status": "ok" if not missing else "missing_keys", "missing": missing}


@app.post("/twiml")
async def twiml():
    """Twilio qo'ng'iroqni shu yerga yuboradi. Biz unga audio oqimini
    WebSocket'imizga ulashni buyuramiz."""
    host = settings.public_host or "localhost"
    ws_url = f"wss://{host}/ws"
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="{ws_url}" />
  </Connect>
</Response>"""
    return HTMLResponse(content=xml, media_type="application/xml")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("Twilio WebSocket ulandi")

    # Twilio dastlabki ikki xabar yuboradi: "connected" va "start".
    # "start" ichida streamSid va callSid bo'ladi — bot uchun kerak.
    try:
        await websocket.receive_text()  # "connected"
        start_msg = json.loads(await websocket.receive_text())  # "start"
        stream_sid = start_msg["start"]["streamSid"]
        call_sid = start_msg["start"]["callSid"]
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
    logger.info(f"Server ishga tushyapti: http://{settings.host}:{settings.port}")
    uvicorn.run(app, host=settings.host, port=settings.port)
