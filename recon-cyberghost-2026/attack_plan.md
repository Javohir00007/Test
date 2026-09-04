# CyberGhost — Prioritized Attack Plan (qo'lda test playbook)

Har bir nishon → qualifying vuln sinfi → **aniq qo'lda qadamlar**. Barchasi dastur qoidalariga mos:
avtomatik skaner yo'q, kam hajmli, DoS yo'q, user data'ga tegilmaydi.

**Har bir so'rovga qo'shing:** `User-Agent: ... -BugBounty-CyberGhost--31337 `
**Akkount:** YWH-alias bilan 7-kunlik trial (Android/iOS) yoki 14/45-kunlik money-back.
**Test o'z IP/muhitingizdan** — bu cloud IP emas (Cloudflare uni bloklaydi + bounty declared IP talab qiladi).

---

## P1 — updater-api.cyberghostvpn.com ⭐ (eng yuqori impact)
**Nega:** Dasturda **"Remote silent installation of any app"** va **"Arbitrary code execution / silent
installation by staging MITM"** aynan qualifying (Critical → $1,250). Desktop updater = klassik RCE vektori.

**Qo'lda qadamlar (o'z mashinangizda desktop app + Burp/mitmproxy bilan):**
1. Windows/macOS/Linux app'ni o'rnat, updater trafigini ushla (`updater-api` ga so'rov).
2. Update manifestini ko'r: qanday format (JSON/XML), qaysi URL'dan binar yuklanadi, versiya qanday tanlanadi.
3. **Imzo/yaxlitlik tekshiruvi bormi?** Manifestni MITM qilib o'zgartir:
   - binar URL'ni o'zingiznikiga almashtir → app tekshirmasdan yuklab, ishga tushiradimi? → **RCE**.
   - versiya raqamini oshirib, imzosiz/boshqa binar ber → qabul qiladimi?
4. Yuklab olish **HTTP** (https emas) bo'lsa yoki sertifikat pinning yo'q bo'lsa → MITM → RCE.
5. PoC: o'zgartirilgan manifest + zararsiz "binar" (masalan `calc`/`touch`) ishga tushgani screenshot.

> Eslatma: SSL-pinning/anti-debug **yo'qligining o'zi** non-qualifying. Faqat u **haqiqiy RCE/silent-install**ga
> olib borsa qualifying. Shuning uchun to'liq exploit zanjirini ko'rsat.

---

## P2 — my.cyberghostvpn.com + api.cyberghostvpn.com (IDOR / auth bypass / business logic)
**Nega:** Account app + API — IDOR/BOLA va privilege escalation eng ko'p mukofot beradigan sinf.

**Qadamlar (2 ta trial akkount oching — A va B):**
1. A akkount bilan login, Burp'da barcha API chaqiruvlarini yig'.
2. **IDOR/BOLA:** har bir `GET/POST /.../{id|uuid|subscriptionId|deviceId}` da A ning ID'sini
   B ning ID'siga almashtir → B ning ma'lumoti keladimi? (faqat *o'z* test akkountlaringiz orasida).
   - subscription, invoices/payment history, devices, connection logs, profile.
3. **Privilege escalation:** trial akkount admin/pro-only endpointga kira oladimi?
   javob'dagi `role`/`plan`/`isPro` maydonini o'zgartirib (mass-assignment) profilni yangila.
4. **Auth bypass:** parolsiz/eskirgan token, `PATCH /me` bilan boshqa email, 2FA bosqichini o'tkazib yuborish.
5. **Business logic:** trial → pro'ga to'lovsiz o'tish, money-back'ni takror abuse, device-limitни aylanib o'tish.

**PoC:** so'rov/javob juftligi, ikki akkount ID'si (PII yashirilgan), impact tavsifi.

---

## P3 — JWT / api.jwks.cyberghostvpn.com (auth bypass)
**Nega:** JWKS endpoint bor → JWT-asosli auth. JWT xatolari to'g'ridan-to'g'ri auth bypass / priv-esc.

**Qadamlar:**
1. Login token (JWT) ni ol, `header.payload.signature` ni dekod qil.
2. **alg=none**: imzoni olib tashlab `{"alg":"none"}` bilan yubor → qabul qilinadimi?
3. **alg confusion (RS256→HS256)**: public key (JWKS'dan) ni HMAC siri sifatida ishlatib qayta imzola.
4. **kid injection**: `kid` ni path traversal / SQLi bilan almashtir (`../../dev/null`, `' OR 1--`).
5. `sub`/`role`/`plan` claim'ni o'zgartirib priv-esc.

---

## P4 — payment / store / estore / offer (business logic, order IDOR, checkout redirect)
1. Checkout oqimini ushla: narx/miqdor/valyuta client'dan kelayaptimi? → **narx manipulyatsiya**.
2. Kupon/promo kodini takror qo'llash, salbiy miqdor, valyuta almashtirish.
3. `orderId`/`invoiceId` IDOR → boshqa order (o'z test akkountlaring).
4. Checkout `return_url`/`redirect_url`/`success_url` paramida **open redirect** → to'lov oqimida ishonchli.

---

## P5 — Open redirect: links.cyberghostvpn.com
1. Real marketing email/link'dan `links.` formatini ol (masalan `/c/<token>`, `/ss/<id>`).
2. Token/pathni tashqi domenga yo'naltirishga urин: `//evil.example`, `https:evil.example`,
   `https://cyberghostvpn.com.evil.example`, `/\evil.example`.
3. Ochiq redirect → phishing impact bilan report.

---

## P6 — dev / staging / admin / monitoring (exposed secret, debug, misconfig — PoC bilan)
> Bu muhitdan 000 qaytardi — **o'z IP'ingizdan** qayta tekshiring (Cloudflare datacenter blokidan bo'lishi mumkin).
- `staging-adminv2.`, `server-mgmt*.` — admin panel, default/debug sahifa, auth bypass.
- `kibana-zabbix.`, `prometheus-debug-api.`, `mon*.`, `*zabbix*` — ochiq monitoring (auth'siz kirish → PoC bilan).
- `testbucket.cyberghostvpn.com` — ochiq S3 bucket (list/read) tekshir.
- `dev-*`, `beta-*`, `testing-*` — debug endpoint, `.env`/`.git` fosh, exposed secret (impact PoC bilan).

---

## P7 — Brauzer extension (Chrome/Firefox) va desktop app — statik tahlil (men to'liq yordam beraman)
> Bu qismda avtomat skaner yoki target trafik kerak emas — **men artefaktni to'liq audit qilaman**.
1. Extension'ni yuklab, `.crx`/`.xpi` ni ochib (`unzip`) manbani ber → men tahlil qilaman:
   - `manifest.json` ruxsatlari, `content_security_policy`, ochiq API kalitlari.
   - `chrome.runtime.onMessageExternal` / postMessage — tashqi sayt extension'ga buyruq bera oladimi?
   - background/content-script'da DOM XSS, `eval`, `innerHTML`.
2. Desktop app'dan: update mexanizmi, local IPC/named-pipe, world-writable path → local priv-esc.

---

## Ustuvorlik (impact × ehtimol × oson)
1. **P1 updater → RCE/silent-install** (Critical, $1,250) — eng katta.
2. **P2 IDOR/priv-esc/business-logic** (`my.`/`api.`) — eng ko'p reward beradi, autentifikatsiyalangan.
3. **P3 JWT auth bypass** — JWKS bor, oz urinishda katta natija.
4. **P4 payment business-logic** — narx/order manipulyatsiya.
5. **P7 extension statik audit** — men darrov qila olaman (artefakt bering).
6. **P5/P6** — open redirect, dev/staging fosh (PoC bilan).

## Doim yodda
- Har so'rovda majburiy UA. Faqat **o'z test akkountlaringiz** orasida IDOR. User data o'qilmaydi/o'zgartirilmaydi.
- PII screenshot/payloadda yashiriladi. DoS/mass-scanner yo'q. VPN server report'iga app IP screenshot shart.
- Har topilma report'i: tavsif + user/system impact + remediation + PoC (payload/kod/qadam).
