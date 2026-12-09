# LAN access with a real auth gate

## Current Linux HTTPS branch

Use this branch on the CachyOS host; the Windows/HTTP material below is historical for that platform.

- Observed front door: `https://192.168.0.103:9443/jarvis`, `jarvis-https.service` (user Caddy service), bound to that private IPv4 address only. A direct-peer `192.168.0.0/24` allowlist rejects a loopback-source probe even when its `X-Forwarded-For` claims a LAN address. This does not prove router/NAT or another device's reachability.
- Observed upstream: `jarvis-dashboard.service` on `127.0.0.1:9120`. Its `https.conf` drop-in sets `HERMES_DASHBOARD_PUBLIC_URL=https://192.168.0.103:9443`; native `public_hosts_engage_gate` keeps basic authentication required on the loopback backend. Do not remove that declaration merely because the bind is loopback.
- Caddy executable/config/state live under `/home/pargon/.local/share/jarvis-https`. Private state is retained there (0700 directories/0600 keys). The Caddy admin API, HTTP redirect listener, public ACME and automatic trust installation are disabled.
- Only public client certificates are exported: `public/jarvis-lan-ca.pem` and `public/jarvis-lan-ca.crt` under that application root. Device trust is a manual owner action; never export the key/state directory or silently install a CA.
- The old LAN plaintext `.103:9120` path is closed. Plain LAN HTTP is not a microphone-capable browser secure context; moving transcription server-side cannot fix a blocked browser microphone.
- Resolve the current authoring tree and accepted code/plan from project continuity, then compare source, installed code and served bytes. Do not promote a temporary candidate directory into a permanent source convention or blindly rerun a single-use activation recipe after staging has been cleaned.

Read-only, live-verified probes:

1. Call `terminal(command="systemctl --user is-active jarvis-dashboard jarvis-https jarvis-stt; systemctl --user is-enabled jarvis-https", timeout=15)`. Expect active services and an enabled HTTPS unit; otherwise inspect the exact named unit before changing anything.
2. Call `terminal(command="curl --cacert /home/pargon/.local/share/jarvis-https/public/jarvis-lan-ca.pem --silent --show-error --max-time 8 --output /dev/null --write-out '%{http_code}\\n' https://192.168.0.103:9443/api/status", timeout=15)`. Expect 200 with normal certificate verification, not `-k`.
3. Call `terminal(command="curl --cacert /home/pargon/.local/share/jarvis-https/public/jarvis-lan-ca.pem --silent --show-error --max-time 8 --output /dev/null --write-out '%{http_code}\\n' --header 'Content-Type: application/json' --data '{}' https://192.168.0.103:9443/api/plugins/vonix-jarvis/hermes/adopt", timeout=15)`. Expect 401; never submit a real prompt as an authentication probe.
4. Keep certificate, service and code activation subject to the existing named-owner/evidence rules. A healthy transport is not proof of an authenticated continuation, physical microphone, audible playback or Discord delivery.

A browser secure-context probe must distinguish `isSecureContext`, available `getUserMedia`, an acquired/stopped synthetic audio track and a physical microphone. An isolated certificate exception does not install client trust or prove another device's behavior. If a stable private IP is required, identify DHCP reservation as an owner-controlled dependency rather than changing the router incidentally.

Goal: the deck opens on a phone or another PC on the same network, asks for a password on first open, and
never runs as an unauthenticated service even if the launcher is misused.

## Why a bind alone is not enough

Hermes's dashboard gate must be evaluated from both its bind and declared public host. A non-loopback bind engages the gate; a non-loopback `dashboard.public_url` can also engage it on a loopback backend. Preserve that declaration when terminating HTTPS in front of the app. Providers register through `register_dashboard_auth_provider`; inspect the actual configured provider rather than assuming a profile picker changed the login realm.

Config surface belongs to the **profile the dashboard process serves**, not automatically the currently selected management/session profile:

