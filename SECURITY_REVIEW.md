# Security Review — UZ/RU Call Center Voice AI

Scope: the FastAPI + Pipecat + Twilio scaffold in this repository
(`server.py`, `src/voicebot/`). Reviewed for exploitable weaknesses an
attacker could reach once the service is exposed publicly (via ngrok or a
domain, as the README instructs).

## Threat model

The service exposes three public endpoints that Twilio is meant to call:

| Endpoint | What it does | Cost of an unauthenticated hit |
|----------|--------------|--------------------------------|
| `POST /twiml` | Returns TwiML telling Twilio to open a media stream | Low on its own |
| `WS /ws` | Accepts an audio stream and runs the Pipecat pipeline | **High** — each connection bills Anthropic (LLM) + Azure (STT/TTS) per second |
| `GET /health` | Reports which API keys are missing | Info disclosure (low) |

Twilio media-stream connections carry no built-in per-connection secret, so
the burden is on the application to verify that a caller is really Twilio.
Before this review, nothing did.

## Findings

### 1. Unauthenticated `/ws` → API-cost abuse / financial DoS — **High** (fixed)

`websocket_endpoint` called `websocket.accept()` and then `run_bot()` for
anyone who connected and sent two JSON frames. There was no origin check, no
signature, no token, and no rate limit. An attacker who learned the public
URL could open many WebSocket connections, feed audio/text, and drive Claude +
Azure indefinitely — running up the operator's bill and exhausting
connections. This is the most serious issue.

**Fix:** `/ws` now (when `TWILIO_AUTH_TOKEN` is configured) requires:
- the `start` frame's `accountSid` to equal the configured Twilio account SID, and
- a valid, unexpired, HMAC-signed stream token (see finding 2) bound to the
  call's `callSid`, delivered as a Twilio `<Stream>` `<Parameter>`.

Invalid connections are closed with WebSocket code `1008` before any paid API
is touched. See `server.py` and `src/voicebot/security.py`.

### 2. Missing Twilio webhook signature validation on `/twiml` — **Medium** (fixed)

`/twiml` accepted any POST and returned TwiML. Without validating
`X-Twilio-Signature`, an attacker could hit the webhook directly. Combined
with finding 1, it also meant the whole request chain was unauthenticated.

**Fix:** `/twiml` now validates `X-Twilio-Signature` using the Twilio
algorithm (HMAC-SHA1 over the full URL + sorted form params, base64,
constant-time compare) and returns `403` on mismatch. It then mints a
short-lived (5 min) token bound to the `CallSid` and embeds it in the
`<Stream>` so `/ws` can authenticate the resulting connection.

### 3. Unescaped values interpolated into TwiML XML — **Low** (fixed)

The stream URL was interpolated into XML with an f-string. Values are
operator-controlled today, but string-building XML is fragile. All attribute
values are now escaped with `xml.sax.saxutils.quoteattr`.

### 4. Fragile `start`-frame parsing on `/ws` — **Low** (fixed)

`start_msg["start"]["streamSid"]` would raise `KeyError`/`TypeError` on a
malformed frame (swallowed by the broad `except`). Parsing now validates the
shape and rejects malformed frames explicitly with code `1008`.

## Notes / accepted risk (not code-changed)

- **`HOST=0.0.0.0` default** — binds all interfaces. Expected for a
  container behind a proxy; keep it firewalled to Twilio + your ingress.
- **No rate limiting** — the auth in findings 1–2 removes the unauthenticated
  abuse path; add per-IP limits at the ingress/proxy for defense in depth.
- **Unpinned dependencies (`>=`)** — reproducibility and supply-chain risk.
  Consider a lockfile (`pip-compile` / `uv lock`) and periodic CVE scanning
  (`pip-audit`) so a vulnerable transitive dependency can't slip in silently.
- **`GET /health`** — reports missing key *names* only, not values; low risk.
  Restrict it to internal networks if you prefer.

## Dev-mode behavior

All auth checks are gated on `TWILIO_AUTH_TOKEN` being set. Without it (the
bare scaffold / local dev), checks are skipped so the project still runs, and
`server.py` logs a clear warning at startup. **Set `TWILIO_AUTH_TOKEN` before
exposing the service publicly.**

## Tests

`tests/test_security.py` covers token round-trip, call-SID binding,
expiry, tampering, wrong-secret rejection, malformed input, dev-mode
bypass, and Twilio signature validation — all offline (no keys, no network).
