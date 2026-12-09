# Running a candidate service beside production

For exercising a new read tool against real live data before any deploy: a second
instance, its own port, its own copy of the stores, production untouched. Read the
`Standard workflow → 6. Probe a candidate service without producing effects` rule set
in SKILL.md first — this file is the concrete recipe behind it.

## Why a copy of the service is not inert

A booted copy runs the same `main()`. Anything spawned outside the request path runs
too: startup republishes, presence samplers, retention sweepers, outbound webhooks,
cache warmers. This is the failure that actually happens — on this stack a boot hook
republished the Discord server list and edited a live message before the probe was even
queried. The tool under test was read-only; the *service* was not.

**Read `main()` for spawns before booting**, not after. Then mask what they reach.

## Staging

```bash
PROBE=/root/<probe-name>
mkdir -p $PROBE/data && ssh <host> 'ss -ltn | grep <probe-port>' || echo free
```

Copy the stores with sqlite3's backup API — consistent while the service writes, and
the live files are opened read-only:

```python
import sqlite3, os
for name in ("admin.db", "registry.db", "panel.db"):
    src = sqlite3.connect(f"file:{LIVE}/{name}?mode=ro", uri=True)
    dst = sqlite3.connect(os.path.join(DST, name))
    src.backup(dst); dst.close(); src.close()
```

Mint a probe key by inserting its **hash**, so no real secret is read, printed, or
invalidated. Match the exact hashing the service does (`sha256_hex`, hex-encoded) and
the exact `scopes` JSON serialization it expects:

```python
secret = "vnx_" + secrets.token_hex(16)
h = hashlib.sha256(secret.encode()).hexdigest()
con.execute("insert into api_keys (id,name,prefix,hash,scopes,created_by,created_ts,calls) "
            "values (?,?,?,?,?,?,0,0)", ("probe","probe",secret[:12],h,'["mcp.servers.read"]',"probe"))
```

Keep the plaintext in a `0600` file beside the probe and delete it with the probe.

## The mask

Only the credential the unwanted hook reads is hidden. Everything else stays real, or
HTTPS and DNS for the actual work will break.

```bash
: > $PROBE/EMPTY && chmod 000 $PROBE/EMPTY
export PORT=<probe-port> VONIX_..._DB_DIR=$PROBE/data ...
set -a; . /etc/<service-secrets>.env; set +a    # exports only what that file defines

exec unshare -m bash -c "
  mount --bind $PROBE/EMPTY /etc/<bot-token-file>
  exec $PROBE/api
"
```

- `set -a` + `.` loads the one or two variables the service genuinely needs (a decryption
  KEK, a port) without ever echoing them; the values must not appear on argv.
- Bind-mounting an empty, unreadable file over **one** path is enough: the hook then
  fails closed. A `tmpfs` over all of `/etc` also blanks `resolv.conf` and the CA bundle,
  and every outbound HTTPS call dies with a misleading error.
- `--bind` needs the target file to exist. It does, on a live service host.

**Verify the mask from the log, not from intent.** The masked boot must print the
failure — `*_token_unavailable`, `not configured` — instead of a success line naming a
real destination. If it prints a message id, the mask failed and an effect occurred.

## Afterwards

- Diff the live service: `systemctl is-active`, `systemctl show -p MainPID`, the served
  binary's `sha256sum`, and `readlink -f` on the release symlink must all be unchanged.
- Keep only the evidence files, then remove the whole probe directory and confirm the
  port is free.
- If the probe did produce an external effect, it goes in the **first line** of the
  report: what changed, when, and whether replaying it is idempotent. "The content is
  regenerated from unchanged source" is a reason it is probably harmless, not proof —
  say both.

## File permissions on the evidence host

The probe binary and key files should be `0700`/`0600`. If a re-upload fails with
`scp: dest open ... Failure`, the old process still holds the file; kill it and `mv` the
old binary aside before copying, rather than retrying the upload.