```yaml
dashboard:
  basic_auth:
    username: <name>
    password_hash: scrypt$16384$8$1$<salt_b64>$<dk_b64>
    secret: <random string; signs the session cookie>
    session_ttl_seconds: 43200
```

Env vars `HERMES_DASHBOARD_BASIC_AUTH_*` win over config when non-empty.

Use the auth helper under its intended Hermes runtime and verify its current options/target before writing. A stdlib scrypt bootstrap can derive a new password hash without loading the whole provider; verify compatibility through a boolean-only check before relying on it. The established format is `scrypt$16384$8$1$<salt_b64>$<dk_b64>`:

```python
import base64, hashlib, secrets
n, r, p, dklen = 2**14, 8, 1, 32
salt = secrets.token_bytes(16)
dk = hashlib.scrypt(pw.encode(), salt=salt, n=n, r=r, p=p, dklen=dklen, maxmem=0)
h = f"scrypt${n}${r}${p}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"
```

`tools/set-lan-password.py` does exactly this (hidden `getpass` prompt, `--from-stdin` for scripting,
`--username` to change the name too). Prove compatibility parent-side before trusting either path: feed a
hash it produced to the provider's own `_verify_password(hash)` — `True` for the right password, `False`
for a wrong one — and run the tool once under `python -I` (no site-packages) to prove it needs no venv.

## Changing the password later

The basic provider stores credentials in the serving profile's configuration rather than a self-service password page. Resolve that profile first. Have the owner run the verified helper through an approved local/masked input path; do not start an interactive `getpass` prompt from a headless agent, put a password in argv/chat, or assume a helper targeting an older profile is correct.

A password reset must also address existing session-cookie validity, preserve unrelated config and obtain the applicable exact effect authority. Store any authorized recovery file owner-only, never read or attach its contents, and verify only safe metadata plus the intended auth behavior.

## Probes that prove the gate (run them against the LAN address, not loopback)

| Probe | Expected |
|---|---|
| `GET /api/status` | `auth_required: true`, `auth_providers: ["basic"]` |
| `GET /jarvis` (no cookie) | `302 → /login?next=%2Fjarvis` |
| `GET /api/plugins/vonix-jarvis/health` (no cookie) | `401` |
| `POST /auth/password-login` `{username, password, provider:"basic"}` wrong password | `401 {"detail":"Invalid credentials"}` |
| same with the right password | `200` + session cookies; then `/api/status` and the plugin health both `200` |

The password-login route is `/auth/password-login` (the login page posts there); `POST /auth/login` answers
`405`, which looks like a broken gate but is just the wrong route.

## Launcher: use `tools/serve-jarvis.py`

**Default port is 9120, not 9119.** The Hermes Desktop app starts its own
`-p default dashboard --open-profile <name>` on 9119 at login; an isolated Jarvis instance bound to 9119 loses
the port to it, and the owner then gets "plugin not found" from a dashboard that answers `/jarvis` with `200`
while `/api/plugins/vonix-jarvis/health` is `404`/`401` from the wrong profile. Give Jarvis its own port so the
two can never evict each other, and check `netstat -ano | grep ':9120 '` when verifying — not 9119.

A PowerShell launcher kept reporting "already listening" while the process was still bound to loopback, and
its `Name='python.exe'` filter missed the real owner — the dashboard is `hermes.exe` re-execing python. The
Python launcher avoids both:

