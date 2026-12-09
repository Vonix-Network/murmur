# Migrating a public bot from root to an unprivileged user

## When to do this

Whenever the Hermes `security_audit` warning fires:

```
[security 1/1] Running as ROOT. The agent's terminal/file tools execute
with full root privileges — a single prompt-injection or exposed
endpoint is a full host compromise.
```

Do the migration once, up-front, when spinning up any new public bot.
Doing it later is a lift; doing it day one is trivial.

## Prerequisite — path relocation

`ProtectHome=tmpfs` (part of the systemd hardening template) makes
`/root` and `/home` INVISIBLE to the service. If HERMES_HOME lives
under either, the service will fail to start with confusing errors.

The clean answer is to relocate to `/opt/<botname>/` (FHS-compliant
site-local services). Do this BEFORE creating the user.

## Full migration sequence

```bash
# 1. Create the system user (no shell, no login, no home creation).
useradd --system \
        --home-dir /opt/veltsupport \
        --shell /usr/sbin/nologin \
        --no-create-home \
        veltsupport

# 2. Stop the current service so files don't move under a live process.
systemctl stop veltsupport.service

# 3. Copy the whole tree to /opt (rsync preserves modes/times).
mkdir -p /opt/veltsupport
rsync -aH --delete /root/DEV/VeltSupport/ /opt/veltsupport/

# 4. Rewrite any hardcoded absolute paths in plugin/scripts.
#    Search first — expect these to appear:
grep -rn "/root/DEV/VeltSupport\|~/DEV/VeltSupport" /opt/veltsupport/
#    Then rewrite with sed -i. The plugin __init__.py and _verify.py
#    are the most likely hits.

# 5. Take ownership.
chown -R veltsupport:veltsupport /opt/veltsupport

# 6. Sanity check the verify matrix runs cleanly AS the new user.
sudo -u veltsupport bash -c \
    'HERMES_HOME=/opt/veltsupport/hermes_home \
     /usr/local/lib/hermes-agent/venv/bin/python3 \
     /opt/veltsupport/bin/_verify.py'

# 7. Update the systemd unit: User=veltsupport, Group=veltsupport,
#    WorkingDirectory=/opt/veltsupport, HERMES_HOME env, ExecStart path.
#    Full hardened template is in the parent SKILL.md.

# 8. Reload + start.
systemctl daemon-reload
systemctl start veltsupport.service

# 9. Verify.
systemctl is-active veltsupport.service
grep "Connected as" /opt/veltsupport/hermes_home/logs/gateway.log | tail -1
ps -eo user,pid,cmd | grep hermes | grep -v grep
#    Expect user column shows the unprivileged user, not root.
grep -E "security_audit|Running as ROOT" \
    /opt/veltsupport/hermes_home/logs/gateway.log | tail -3
#    Expect empty.

# 10. Preserve the old tree for 24h rollback, and add a compatibility
#     symlink so old muscle memory still works.
mv /root/DEV/VeltSupport /root/DEV/VeltSupport.old-$(date +%Y-%m-%d)
ln -sfn /opt/veltsupport /root/DEV/VeltSupport
```

## Verification with systemd-analyze

```bash
systemd-analyze security veltsupport.service | tail -2
# Overall exposure level for veltsupport.service: 3.3 OK
```

Target: score under 4.0 ("OK" band). A pre-hardening root service scores
7–9 (MEDIUM/EXPOSED).

## Common trip-ups

- **`Environment=HERMES_HOME=/opt/veltsupport/hermes_home` MUST be in
  the systemd unit.** The `.env` file loading happens AFTER
  environment is set; if HERMES_HOME isn't already pointed at the new
  path, Hermes falls back to `~/.hermes` under the new user's home
  (which doesn't exist under `--no-create-home`).

- **`ReadWritePaths=/opt/veltsupport`** must be in the unit under
  `ProtectSystem=strict`. Without it, the service can't write logs.

- **`ReadOnlyPaths=/usr/local/lib/hermes-agent`** is needed because
  `ProtectSystem=strict` combined with the syscall filter can otherwise
  make the Hermes install invisible in some kernels.

- **`.env` mode 600 owned by the new user.** After chown, verify:
  ```bash
  stat -c "%U:%G %a" /opt/veltsupport/hermes_home/.env
  # veltsupport:veltsupport 600
  ```
  Do NOT `cat` the .env to verify (trust-gate refuses secret-path
  reads) — use presence-check: `grep -cE '^DISCORD_BOT_TOKEN=' <path>`.

- **The `hermes-agent` process still shown as root** in `ps` after the
  migration is the OTHER Hermes instance (the admin/dev CLI). The
  veltsupport process should show `veltsup+` (or similar truncated
  username) as its user. Two Hermes processes on one host with two
  different HERMES_HOMEs and two different users is the correct
  two-process isolation pattern.
