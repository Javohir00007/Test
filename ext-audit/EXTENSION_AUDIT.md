# CyberGhost — Chrome Extension statik audit

**Sana:** 2026-09-04 · **Rejim:** statik (kod o'qish, target'ga trafik yo'q)

Chrome Web Store'da "CyberGhost" nomli **ikkita** extension topildi. Ular tubdan farq qiladi.

---

## 1. `ffbkglfijbcbgblgflchnbphjdllaogb` — ASL (skoupda) ✅
Rasmiy `cyberghostvpn.com/download/chrome-vpn` aynan shunga ulaydi. Author: "CyberGhost". v10.0.0, MV3.

### Manifest
- `permissions`: storage, tabs, proxy · `host_permissions`: `<all_urls>`
- CSP: `script-src 'self'; object-src 'self'` — **qattiq, yaxshi** (eval/inline yo'q).
- `web_accessible_resources`: faqat `images/*`, `fonts/*` — xavfsiz.
- ⚠️ `externally_connectable.matches: ["<all_urls>"]` — har qanday sayt xabar yubora oladi.

### Tekshirilgan va RAD ETILGAN (false leads)
| Gumon | Natija |
|-------|--------|
| `externally_connectable <all_urls>` orqali tashqi saytdan boshqaruv | **`onMessageExternal` handleri YO'Q** — faqat ichki `onMessage`. Content-script ham yo'q. Tashqi xabar hech qayerga bormaydi → **ekspluatatsiya yo'q**. Bu faqat over-broad e'lon (hardening). |
| Remote config / proxy poisoning | Server ro'yxati **bundle ichida** (`assets/server_list.json`), remote'dan olinmaydi → buzib bo'lmaydi. |
| S3 `cg-extension.s3-eu-west-1.amazonaws.com` ochiq/yozib bo'ladigan | Listing **AccessDenied**. Faqat `imgs/banner_*.png` (rasm) uchun ishlatiladi, config/kod emas. |
| `eval` / `innerHTML` / `document.write` DOM XSS | Topilmadi. |
| Hardcoded secret / API key | Topilmadi (analytics: rudderstack — normal). |

### Xulosa (asl extension)
Statik o'tishda **qualifying zaiflik topilmadi.** Yagona e'tiborli nuqta —
`externally_connectable: <all_urls>` haddan tashqari keng, **lekin** unga mos tashqi handler
yo'qligi uchun ekspluatatsiya qilib bo'lmaydi. Dastur qoidasi bo'yicha PoC'siz best-practice
**non-qualifying** — shuning uchun buni report qilishdan foyda yo'q (yopiladi).

**Keyingi (dinamik) qadam sizga:** extension'ni yuklab, popup (React) ilovasini ishga tushirib,
xabar oqimlari va DOM'ni Burp/DevTools bilan ko'rish. Statik tomondan toza.

---

## 2. `diojakiakigacjdbijiodjopopbdfocl` — SOXTA / IMPERSONATOR ⚠️ (skoupdan TASHQARI)
"CyberGhost Vpn" nomini o'g'irlagan, lekin **CyberGhost aktivi EMAS**:
- Butun brauzer trafigini begona proksiga yo'naltiradi: `PROXY_LINK: ge.svayzinter.space`,
  `PREMIUM_LINK: https://svayzinter.space` — bu CyberGhost domeni emas.
- `proxy` ruxsati bilan `fixed_servers` → qurbonning barcha HTTPS trafigi begona server orqali = **MITM**.

### Nima qilish kerak
- Bu **CyberGhost bounty skoupiga kirmaydi** (ularning aktivi emas) → bounty reward bermaydi.
- Lekin real xavf: foydalanuvchilarni MITM qiluvchi soxta "CyberGhost". Buni **Google Chrome Web Store abuse**
  ga va CyberGhost'ga brand-abuse sifatida xabar qilish mumkin (bounty emas, mas'uliyatli oshkoralik).

---

## Umumiy xulosa
- **Asl** extension statik tomondan mustahkam — tez g'alaba yo'q.
- Bounty'dagi asosiy qiymat hamon **authenticated web/API** (`my.`/`api.` — IDOR/priv-esc/JWT) va
  **updater → RCE** (P1) tomonda, ular sizning muhitingizda test qilinadi.
- Soxta extension — alohida, skoupdan tashqari, lekin real xavf.
