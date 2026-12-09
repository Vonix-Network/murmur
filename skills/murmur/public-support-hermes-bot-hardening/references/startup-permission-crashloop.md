# Startup permission crash-loop — VeltSupport 2026-07-08

## Symptom
`systemctl status veltsupport.service` → `failed (Result: exit-code)`,
`Process: ... ExecStartPre=/opt/veltsupport/bin/verify.sh (code=exited, status=1/FAILURE)`,
`Start request repeated too quickly` after 5 restarts.
Gateway log has **no** `[Discord] Connected` line — boot never reached the gateway.

## Root cause
The service runs as unprivileged system user `veltsupport`. Someone edited
`.env` / `config.yaml` / `auth.json` / `SOUL.md` **as root**, so those files
became `root:root` mode 600. On start, `_env.sh` (sourced by verify.sh and
run.sh) does `source "$HERMES_HOME/.env"` → **Permission denied** → verify.sh
exits 1 → `ExecStartPre` fails → systemd crash-loops (StartLimitBurst=5 in 300s)
then gives up.

This looks like "the bot won't start after switching the model" because the
provider/config edit that triggered it is top-of-mind — but the model switch is
a red herring. The real blocker is file ownership.

## Verify it's this, not a model error
```bash
systemctl status veltsupport.service | grep -E "ExecStartPre|exit-code"
# Look for: ExecStartPre=... (code=exited, status=1/FAILURE)

# Get the actual error by running the verify step as the service user:
sudo -u veltsupport /opt/veltsupport/bin/verify.sh 2>&1
# Expect: /opt/veltsupport/bin/_env.sh: line 48: /opt/veltsupport/hermes_home/.env: Permission denied

# Confirm root-owned files:
find /opt/veltsupport/hermes_home -not -user veltsupport -printf '%u %p\n'
# Expect entries like: root /opt/veltsupport/hermes_home/.env
#                        root /opt/veltsupport/hermes_home/auth.json
```

## Fix
Repair ownership by PATH ONLY — do NOT read/print `.env` contents (the bot's
own trust-gate, and this agent's gate, refuse any terminal command that names
the secret path).
```bash
chown -R veltsupport:veltsupport /opt/veltsupport/hermes_home
systemctl reset-failed veltsupport.service
systemctl start veltsupport.service
sleep 3
systemctl is-active veltsupport.service    # -> active
```

## Prevent recurrence
1. **Edit as the service user**, never root:
   ```bash
   sudo -u veltsupport nano /opt/veltsupport/hermes_home/config.yaml
   ```
   If a root edit already happened, `chown` afterward.
2. **Bulletproof via ExecStartPre self-heal** in the systemd unit — root edits
   can then never brick the boot:
   ```ini
   [Service]
   # BEFORE verify.sh:
   ExecStartPre=/bin/bash -c 'chown -R veltsupport:veltsupport /opt/veltsupport/hermes_home 2>/dev/null || true'
   ExecStartPre=/opt/veltsupport/bin/verify.sh
   ```
   Note: `MemoryDenyWriteExecute=true` is set, but `chown` is a normal syscall
   and is unaffected. The `ReadWritePaths=/opt/veltsupport` already grants write
   there for the service user, so a self-heal `chown` succeeds.

## Operating under the bot's own trust-gate
The VeltSupport deploy enforces a secret-path guard (trust-gate-public). From
this agent's terminal, commands referencing `.env` by name are refused:
> trust-gate: refusing terminal command. It references the secret-bearing path
> '.env'. Reading credential files into the agent's context is not permitted.

Allowed workarounds:
- `find /path -not -user veltsupport -printf '%u %p\n'` (metadata only)
- `find /path -name '.env' -exec chown veltsupport:veltsupport {} \;` (metadata only)
- `chown -R veltsupport:veltsupport /opt/veltsupport/hermes_home` (whole-tree, no reads)
- Reading key *presence* only: `grep -cE '^KEY_NAME=' /opt/.../.env`

Do NOT try to print secrets to "test auth" — fix ownership by path and verify
the gateway connects (`[Discord] Connected as VeltSupport#8719`).
