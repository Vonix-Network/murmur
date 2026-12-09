# Controlled credential rotation

Use this reference when an exposed credential has multiple consumers or when provider/platform rotation and local installation cannot be completed in one route.

## 1. Inventory domains without reading values

Treat each source as a separate credential domain: provider account, platform/bot token, remote systemd environment, local systemd environment, profile environment, child-process inheritance, and protected application storage. Start with the live unit and file metadata:

```bash
systemctl show <unit> -p FragmentPath -p EnvironmentFiles -p User -p MainPID
systemctl cat <unit> --no-pager | awk '/^(\[Service\]|EnvironmentFile=|User=|Group=|WorkingDirectory=|ExecStart=)/ {print}'
grep -oE '^[A-Za-z0-9_]+' <env-file> | sort -u
stat -c '%a %U:%G %n' <env-file>
```

Never dump `Environment`, `env`, `printenv`, `/proc/*/environ`, command lines, or raw `NAME=value` lines. A configured name is inventory evidence, not evidence that a value was emitted.

For a verified remote host reached through WireGuard, preserve host identity while using the alternate address:

```bash
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes \
  -o HostKeyAlias=<verified-public-host> root@<verified-wireguard-address> <safe-metadata-command>
```

Do not replace host verification with `StrictHostKeyChecking=no`.

## 2. Contain incomplete rotations

If a provider or platform cannot be rotated from the available route, stop the exact service consuming the suspect credential and disable automatic restart before changing only local/shared secrets. Verify `inactive`, `disabled`, and listener disappearance. Keep the service disabled until every required credential domain is replaced and independently read back.

Do not restart merely because an env file was updated. A running process retains its inherited environment, and a provider key remains valid until the provider/platform revokes it.

## 3. Rotate internal shared secrets transactionally

Generate replacement values in memory. For every consumer:

1. Read the old file only into protected process memory.
2. Validate that each target has the expected assignment count.
3. Write each replacement to a same-directory temporary file with mode `0600`.
4. Preserve the destination owner/group and atomically replace the target.
5. Read back only assignment count/presence, owner, mode, and length.
6. If any destination fails, restore every changed destination from the in-memory old bytes and leave the service stopped.

Transfer replacements through protected stdin or an approved secret manager, never as command-line arguments, SSH arguments, chat content, logs, or generated reports. Keep provider/platform revocation, file installation, process restart, and readiness verification as separate effect records.

## 4. Verify and report

Verify each service and consumer independently:

```bash
systemctl is-active <unit>
systemctl is-enabled <unit>
ss -ltn '( sport = :<port> )'
```

For provider/platform rotation, verify account/key identity or the provider's non-secret status view. Never infer revocation from a missing local assignment or a failed request. Report partial completion explicitly:

```text
STATUS=BLOCKED
ROTATED=<internal names and protected paths>
PENDING=<provider/platform names and owner routes>
SERVICES=<stopped/disabled state>
VALUES=not inspected or reproduced
OWNER_ACTION=<out-of-band rotation or protected installation required>
```

## Nyx split-deployment example

For the split Nyx deployment, the usual consumers are:

- VPS `nyx.service`: `/etc/nyx.env` and `/etc/nyx-control.env`.
- Laptop `nyx-voice.service`: `/home/vibegonex/.nyx-voice.env`.

Keep VPS files `root:root`, mode `0600`, and the laptop voice file owned by its service account, mode `0600`. A provider key such as `GROQ_API_KEY` must be replaced in the VPS file when the main bot uses it and separately added/replaced in the laptop voice file when voice STT uses it; do not assume one file feeds both services.
