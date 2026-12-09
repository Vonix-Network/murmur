# LAN TLS that a browser will actually trust, and putting a preview on the owner's screen

Two problems that both end with the owner staring at the wrong thing and reporting the
preview as broken.

---

## 1. A one-shot self-signed cert cannot be made trusted

`openssl req -x509 ... -addext "subjectAltName=IP:..."` is the recipe most notes
carry, and it cannot produce a certificate a browser accepts as a *server* certificate.
The reason is one field:

```bash
openssl x509 -in cert.pem -noout -text | grep -A1 'Basic Constraints'
#   X509v3 Basic Constraints: critical
#                   CA:TRUE          <-- this is the problem
```

`req -x509` defaults to `CA:TRUE`. A browser refuses a CA certificate presented as a
server certificate, so no trust-store flag rescues it. Observed failure sequence, each
looking like a wrong flag rather than a wrong certificate:

| Attempt | NSS trust | Result |
| --- | --- | --- |
| import the cert | `C,,` (CA) | interstitial remains |
| import the cert | `P,P,P` (trusted peer) | interstitial remains |

A correct SAN does **not** help. Extensions and Basic Constraints answer different
questions: the SAN says *which names this cert covers*, Basic Constraints says *what
kind of certificate it is*.

### The fix: a two-tier chain

```bash
# 1. CA — long-lived, imported into the browser once
openssl req -x509 -newkey rsa:2048 -sha256 -days 1825 -nodes \
  -keyout ca.key -out ca.pem -subj "/CN=<Name> Local CA/O=<Org>" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"

# 2. leaf — CA:FALSE + serverAuth are what make it acceptable
openssl req -newkey rsa:2048 -sha256 -nodes -keyout server.key -out server.csr \
  -subj "/CN=<LAN_IP>"
cat > leaf.ext <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:<LAN_IP>,IP:127.0.0.1,DNS:localhost
EOF
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial \
  -out server.pem -days 825 -sha256 -extfile leaf.ext
```

### Prove the chain before going near a browser

```bash
openssl verify -CAfile ca.pem server.pem                    # -> server.pem: OK
curl --cacert ca.pem https://<LAN_IP>:<PORT>/               # -> 200, no -k
openssl s_client -connect <LAN_IP>:<PORT> -CAfile ca.pem \
  -verify_return_error 2>&1 | grep 'Verify return code'     # -> 0 (ok)
```

If `verify` says OK and `curl --cacert` returns 200, the server side is correct and any
remaining interstitial is a browser trust-store problem. If either fails, stop — the
certificate is still wrong and no amount of importing will fix it.

### Import the CA, never the leaf

Close the browser first: its NSS database is not safe to write while it holds it open.

```bash
FF=$(pgrep -x firefox | head -1); [ -n "$FF" ] && kill "$FF"; sleep 3

PROFILE=~/.config/mozilla/firefox/<id>.default-release   # NOT ~/.mozilla on every distro
find ~ -maxdepth 4 -name cert9.db -printf '%h\n'         # locate it rather than assume

certutil -A -n "<Name> Local CA" -t "C,C,C" -i ca.pem -d sql:$PROFILE
certutil -L -d sql:$PROFILE | grep -i '<Name>'
```

The profile lives under `~/.mozilla/firefox` on some distributions and
`~/.config/mozilla/firefox` on others. An import written to the path that does not exist
succeeds silently and changes nothing the browser reads — which is indistinguishable
from "the import did not work".

---

## 2. Opening the preview on the owner's own desktop

### Establish display access with the owner's own cookie

On a normal Linux desktop session the X cookie already belongs to the logged-in user, so
these two variables are all that is needed:

```bash
loginctl show-session <id> -p Type -p Display -p Desktop
#   Type=x11  Display=:0  Desktop=openbox
ls -l ~/.Xauthority          # owned by the owner -> usable

export DISPLAY=:0 XAUTHORITY=/home/<user>/.Xauthority
xdotool search --name "." | head
```

**Do not reach for `xhost` first.** On several distributions the package is not installed
at all (`xhost: command not found`), which sends the owner off to install something
unnecessary. And answer the permission question with a tool you have confirmed exists:
`xset q` failing looks identical to a denied display, because the binary is absent rather
than the permission. `xdotool`, `import` and `xwd` are better probes — pick one, verify it
exists, and name it when reporting.

### `--start-fullscreen` is not fullscreen

With a window manager such as openbox the window comes up maximised-with-decorations.
Measured on a 1366x768 panel:

| Flag | Geometry | Position | Verdict |
| --- | --- | --- | --- |
| `--start-fullscreen` | `1366x747` | `0,21` | full width, title bar present — not fullscreen |
| `--kiosk` | `1366x768` | `0,0` | true fullscreen |
| `F11` on a focused window | `1366x768` | `0,0` | same effect |

Confirm by geometry, not by the flag you passed. The window must equal the screen size.

```bash
DISPLAY=:0 XAUTHORITY=/home/<user>/.Xauthority \
  firefox --kiosk "https://<host>:<port>/"

# then, per window:
xdotool search --class firefox | while read w; do
  echo "$w: $(xdotool getwindowname $w) | $(xdotool getwindowgeometry $w | grep Geometry)"
done
```

### Verify the window title, not the process count

`pgrep -c firefox` returning 1 is satisfied by a browser on its own start page, a
certificate interstitial, or a stale tab. Require the page title at full screen size:

```
14680067: 'Agent Orb · ZEON golden core — Mozilla Firefox'  Geometry: 1366x768
```

"Firefox is running" and "the app is on screen" are different claims, and only the second
one is what the owner asked for.

### Never `pkill -f <browser>`

The pattern appears in your own command line, so the shell receives SIGTERM and the
command aborts with exit `-15` partway through the sequence. Resolve the PID and kill it:

```bash
FF=$(pgrep -x firefox | head -1); [ -n "$FF" ] && kill "$FF"
```

This is the same trap as `pkill -f <script-name>` for any script whose own invocation
contains the pattern.

### Dismissing an interstitial without knowing what it said

If a security dialog must be cleared before the page loads, confirm afterwards that the
window title became the **page title**. A title of `Mozilla Firefox` means the dialog went
away and nothing loaded; a title of the real page means it worked. Tab-and-return to reach
an "Advanced / Accept the risk" control is a blind click — it is acceptable only after the
chain has been proven valid, because then the dialog is a stale trust entry rather than a
real certificate problem.
