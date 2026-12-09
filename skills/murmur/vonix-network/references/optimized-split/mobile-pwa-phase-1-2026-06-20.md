# Mobile / PWA (Phase 1, 2026-06-20)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

All three public surfaces ship as installable PWAs. Admin and disadmin are **intentionally NOT mobile-targeted** — desktop-only.

| Subdomain | Manifest | Service worker | Notes |
|---|---|---|---|
| `vonix.network` | `/manifest.webmanifest` | `/sw.js` (NetworkFirst HTML, CacheFirst `/_astro/`, `/assets/`, `/icons/`) | Astro static; rebuilt via `cd /var/www/VonixNetworkHome-v13-work && PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build` |
| `social.vonix.network` | `/manifest.webmanifest` | `/sw.js` (StaleWhileRevalidate `/pages/*.html`, `/css/*`, `/js/*`, `/vendor/*`; bypasses `/api/`, `/socket.io/`, `/uploadedimages/`, `/uploads/`) | nginx serves directly; no build |
| `messenger.vonix.network` | `/messenger-manifest.webmanifest` | shares social's `/sw.js` (extended with `push` + `notificationclick` below the `// === MESSENGER PUSH HANDLERS APPEND BELOW ===` marker) | Web-push end-to-end |

**SW cache busting:** every `sw.js` has a `SW_VERSION` constant. Bump it on every functional change (`v1-2026-06-20` → `v2-...`) so old caches drop on `activate`. nginx serves `sw.js` with `Cache-Control: no-store` is NOT set automatically — Cloudflare may cache, but browsers re-check SW byte-equality on every navigation per the standard, so version-keyed cache names are enough.

**Icons (shared across all three):** `/icons/icon-192.png`, `/icons/icon-512.png`, `/icons/icon-maskable-512.png`, `/icons/apple-touch-icon.png`, `/icons/badge-72.png`. Generated from `/var/www/VenaryService/public/assets/logo.png` via ImageMagick `convert` with `#0a0716` background; maskable variant has 80% safe area for Android adaptive icons. Same five files are duplicated under `/var/www/VonixNetworkHome-v13-work/public/icons/`.

**File perms gotcha:** `/var/www/VonixNetworkHome-v13-work/dist/` artifacts default to mode 600 (root). nginx (www-data) cannot read them, returning 403. Fix: `sudo chmod -R a+rX /var/www/VonixNetworkHome-v13-work/dist` after each build. Venary's node process reads root-owned files fine, so files under `/var/www/VenaryService/public/` don't have this problem.

### Web push (messenger DMs)

VAPID keys live in `/etc/venary.env` as `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`. **Never read or echo them.** The public key is browser-safe and exposed via `GET /api/push/vapid-public-key` (no auth, 1-day cache header).

**Backend pieces:**
- `server/services/push.js` — `sendToUser(userId, payload)`, `publicKey()`, `isReady()`. Sends parallel `web-push` notifications, marks subscriptions revoked on 404/410.
- `server/modules/push/index.js` mounted at `/api/push`:
  - `GET /vapid-public-key` (returns `{ key }`)
  - `POST /subscribe` (auth req'd; body `{ endpoint, keys:{ p256dh, auth } }`; upserts by endpoint — re-binds user_id if a shared device logs in as a different user)
  - `POST /unsubscribe` (auth req'd; body `{ endpoint }`; marks `revoked=TRUE`)
  - `GET /me` (auth req'd; returns `{ subscribed, count }`)
- DB table `push_subscriptions(id BIGSERIAL, user_id TEXT REFERENCES users(id) ON DELETE CASCADE, endpoint TEXT UNIQUE, p256dh, auth, user_agent, created_at, last_seen_at, revoked)`. Migration `016_push_subscriptions.sql`. **`user_id` is TEXT not BIGINT** — `users.id` is TEXT in this schema (`u_...` prefix from `utils.id()`).
- Messenger fan-out in `server/modules/messenger/index.js` POST `/conversations/:id/messages` right after `emitToConversation(..., 'messenger:message:new', ...)` — calls `push.sendToUser(r.user_id, ...)` for each member where `realtime.isOnline(r.user_id) === false` AND `messenger_user_settings.notifications_enabled` is TRUE (default). Best-effort: try/catch so push failures never poison the send response.

**Frontend pieces:**
- `public/js/messenger/push.js` — exports `registerServiceWorker`, `maybePromptForPush`, `requestAndSubscribe`. `requestAndSubscribe({ getAuthToken })` calls `Notification.requestPermission()` then `pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: <vapid> })` then POSTs to `/api/push/subscribe`.
- `public/js/messenger/app.js` wires an in-app banner ("Enable notifications so you hear new messages even when this tab is closed") gated on `state.user` + `Notification.permission === 'default'` + `localStorage.venary_push_dismissed !== '1'`. **Never** cold-call `requestPermission()` without a user gesture.

**iOS pitfall:** web push only works on iOS 16.4+ AND only when the PWA is installed to the home screen. Documented; accepted as a Phase-1 limitation.

### Mobile-login endpoint

`POST /api/auth/mobile-login` — token-only login for mobile/PWA shells. Body `{ username, password, totp_code?, device_name? }`. Returns either `{ token, user }` or `{ two_factor_required, pre_token, user_id }` (when TOTP enabled and no inline `totp_code`).

Differences from `/api/auth/login`:
- **No `Set-Cookie`** — mobile clients store the token themselves.
- **`mobile: true` claim** in the JWT payload (admin tokens still capped at 2h via `signAdminToken`; regular users get 30d via `signToken(..., { expiresIn: '30d' })`).
- **Optional `device_name`** (max 64 chars) recorded in the JWT — wiring for a future "logged-in devices" revocation UI.
- **Inline `totp_code`** to skip the two-step pre_token dance on mobile.

Forward-compat with a Phase-2 Capacitor wrapper (uses same endpoint, just stores the token in native secure storage instead of localStorage).

### Social SPA mobile chrome

Already structurally present pre-Phase-1: `#mobile-header`, `#mobile-bottom-nav`, `#mobile-drawer`, swap at `@media (max-width: 900px)` in `public/css/components/nav.css`. Phase-1 polish:
- Bottom-nav trimmed to exactly 5 slots per state (logged-in: Home/Forum/Friends/Notifications/More; guest: Home/Forum/Sign in/Search/More). Drawer holds overflow (Games, Profile, theme picker, admin shield).
- Safe-area insets: `padding-top: calc(56px + env(safe-area-inset-top))`, `padding-bottom: calc(64px + env(safe-area-inset-bottom))` on `#page-container` ≤900px.
- `min-height: 100dvh` on `#app` (replaces `100vh` to handle iOS URL-bar resize).
- 44×44 touch targets on `#mobile-bottom-nav .nav-link` and `#mobile-header .icon-btn`.
- `.nav-link.is-active` styled with `var(--accent, #c084fc)` + underline indicator. Router already toggles the class.
- Search icon in `#mobile-header` between brand and Messages.
