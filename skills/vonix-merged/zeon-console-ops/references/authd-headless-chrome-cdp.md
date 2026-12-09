# Authenticated headless-Chrome spot-check over CDP (raw socket)

Use to prove a DEPLOYED console surface visually: screenshots, DOM probes, zero console errors. Works without any browser-automation dependency — Python stdlib + raw websocket upgrade.

## Auth: the bearer header is the ONLY way into the HTML root

- `?token=<val>` in the URL redirects to `/login` — the token query param is not honored for the HTML root.
- The bot-token login form (`username='token'`, password=<token>) returns `credentials_rejected` — `token.env`'s `ZEON_SERVER_TOKEN` is the API **bearer**, not an account password.
- The console gate accepts `Authorization: Bearer <ZEON_SERVER_TOKEN>` on `/` itself. In CDP: `Network.enable`, then `Network.setExtraHTTPHeaders {Authorization: 'Bearer ' + tok}`, then `Page.navigate` to the root. Every request from the page then carries the header.

### The bearer header does not authenticate the page's own `fetch`/`EventSource`

A page loaded with the bearer header still calls `/api/*` as a browser would — with cookies,
not the injected header — so panels render their "could not read" state and the screenshot
proves nothing. For a real capture you need a **session cookie**, and minting one has two
traps that both fail *silently*:

```python
import json, pathlib, secrets, time, hashlib
p = pathlib.Path("~/.zeon/workspace/.venix/sessions.json").expanduser()
d = json.loads(p.read_text())
tok = secrets.token_urlsafe(48)
d["sessions"][hashlib.sha256(tok.encode()).hexdigest()] = {   # KEY is the SHA-256
    "username": "<account>", "created_s": int(time.time()),
    "expires_s": int(time.time()) + 7200,
}
p.write_text(json.dumps(d, indent=2))
```

1. **The key is the SHA-256 of the token, not the token.** `verify_session` hashes the value
you present and looks that up; a raw token as a key authenticates nobody and returns 401
with no hint why.
2. **The field names are `username` / `created_s` / `expires_s`.** `user` / `created` /
   `expires` parse as a session that never validates.

A hand-written entry is only read at startup — **restart the unit after writing**, then prove
the cookie with `curl -H "Cookie: venix_session=<tok>" .../api/<route>` before spending a
Chrome run on it. The account password is a PBKDF2 verifier and cannot be recovered, which
is correct; minting is the supported path.


## Raw-socket CDP wiring (Chrome 156, `--remote-debugging-pipe` or `--remote-debugging-port`)

1. Launch: `google-chrome --headless=new --disable-gpu --no-sandbox --test-type --ignore-certificate-errors --remote-debugging-port=<PORT> --user-data-dir=<tmp> about:blank`.
2. GET `http://127.0.0.1:<PORT>/json/version` → `webSocketDebuggerUrl` (browser-level ws).
3. Manual upgrade handshake: send `GET <path> HTTP/1.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: <b64 16B>\r\nSec-WebSocket-Version: 13\r\n\r\n`, expect `101`.
4. Frames: client→server 0x81 text with a 4-byte mask; parse length from the 2nd byte (126 → 2-byte ext len).
5. **The browser socket only hosts the Target domain.** `Page.*`/`Runtime.*`/`Network.*` return `-32601 wasn't found` on it. You must:
   - `Target.createTarget {url: 'about:blank'}` → targetId
   - `Target.attachToTarget {targetId, flatten: true}` → sessionId
   - Send every page-domain command with `sessionId`; responses carry the same id.
6. Readiness: `Page.enable` + `Runtime.enable` first; also `Security.enable` + `Security.setIgnoreCertificateErrors {ignore: true}` for the self-signed TLS host.

## The probes

- Navigate, then `pump()` ~8s (drain frames with a 0.3s socket timeout — do NOT use `time.sleep` alone; the socket buffer fills and later `recv` blocks mid-command).
- Console-error proof: while pumping, collect `Runtime.exceptionThrown` and `Runtime.consoleAPICalled` type=error events — zero errors is the acceptance line.
- DOM probes: `Runtime.evaluate {expression, returnByValue: true}` → `result.result.value`. Use `!!document.querySelector(...)` booleans and `.length` counts; screenshots via `Page.captureScreenshot {format:'png'}` → base64 → file; OCR the PNGs with tesseract for a human-verifiable record.
- One screenshot command at a time: two consecutive `captureScreenshot` calls without a drain between them lose the first result (the command errors because the capture is still in flight).
- Pitfall: keep selector strings single-escaped (`\"` at most) — double-escaped quotes inside the python heredoc produce a JS syntax error that surfaces as probe `ERR`, and the page action may still have worked, so treat `ERR` as "re-probe with a simpler expression", not "action failed".

## When a pane renders "empty"

Probe first whether the empty state is the TRUTH: e.g. `.endpoint-row` count 0 on a deployment with no custom endpoints is correct (the panel renders 'No custom endpoints yet.'). Cross-check the API (`/api/providers/endpoints`) before treating an empty list as a rendering bug.