- finds port owners from `netstat -ano` and stops the **tree** (`taskkill /F /T /PID`),
- starts the dashboard as **`python -m hermes_cli.main -p <profile> dashboard --isolated --host <bind> --port <port> --no-open --skip-build`** with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` so it survives the shell. It goes through the interpreter, **not** the `hermes.exe` wrapper, because Windows Smart App Control refuses that unsigned regenerated binary (`WinError 4551` / `Permission denied`) and the dashboard then never binds at all. The pinned interpreter is found by glob (`tools/python-*/python.exe`, newest wins) — its directory name carries an opaque build segment that must never be hardcoded,
- polls `/api/status`, then prints the LAN URL (resolved, not assumed) and the gate state,
- exits non-zero with a warning if a non-loopback bind came up **without** a gate.

If a PowerShell wrapper is kept, remember `param()` must be the **first executable statement** — any
assignment above it is a parse error — and avoid non-ASCII in `Write-Host` (the console mangling made two
branches look like they both ran). A bare `./hermes` shim answers "Python was not found"; prefer the
interpreter form above over any `.exe` wrapper.

## Proving the plugin is discoverable in that dashboard's profile

`--open-profile <name>` only preselects the SPA's scope; it does **not** change where plugins are discovered
from. Discovery is `get_hermes_home() / "plugins"` (`hermes_cli/plugins_discovery.py`), so a `-p default`
dashboard scans the root `~/.hermes/plugins/` (usually empty) and reports the plugin missing no matter what the
URL says. Prove it with the host's own discovery code instead of guessing, and note that the probe inherits
**your** `HERMES_HOME` — set it explicitly or you will test the wrong profile:

```bash
cd "$HERMES_AGENT_ROOT" && HERMES_HOME="<root>/profiles/jarvis" python -c "
import sys; sys.path.insert(0,'.')
from hermes_cli.plugins_discovery import collect_directory_manifests
from hermes_constants import get_hermes_home
print('home:', get_hermes_home())
print('discovered:', 'vonix-jarvis' in [m.name for m in collect_directory_manifests()])"
```

Expect `home: …/profiles/jarvis` and `discovered: True`. `False` with `home: …/profiles/venix` means the probe
ran under the wrong scope, not that the plugin is broken.

## Proving the gate without the owner's password

An authenticated round trip needs the owner's login through the intended secret-entry path. Without it, verify only `/jarvis` login redirection, protected-route 401, `auth_required:true`, certificate validation and serving identity; do not claim a successful login.

If an owner-only saved-login file exists, report its local path and mode without opening or attaching it. Existence does not establish that its contents are complete or current. Use only an explicitly approved boolean-only credential-check/reset helper if further recovery is requested; do not infer a bad password from a stale saved file or a different serving profile.

## Keeping it up (a shell child is not supervision)

The dashboard is a **child of the Hermes launcher**, and the launcher can be replaced mid-run by Hermes's own
source update: the dashboard log then shows `source-update completion failed: launchers…` / `running with the
previous dependencies`, and the child dies with the launcher. The owner sees an unreachable site while the port
is simply empty — the last log line is `HERMES_DASHBOARD_READY port=9119` and `netstat` shows nothing listening.
Diagnose from the log plus `netstat`, relaunch with `serve-jarvis.py`, and for a deck the owner relies on
supervise it under the OS scheduler (Task Scheduler / systemd) rather than a shell child that dies with the
session.

## Windows Firewall

A Private-network inbound allow rule for the machine's Python usually already exists, so the port is reachable
without touching the firewall. Adding a **dedicated** rule for the port needs elevation: `New-NetFirewallRule`
without admin returns `Access is denied`, and a script that ignores that error will report "rule created" while
creating nothing — verify with `Get-NetFirewallRule -DisplayName <name>` before believing it. When a dedicated
rule is genuinely needed, scope it to `-Profile Private -RemoteAddress LocalSubnet` and hand the owner the
elevated one-liner; do not widen to all profiles and addresses to make a phone work.

## Handing credentials to the owner

Secrets never go in chat. Generate the password, write it once to a file outside the repo
(`%USERPROFILE%\<product>-lan-login.txt`, `chmod 600` where available) with the URL and username, tell the
owner the path and to delete it after saving, and print only the config keys with the values redacted.

## Exposure decision

- trusted LAN → `basic` + a reserved DHCP lease (a moving address looks like an outage);
- anything beyond the LAN → OIDC or a tunnel that terminates identity, with the dashboard bound to loopback
  behind it. Never `--insecure`, and never a shared password on a public surface.
