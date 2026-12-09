# OIDC provider signing-key recovery

Venary's identity provider (`server/modules/auth/oidc/`) is a self-contained OIDC
server: discovery, authorize, consent, token, userinfo, jwks, all on the same
Express app. `vonix-mcpanel` and `vonix-ops` are registered clients; a new app
(dashboard, MCP console, anything) becomes a client, not a second login.

Its signing key can fail in a way that looks like *one app's* bug and is actually
every app's sign-in. This is the procedure.

---

## The KEK chain, and why it bites

`keys.js` derives the AES key that wraps the RSA private key, in this order:

1. `Config.get('oidc.kek')` — read from `data/config.json`, **not** from the
   environment. A key named `jwtSecret` in that file is not this.
2. `process.env.OIDC_KEK` — only if set in the unit's `EnvironmentFile`.
3. `sha256('oidc-kek-fallback:' + JWT_SECRET)` — the documented dev fallback,
   which is what production actually runs when (1) and (2) are absent.

Then `scryptSync(kek, 'oidc-jwks-v1', 32)` to a 32-byte key, and
AES-256-GCM over the PEM as `version(1) | iv(12) | tag(16) | ciphertext`,
base64. No AAD.

**The trap:** option 3 ties an encrypted-at-rest signing key to a plain
`JWT_SECRET`. Rotating that secret — an ordinary-looking hardening step, and the
kind of thing done as part of a redeploy — silently changes the KEK. Nothing
fails at boot. Sessions are untouched. The only symptom is a GCM auth-tag error
on the first request that touches the private key.

**So: rotating `JWT_SECRET` on a host whose OIDC provider uses the fallback is a
credential change, not a config change.** Before any rotation, assert that
`OIDC_KEK` (or `oidc.kek`) is set. If it is not, set it to the current derived
value first, or accept that every stored signing key is about to become
unreadable.

---

## Diagnose

Start with the endpoint that needs only the private half:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://<issuer>/oauth/jwks   # 500 = decrypt failing
curl -s https://<issuer>/.well-known/openid-configuration | head -c 400
```

A `500` from `/oauth/jwks` with `Unsupported state or unable to authenticate data`
at `decryptPem` is unambiguous: wrong KEK, not corruption. A truncated or
unparseable row errors differently.

Then read the journal and check the timestamp against the env file:

```bash
journalctl -u <authunit> --since '30 days ago' -o short-iso | grep 'Unsupported state'
stat -c '%y %n' /etc/<auth>.env
```

Inspect the rows themselves — kid, age, retirement, ciphertext length. Never the
ciphertext:

```sql
select kid, alg, created_at, coalesce(retired_at,'-'), length(private_key_enc)
  from oauth_jwks order by created_at;
select client_id, name, redirect_uris from oauth_clients order by client_id;
select client_id, count(*), min(granted_at), max(granted_at)
  from oauth_consents group by 1;
```

Read this as a timeline, not a status check:

- **one row, created months before the env file's mtime** → the secret rotated out
  from under the key;
- **`retired_at` NULL** → nothing was promoted to replace it, so there is no
  fallback key the server could be signing with;
- **consents all older than the env mtime, and every refresh token expired** →
  nobody has signed in since the rotation, which is why it is silent rather than
  an incident report.

The error-count form of this question is a trap: `grep -c` on the journal returns
whatever *your own probes* just produced. Check the first and last timestamps
before quoting a count as history.

---

## Sweep for the original secret before deciding to rotate

The key is only lost if no surviving secret opens it. Test candidates offline,
and print a filename, never a value:

```python
import base64, glob, hashlib, json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

blob = base64.b64decode(open(CT).read().strip())

def fallback(jwt):
    return hashlib.sha256(("oidc-kek-fallback:" + jwt).encode()).hexdigest()

def try_open(kek, blob):
    key = hashlib.scrypt(kek.encode(), salt=b"oidc-jwks-v1",
                         n=16384, r=8, p=1, dklen=32)
    iv, tag, ct = blob[1:13], blob[13:29], blob[29:]
    try:
        return AESGCM(key).decrypt(iv, ct + tag, None)
    except Exception:
        return None
```

Candidate sources, in the order worth trying:

- the live `/etc/<service>.env` (`OIDC_KEK`, else fallback on `JWT_SECRET`);
- every `/etc/<service>.env*` backup and `.pre-*` snapshot;
- `data/config.json*` — both its `jwtSecret` field and its JSON **as** the secret,
  because a config-derived KEK can be any of those shapes;
- `data/config.example.json` (empty value — cheap to rule out);
- rotate/backup directories (`db-rotate-*/`, anything written by a maintenance
  run that also touched the env file).

A sweep that prints nothing but `no` is the evidence that the key is gone. Do not
say "unrecoverable" from the failure of one guess.

---

## Rotate, when it is gone

This is R4-level: a signing key on live auth. Needs explicit owner authority,
and needs the three code fixes below **first**, or the rotation repeats the
outage on its next attempt.

1. **`/oauth/jwks` must not decrypt anything.**
   `public_jwk` is stored as plaintext JSON; only the *private* half is sealed, and
   verification needs only the public half. Wrap the "ensure at least one key
   exists" call so a decryption failure publishes what is there instead of 500ing.
   This single defect is what breaks *verification* for every relying party at
   once, independently of whether signing still works.
2. **`publicJwks()` must honour the grace window it defines.**
   Filtering `WHERE retired_at IS NULL` discards every retired key immediately,
   so a new key and the old one never overlap and in-flight tokens fail at the
   rotation instant. Filter `retired_at IS NULL OR retired_at > now`.
3. **Add a boot-time key check.**
   One decrypt-or-generate attempt at startup, logged loudly (kid and source, no
   key material), and surfaced in health. Without it the service comes up
   clean and fails on the first user's request — which is how this survives for
   months.

Then the rotation itself: back up the row (`pg_dump` of `oauth_jwks`, or a
`select` into a sealed file), generate a fresh pair **in-process** so it is
encrypted under the current KEK, stage it, mark the old one retired with a
future `retired_at`, and verify `/oauth/jwks` 200s with both kids before
restarting anything. Rollback is restoring the backed-up row.

---

## Impact shape (how to report it)

`issueTokens()` calls `getActiveKey()` **before** it signs, and signs **both**
the access token and the ID token with it. Consequences worth stating plainly:

- it is not "the ID token is broken" — **no token is issued at all**, so
  password-style clients and PKCE clients fail identically, and userinfo is
  unreachable because there is no access token to present;
- failure is global and total: one client is the *first to notice*, not the only one;
- the code is marked `used_at` **before** `issueTokens` runs, so a retry answers
  `invalid_grant: code already used` — users are stuck, and the error they see on
  the second attempt names a different problem than the one on the first.

Report it as "the identity service cannot issue tokens", never as
"<app> login is misconfigured".

---

## What the evidence does and does not prove

Proven by a live 500 on `/oauth/jwks` plus the documented call path: the private
key is undecryptable, and `issueTokens` cannot complete.

**Not** proven by that: that a real user just hit it. Exercising the happy path
end-to-end needs a user's password at the consent screen — do not. Say which of
the two you proved. "Deterministic from code, and the same function demonstrably
fails live" is honest; "nobody can log in" is a claim about other people's
sessions that this evidence does not carry.

Similarly, absence of errors in the journal is **not** absence of breakage: the
path is only walked when someone signs in, which may be weeks.
