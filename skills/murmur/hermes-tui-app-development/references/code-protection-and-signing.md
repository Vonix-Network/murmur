# Code protection and Windows signing

## What obfuscation actually achieves

Go compiles to native machine code. That is harder to read than a JavaScript
bundle, but it is **not** unviewable — tooling exists to recover function names,
types, and logic from Go binaries. Be honest with the owner about this; never
promise a distributable binary the user "cannot view".

What you CAN do, and it is a real deterrent:

| Measure | Effect |
|---|---|
| `-ldflags "-s -w"` | strips symbol table and DWARF debug info |
| `-trimpath` | removes local filesystem paths from the binary |
| `garble -tiny build` | renames identifiers (packages, funcs, types, vars) |

**Never add `garble -literals`.** It encrypts every string literal and emits a
runtime decrypt pump plus large obfuscated data tables. AV heuristics score that
shape as a self-decrypting payload: it produced a real
`Trojan:Win32/Gracing!` (Severity: Severe) detection on a clean app, and it
nearly tripled the binary size. Identifier renaming — which is what actually
removes code structure — happens without it. See
`references/windows-av-false-positives.md`.

Always set `CGO_ENABLED=0` explicitly on every target for pure-Go,
reproducible builds.

Verify the result rather than assuming it worked:

```bash
nm  dist/app-linux-amd64          # expect: "no symbols"
file dist/app-linux-amd64         # expect: "statically linked, stripped"
strings dist/app-linux-amd64 | grep -c '<a function or type name you wrote>'
# expect 0 for your own names; ignore framework/dependency strings
# Also count packed-loader-shaped blobs; expect 0
strings -n 8 dist/app-windows-amd64.exe | grep -cE '^[A-Za-z0-9+/]{200,}'
```

## The only truly protected design

Put licensing, entitlement, and any secret business logic on a **server**. The
client ships a thin stub whose entire job is to call the API and honour the
answer. This makes protection a configuration change rather than a rewrite:

- Define a `Checker` interface (`Check(ctx, key) (Entitlement, error)`).
- Ship an `OfflineStub` default that never phones home (self-hosted builds are
  never bricked by a missing service).
- Ship an `HTTPChecker` that POSTs the key to your endpoint and enforces the
  response. HTTPS-only; an empty key is `unlicensed`, not an error; a transport
  failure is `offline` — a distinct state the caller decides how to treat.
- Never let a failed check silently grant access.

## Windows "non-virus"

The first line of defence is **build shape**, not the certificate. A binary that
looks like a packed loader is flagged on sight regardless of what it does. Remove
the trigger first (`-literals`), then embed real publisher metadata, and only
then reach for signing — see `references/windows-av-false-positives.md` for the
full procedure and the verification probes.

Beyond that, an unsigned `.exe` triggers SmartScreen; users see "Windows
protected your PC". There is no further code-level fix — you need a
**code-signing certificate** (OV roughly $200-400/yr, or EV for immediate
reputation). This is an owner purchase, not a build step.

Sign and verify with `osslsigncode`:

```bash
osslsigncode sign -certs cert.pem -key key.pem \
  -n "AppName" -i https://example.com \
  -in  dist/app-windows-amd64.exe \
  -out dist/app-windows-amd64-signed.exe
osslsigncode verify dist/app-windows-amd64-signed.exe
```

Say this plainly up front when the owner asks for an executable that "won't look
like a virus" — the certificate is the answer, and only they can buy it.
