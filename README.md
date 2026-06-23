# Uzbek + Russian Voice AI (Call Center)

Telefon orqali **o'zbek va rus tillarida** odam bilan tabiiy suhbat qura oladigan
ovozli AI agenti. Maqsad — qo'ng'iroq qilgan odam suhbatdoshi sun'iy intellekt
ekanini sezmasligi.

Bu repozitoriya **ishlaydigan skelet (starter)** — siz API kalitlarini
qo'shishingiz bilan haqiqiy qo'ng'iroqlarni qabul qila boshlaydi.

---

## 1. Avval ochiq gaplashamiz: "odam ekanini ajrata olmaslik" qanchalik real?

Bu eng muhim qism. Texnologiyaning hozirgi holatini soxtalashtirmayman:

| Komponent | Rus tili | O'zbek tili |
|-----------|----------|-------------|
| **STT** (ovozni matnga) | A'lo (Azure, Yandex, Deepgram) | Yaxshi (Azure `uz-UZ`, Yandex) |
| **LLM** (suhbat aqli) | A'lo (Claude) | A'lo (Claude o'zbekchani yaxshi biladi) |
| **TTS** (matnni ovozga) | A'lo, deyarli odamdek (ElevenLabs, Azure) | **Asosiy to'siq** shu yerda |

**Xulosa:**
- **Rus tilida** — to'g'ri sozlamalar bilan ko'p odamlar farqni sezmaydi. Real.
- **O'zbek tilida** — TTS ovozlar sifati hali rus/ingliz darajasida emas. Azure'da
  `uz-UZ-MadinaNeural` va `uz-UZ-SardorNeural` neyron ovozlari bor va ular juda
  yaxshi, lekin uzoq suhbatda diqqatli odam "biroz sun'iy" ekanini sezishi mumkin.
  "100% farqlab bo'lmaydigan" emas, lekin "tabiiy va ishonchli" — ha, erishsa bo'ladi.

Bu loyiha provayderlarni **almashtiriladigan** qilib qurilgan: o'zbek TTS yaxshilangani
sayin (yoki o'z ovozingizni ElevenLabs'da klonlasangiz) sifat oshib boraveradi.

---

## 2. Arxitektura

```
  Qo'ng'iroq (telefon)
        │
        ▼
   Twilio (PSTN ↔ WebSocket Media Stream)
        │  (audio oqimi, μ-law 8kHz)
        ▼
   server.py  (FastAPI, WebSocket)
        │
        ▼
   ┌─────────────── Pipecat pipeline (bot.py) ───────────────┐
   │                                                         │
   │  VAD (Silero)  →  STT (Azure: uz/ru)  →  LLM (Claude)   │
   │       ▲                                       │         │
   │       │  barge-in (gapni bo'lish)             ▼         │
   │       └──────────────  TTS (Azure/ElevenLabs) ◀─────────┘
   │                                                         │
   └─────────────────────────────────────────────────────────┘
        │
        ▼
   Twilio → qo'ng'iroq qilgan odam ovozni eshitadi
```

**Tabiiylik uchun kalit jihatlar (pipeline'da yechilgan):**
- **Past kechikish (latency)** — oqim (streaming) STT→LLM→TTS, ~1 soniyagacha javob.
- **Barge-in** — foydalanuvchi gapirsa, AI o'z gapini to'xtatadi (odamdek).
- **VAD** — kim qachon gapirayotganini aniqlash.
- **Tabiiy nutq uslubi** — system prompt qisqa, og'zaki, "robotcha bo'lmagan"
  javoblar berishga majburlaydi (`src/voicebot/prompts/`).

---

## 3. Texnologiya tanlovi (default)

| Vazifa | Default provayder | Sababi | Almashtirsa bo'ladi |
|--------|-------------------|--------|---------------------|
| Telefoniya | **Twilio** Media Streams | Keng tarqalgan, hujjatlari yaxshi | Telnyx, Vonage, yoki lokal SIP (Asterisk/FreeSWITCH) |
| STT | **Azure Speech** | `uz-UZ` va `ru-RU` ikkalasini ham qo'llaydi | Deepgram (ru kuchli), Yandex SpeechKit |
| LLM | **Claude** (`claude-fable-5`) | O'zbek+rus tushunadi, suhbat aqli | — |
| TTS | **Azure** (uz+ru) / **ElevenLabs** (ru sifatliroq) | Azure'da nativ o'zbek ovozi bor | Yandex, Play.ht |

> **Eslatma:** O'zbekistondagi raqamlar uchun Twilio'da cheklov bo'lishi mumkin.
> Lokal SIP provayder kerak bo'lsa, telefoniya qatlamini almashtirish kerak bo'ladi
> (loyiha buni qo'llab-quvvatlaydigan qilib tuzilgan).

---

## 4. O'rnatish

```bash
# 1. Python 3.11+ kerak
python -m venv .venv && source .venv/bin/activate

# 2. Kutubxonalar
pip install -r requirements.txt

# 3. Kalitlarni sozlash
cp .env.example .env
#   .env faylini ochib API kalitlaringizni qo'ying
```

Kerakli kalitlar (`.env`):
- `ANTHROPIC_API_KEY` — Claude uchun (console.anthropic.com)
- `AZURE_SPEECH_API_KEY` + `AZURE_SPEECH_REGION` — STT va TTS uchun
- `TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` — telefoniya uchun
- (ixtiyoriy) `ELEVENLABS_API_KEY` — sifatliroq rus ovozi uchun

---

## 5. Ishga tushirish

```bash
# Serverni ishga tushiring
python server.py

# Boshqa terminalda internetga ochish (Twilio webhook uchun)
ngrok http 8080
```

Keyin Twilio raqamingiz sozlamalarida **Voice webhook** ni quyidagiga qo'ying:
`https://<ngrok-url>/twiml`

Endi shu raqamga qo'ng'iroq qiling — AI javob beradi.

---

## 6. Til tanlash (uz/ru)

`src/voicebot/config.py` da `DEFAULT_LANGUAGE` ni o'zgartiring (`uz` yoki `ru`).
STT avtomatik ikki tilni aniqlashga sozlangan; TTS ovozi tanlangan tilga qarab
o'zgaradi. Suhbat o'rtasida tilni almashtirish mantiqini `bot.py` da kengaytirsa
bo'ladi.

---

## 7. Keyingi qadamlar (sifatni oshirish)

1. **Ovoz klonlash** — o'zingizning yoki professional diktor ovozini ElevenLabs'da
   klonlab, eng tabiiy natija oling (ayniqsa rus tili uchun).
2. **Promptni sozlash** — `prompts/` ichida call center ssenariysi, qo'ng'iroq
   maqsadi, qanday gapirishini moslang.
3. **Ttest** — `tests/` ga suhbat ssenariylari qo'shing.
4. **Latency optimizatsiya** — provayderlarni eng yaqin regionda tanlang.

---

## Litsenziya / mas'uliyat

Ovozli AI'dan foydalanganda mahalliy qonunlarga rioya qiling. Ko'p hududlarda
qo'ng'iroq qilingan odamga **suhbatdosh AI ekanini ma'lum qilish** talab etiladi.
Buni promptdan va ssenariydan qasddan yashirish ba'zi yurisdiksiyalarda noqonuniy.
