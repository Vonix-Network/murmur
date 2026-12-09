# The console's auth, credentials and voice

Design contracts for the Agent Zeon console (`crates/zion-server/assets/`) and the
server routes behind it. Read this when touching sign-in, API keys, the microphone,
or session lifetime.

## The microphone needs a secure origin — this is a browser rule, not a bug

`navigator.mediaDevices.getUserMedia` is only exposed in a **secure context**:
`https://`, `http://localhost`, or `http://127.0.0.1`. A LAN address such as
`http://192.168.0.103:8788` is not one, however private the network is.

What makes this expensive to diagnose is the *shape* of the failure:

| | https / localhost | `http://<LAN-ip>` |
|---|---|---|
| `window.isSecureContext` | `true` | `false` |
| `navigator.mediaDevices` | object | **`undefined`** |
| `getUserMedia(...)` | a live audio track | `TypeError` |
| `window.SpeechRecognition` | present | present |

So a feature check that only tests `window.SpeechRecognition` reports "ready" on an
origin where recording is impossible, and the button does nothing with no error.
Check `isSecureContext`, and check `!!navigator.mediaDevices` — not just the
constructor.

### Measuring it in one browser, both ways

Run the same headless Chromium against the https and the http port. The flags matter:

```
--headless=new --no-sandbox
--use-fake-device-for-media-stream     # a synthetic audio source
--use-fake-ui-for-media-stream         # auto-grant, so a denial is a real denial
--ignore-certificate-errors            # the server's cert is self-signed
--remote-debugging-port=<free port> --remote-allow-origins=*
```

Evaluate inside the page (via `Runtime.evaluate` with `awaitPromise`):

```js
({ secure: window.isSecureContext,
   hasMedia: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) })
// then actually open a stream and count tracks, then stop them
```

Keep the plain-http run as the **control**. `secure:true, granted:true, tracks:1`
on one port and `secure:false, hasMedia:false` on the other is the evidence that the
scheme is the cause; the https pass alone proves only that the machine has a mic.

## TLS termination

The server wraps its own listener, so no proxy is required:

| Variable | Meaning |
|---|---|
| `ZEON_TLS_CERT` | PEM chain, leaf first |
| `ZEON_TLS_KEY` | PEM private key (PKCS#8, RSA or SEC1) |

- **Neither set** → plain HTTP. Correct for loopback, where `http://localhost` is
  already a secure context.
- **Half a pair** → startup error. Never a silent downgrade to cleartext; an operator
  who set a certificate asked for TLS.
- Startup logs `scheme=https` and the certificate subject, so the log line is the
  evidence rather than an assumption.

A self-signed certificate is sufficient for the secure-context rule — accept the
interstitial once and the origin counts as secure. Cover the address actually used:

```sh
openssl req -x509 -newkey rsa:2048 -nodes -days 825 \
  -keyout key.pem -out cert.pem -subj "/CN=zeon.local" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP=<lan-ip>"
chmod 600 key.pem
```

## Credentials belong in the UI, not in a shell

Requiring an operator to leave the product, export a variable and restart a process
to set a key is a hole in the product. The console owns this.

**Store contract** (`crates/zion-server/src/secrets.rs`):

| Property | Rule |
|---|---|
| Location | `<deployment home>/credentials.json`, mode `0600` |
| Write | sibling file then rename, so a crash cannot half-write it |
| Read | filtered on load — a name that is not credential-shaped is never applied |
| Response | names and presence only; **never** a value |
| Name shape | leading upper-case letter, then `A-Z 0-9 _`, max 64 chars |
| Live apply | set into the process environment on save, because the provider resolves its key per call — no restart |

Ordering inside a save: persist to the file **first**, then apply to the process
environment. If the write fails, roll the in-memory map back — otherwise the process
holds a key the file does not, and a restart silently reverts it.

**Configuration and secrets are two different sections.** Engine, endpoint, model and
voice are configuration: they belong in the panel that uses them, and they must apply
without a restart, which means the code that consumes them resolves them **per
request** rather than once at startup. Only an API key is a secret. Do not enumerate
the config names in the credentials list — every field then renders twice, and the
operator sees two editors for one setting with no way to tell which is live.

A setting that can only be changed by exporting a variable and restarting the process
is a hole in the product, exactly like a key in the shell. If the UI offers a choice,
the backend must re-read that choice; a frozen copy on the app state is the defect
that makes the new control appear to work while every request uses the old value.

Precedence: a value saved in the console **wins** over an exported variable. It is
the newest explicit action, it is what the UI displays, and it is applied on save; if
the environment won on load, a restart would undo the owner's last click. Forgetting
a value removes it from the file and the process both.

Routes (owner session only — they are deliberately *not* in the auth-exemption list):

| Route | Effect |
|---|---|
| `GET /api/settings/credentials` | `[{name, present, from_env}]` |
| `POST /api/settings/credentials` | `{name, value}` |
| `DELETE /api/settings/credentials?name=…` | forget it |

Because these are owner-only, they must not be added to `is_auth_route`; that list
exists so an unclaimed deployment can be claimed, and widening it exposes secrets to
an unauthenticated caller.

Test the leak, not just the round-trip: assert the secret string appears in neither
the save nor the list body, and prove the assertion bites by temporarily echoing the
value back and watching it fail.

## Sessions

- Persist **beside** the account file (`sessions.json`), same atomic write, same
  `0600`, and only the SHA-256 of each cookie — a stolen state file yields nothing to
  replay.
- Drop expired entries **on load**, so a server that was down past a session's life
  cannot resurrect it.
- Persist on sign-out too, or a restart makes the button a lie.
- Lifetime long enough for a console the owner keeps open (30 days), not the
  twelve hours that reads as a bug.

## Account surfaces

| Path | Purpose |
|---|---|
| `/login` | sign in; redirects to `/setup` while the deployment is unclaimed |
| `/setup` | claim the deployment; the **only** place the owner account is created |
| `/register` | alias of `/setup`, kept so old bookmarks do not 404 |

Both are their own page, not a modal over the console — a signed-out visitor is not
looking at the product. The page asks `/api/auth/status` first and routes itself, so
`/setup` on a claimed deployment states that setup is closed instead of rendering a
form guaranteed to fail.

Keep the page under the **strict** CSP: no inline `<script>` or `<style>`, so the JS
and CSS live in `/ui/auth.js` and `/ui/auth.css`. A page that needs
`'unsafe-inline'` is the wrong shape for a credential form.
