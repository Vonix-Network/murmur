# Tecton production-readiness surfaces (email, CSP, legal, landing motion)

Session-proven implementation patterns for the "make it launch-ready" surfaces.
All were built on the MAIN thread (batch delegation was failing provider-auth).
Every one shipped `tsc --noEmit` + full `next build` (dashboard) and/or
`cargo build` + `cargo test` clean before commit.

---

## 1. Email transport + password reset (control-plane)

**Transport selection is a process-global, additive module — do NOT widen `AppState`.**
Adding a field to `AppState` ripples through every module that constructs it.
Instead put the mailer behind a `OnceLock` selected from env at first use:

- `control-plane/src/email/mod.rs`: `Mailer` trait + two impls.
  - `SmtpMailer::from_env()` — real delivery via the `lettre` crate
    (`lettre = { version="0.11", default-features=false, features=["smtp-transport","rustls-tls","builder","tokio1-rustls-tls"] }`),
    built from `SMTP_HOST/PORT/USER/PASS/FROM`. Uses `SmtpTransport::starttls_relay(host).port(port)`.
  - `NoopMailer` — logs **recipient + subject ONLY**, never the token/link/body.
    Selected when `SMTP_HOST` is unset (dev/self-host).
  - `mailer()` picks SMTP if `SMTP_HOST` present, else Noop, via `OnceLock<Box<dyn Mailer>>`.
- **Token is a capability: never log it.** It appears ONLY inside the email body/link.
  Best-effort send: a transport failure is `tracing::warn!`'d (no token) and swallowed,
  because the request handler must stay enumeration-safe (always 200).
- `PUBLIC_BASE_URL` builds links (defaults to `https://agents.vonix.network`).
- Wire `send_verification()` into `signup` after the verification token is minted.

**Password-reset flow (mirror `email_verification_tokens` exactly):**
- Migration `password_reset_tokens` (bigserial id, user_id FK, `token_hash bytea UNIQUE`,
  `expires_at`, `consumed_at`), 1-hour expiry, `IF NOT EXISTS` guards. NO tenant scope
  (keyed on user, written via admin pool like sessions/verification).
- `POST /auth/password-reset/request` — **ALWAYS returns 200** (enumeration-safe).
  Rate-limit on `(IP, email)` via the SAME `auth_rate_limiter()` used by login/signup,
  BEFORE any DB work. Look up user; on hit, mint token + `email::send_password_reset`;
  on miss/error, still 200.
- `POST /auth/password-reset/confirm` — atomically consume the token with a single
  `UPDATE ... SET consumed_at=now() WHERE token_hash=$1 AND consumed_at IS NULL AND expires_at>now() RETURNING user_id`
  (single-use + expiry enforced in one statement; 0 rows → 400). Then set new Argon2id
  hash via the existing `hash_password()`, **revoke ALL sessions**
  (`UPDATE sessions SET revoked=true WHERE user_id=$1`), and void other outstanding reset tokens.
- Reuse the existing helpers: `generate_session_token()`, `hash_session_token()`,
  `hash_password()`, `password_acceptable()`, `ClientIp`, `rate_key()`.
- **Prove the token lifecycle LIVE** on the loopback PG (see the postgres-test-container
  recipe): insert a valid + an expired token, then confirm valid→`UPDATE 1`,
  same-token-again→`UPDATE 0` (single-use), expired→`UPDATE 0`.

## 2. Security headers / CSP (dashboard, Next.js)

Apply via `next.config.mjs` `async headers()` returning a `source:'/:path*'` block —
self-contained, no nginx dependency, ships with the standalone build.

**Working CSP for Next App Router + MUI/Emotion (do not tighten blindly):**
```
default-src 'self';
script-src 'self' 'unsafe-inline';   # Next injects an inline hydration bootstrap
style-src 'self' 'unsafe-inline';    # MUI/Emotion inject inline styles
img-src 'self' data: blob:;
font-src 'self' data:;
connect-src 'self';                  # same-origin /api proxy
frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none';
upgrade-insecure-requests
```
- `'unsafe-inline'` on script/style is REQUIRED here — a nonce-based policy needs
  middleware and is a follow-up. `'unsafe-eval'` is intentionally absent.
- Also set: locked-down `Permissions-Policy` (camera/mic/geo/usb/payment=()),
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: strict-origin-when-cross-origin`,
  `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`.
- **Validate LIVE, not just by reading config:** `next build` → `next start -p <port>` →
  `curl -sI http://127.0.0.1:<port>/` and `/login` to confirm headers present, THEN
  `curl -s .../login | grep -oE 'Tectonic|__next|_next/static'` to confirm the app
  still renders under the policy (no CSP-blocked hydration).
- `.well-known/security.txt` (RFC 9116) goes in `dashboard/public/.well-known/security.txt`.

## 3. Legal / trust page family (dashboard)

The existing `components/LegalPage.tsx` takes `title/updated/intro/sections[]`.
Extend it (additively) with two optional props rather than forking:
- `banner?: string` → renders an `Alert severity="warning"` ("template — review by counsel").
- `LegalSection.table?: {columns, rows}` → renders an MUI `<Table>` (used by /subprocessors).
Then each page is a thin `page.tsx` calling `<LegalPage .../>`:
- `/legal/acceptable-use`, `/legal/dpa`, `/legal/cookies`, `/legal/subprocessors`
  (all with the counsel banner), and `/security` (NO banner — it describes REAL
  implemented controls, so it's truthful: RLS, Argon2id, envelope encryption,
  hashed tokens, HSTS). Link them all from the `Marketing.tsx` `FOOTER_COLS`.

## 4. Landing-site motion primitives (marketing)

`components/LandingMotion.tsx` — reusable, CSS/MUI + IntersectionObserver only
(no framer-motion / GSAP), all **reduced-motion safe** via the existing
`usePrefersReducedMotion()` from `components/ui.tsx`:
- `Reveal` — scroll-reveal (fade + `translateY`), `delay` prop to cascade siblings.
- `KineticHeadline` — splits text into words/chars that stagger in on view; renders
  the full string as `aria-label` with the visual spans `aria-hidden` (AT reads it once);
  optional `highlight` phrase rendered with the amber molten gradient text-clip.
- `Marquee` — infinite horizontal scroll (duplicated track, `@keyframes translateX -50%`),
  pauses on hover, degrades to a static centered row on reduced-motion.
- `CountUp` — `requestAnimationFrame` easeOutCubic count-up fired by an
  `IntersectionObserver`; starts at 0 in the DOM (verify via `browser_find`, not just vision).
- `MagmaGlow` (single drifting amber radial per viewport) + `Watermark` (giant "TECTON"
  wordmark divider, ~6% amber, slow scroll parallax).
Shared `useInView()` hook: fires once, falls back to visible when `IntersectionObserver`
is undefined (SSR safety).

**The landing was already structurally complete but static** — the "rebuild entire
landing site" ask was really a MOTION + missing-signature-sections pass (integration
marquee, animated stats band, TECTON watermark divider), not a from-scratch rewrite.
Read the current `dashboard/src/app/page.tsx` first; wrap existing sections in `Reveal`,
swap the static hero H1 for `KineticHeadline`, add the three new bands. Copy stays LOCKED
from BRAND-NARRATIVE.md.

**Visual QA:** boot in mock mode (`NEXT_PUBLIC_USE_MOCK=1`), inject a session by
LOGGING IN through the mock form (localStorage injection via `browser_console(expression)`
is blocked by the browser-safety gate), then `browser_vision` the hero. The bar is the
vision verdict reading "premium / intentionally designed", not "vibe-coded".
