# CyberGhost VPN — Recon hisobot

**Dastur:** CyberGhost (YesWeHack)
**Skoup:** `cyberghost.com`, `cyberghost.app`, `*.cyberghostvpn.com`, `*.cyberghost.com`,
`https://api.cyberghostvpn.com`, VPN serverlar (rasmiy app orqali), brauzer/mobil/desktop ilovalar.
**Sana:** 2026-09-04
**Rejim:** passiv OSINT + kam hajmli qo'lda tekshiruv (dastur qoidasi: avtomatik skaner / katta trafik **taqiqlangan**).
**Majburiy UA:** ` -BugBounty-CyberGhost--31337 `

> ⚠️ Qoidalar: DoS yo'q, mass-scanner yo'q, user data'ga tegilmaydi, PII report'da yashiriladi,
> rate-limit/brute-force/captcha bypass — non-qualifying. VPN server report'iga app IP screenshot shart.

## Attack surface — 90 ta noyob subdomen (crt.sh, passiv)

Toʻliq roʻyxat: `subdomains/passive.txt`. Qualifying vuln sinflari boʻyicha tasnif:

### Auth / account (bosh nishon — IDOR, auth bypass, priv-esc, business logic)
- `my.cyberghostvpn.com` — **jonli**, `301 → /login`. Account dashboard.
- `account.cyberghostvpn.com` — `301 → my.`
- `api.jwks.cyberghostvpn.com`, `staging.api.jwks.cyberghostvpn.com` — **JWKS** (JWT imzo kalitlari) → JWT alg confusion / kid injection tekshirish.
- `auth0-test.cyberghostvpn.com`, `auth0-test-heroku.cyberghostvpn.com` — Auth0 test (bu muhitdan 000).

### API (IDOR / BOLA, JWT, mass-assignment, business logic)
- `api.cyberghostvpn.com`, `api2.`, `v2-api.` (403), `beta-v2-api.` (404), `rest.`, `updater-api.` (403)
- `dev-api.`, `staging-api.`, `beta-api.` — dev/staging API (koʻpincha zaifroq auth).

### Toʻlov / biznes-logika (narx manipulyatsiya, trial/refund abuse, order IDOR, checkout open-redirect)
- `payment.` (302→www), `dev-payment.` (000), `store.`, `estore.`, `offer.` (**200**), `pro.`, `pro2.`

### Updater / download (⭐ YUQORI: "remote silent installation" va "MITM → RCE" — qualifying!)
- `updater-api.cyberghostvpn.com` (403) — desktop app yangilanish API.
- `download.cyberghostvpn.com` (403) — installer yuklab olish.

### Redirect / marketing (open redirect)
- `links.cyberghostvpn.com` — `303` redirect servis (oddiy paramlar ishlamadi; real token format kerak).
- `offer.`, `banners.`, `advertiser.`

### Dev / staging / admin / monitoring (exposed secret, debug, misconfig — PoC bilan qualifying)
- `staging-adminv2.`, `server-mgmt.`, `pserver-mgmt.`, `server-mgmt-dev/staging.`
- `kibana-zabbix.`, `www-zabbix.`, `zabbix2.`, `api-zabbix.`, `mon.`, `mon-tools.`,
  `prometheus-debug-api.`, `lbfeed-prometheus1/2.`, `pgraphs.`, `log.`
- `dev-www.`, `dev-blog.`, `dev-accountv2.`, `beta-*`, `test.`, `testing-*`, `cyberstaging.`
- `testbucket.cyberghostvpn.com` — S3-uslubidagi bucket nomi → ochiq bucket tekshirish.

### Boshqa
- `cyberghost.app`, `dns-leak.cyberghost.app`, `dns-test.cyberghost.app`
- `docs.apiv1.`, `docs.apiv2.` — API hujjatlari (endpoint xaritasi uchun).

## Jonli hostlar (qo'lda probe, majburiy UA — `hosts/probe.txt`)

| Host | Kod | Izoh |
|------|-----|------|
| `my.cyberghostvpn.com` | 301→/login | Account app |
| `account.` | 301→my. | |
| `offer.` | **200** | Jonli kontent |
| `links.` | 303 | Redirect servis |
| `v2-api.` / `updater-api.` / `download.` | 403 | Bor, Cloudflare WAF |
| `api.`/`api2.`/`rest.`/`payment.`/`dev-api.`/`staging-api.` | 302→http://www | Redirect |

Barchasi **Cloudflare** ortida. Dev/staging/admin/monitoring hostlar bu datacenter IP'dan
000 qaytardi (Cloudflare bloki yoki internal-only) — o'z IP'ingizdan qayta tekshiring.

## Tez tekshiruv natijalari (unauthenticated)
- **CORS**: `api/api2/v2-api/rest/updater-api/my/offer` — `evil` origin aks etmadi → CORS misconfig **yo'q**.
- **Open redirect** `links.`: oddiy paramlar ishlamadi → real link token formati kerak.

## Xulosa — keyingi qadam
Eng qimmatli qualifying buglar **autentifikatsiyalangan** (IDOR/priv-esc/business-logic/auth-bypass).
Ular YWH-alias akkount + o'z IP/UA bilan qo'lda test qilinadi. To'liq reja: `attack_plan.md`.
