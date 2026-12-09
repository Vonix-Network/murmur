# Silencing gateway restart/shutdown broadcasts to Discord

## The symptom

Every time you restart the gateway (systemd restart, deploy, config
reload) the bot posts a "gateway is shutting down" and/or "gateway is
now back online" message to the Discord home channel. On a public
support bot this is visible spam to every community member.

The user thinks the service is crash-looping. It isn't — you were
iterating.

## Where it comes from

Grep in the Hermes source:

```bash
grep -rn "back online\|gateway_restart_notification" \
    /usr/local/lib/hermes-agent/gateway/ | grep -v __pycache__
```

- `gateway/config.py` defines `gateway_restart_notification: bool = True`
  as the default.
- `gateway/run.py` around the ~14400 range posts to configured home
  channels on both shutdown and startup.
- `gateway/drain_control.py` handles the shutdown-broadcast suppression
  path (used for planned drains, not user config).

## The fix

Set BOTH forms in `config.yaml` — the loader accepts either but different
Hermes versions read different keys, and shipping both makes the bot
future-proof:

```yaml
gateway:
  platforms:
    discord:
      enabled: true
      gateway_restart_notification: false      # top-level (newer loader)
      extra:
        slash_commands: false
        gateway_restart_notification: false    # extra (legacy loader)
```

Then `systemctl restart veltsupport.service`.

**Verification.** After the restart:

```bash
grep -iE "back online|now online|Sent.*home channel|shutdown notification" \
    /opt/veltsupport/hermes_home/logs/gateway.log | tail -5
```

Expected: nothing since the timestamp of the new boot.

**Caveat.** The FIRST restart after enabling the knob still emits ONE
shutdown broadcast — that's the OLD process leaving with its OLD
in-memory config. The NEW process starts silent. Confirm with a second
restart before declaring victory.

## Regression guard

The class of bug is "someone re-edits config.yaml in the future and
silently re-enables the broadcast." Add a config-sanity assertion to
`bin/_verify.py` so ExecStartPre catches it before it goes live:

```python
import yaml
_cfg = yaml.safe_load(open("/opt/veltsupport/hermes_home/config.yaml"))
_disc = _cfg.get("gateway", {}).get("platforms", {}).get("discord", {})
_extra = _disc.get("extra", {}) or {}
assert _disc.get("gateway_restart_notification") is False
assert _extra.get("gateway_restart_notification") is False
```

Once wired in, ExecStartPre gates the service on this — you cannot
accidentally ship a config that spams the community channel.

## Diagnostics — is the gateway actually restarting on its own?

If the user reports repeated Discord broadcasts, the FIRST question is
"is the service crashing, or did the operator restart it N times?"

```bash
systemctl show veltsupport.service -p NRestarts -p ActiveEnterTimestamp
```

- `NRestarts=0` since the last manual restart = it's stable. The
  broadcasts they saw were from operator-initiated restarts. Fix the
  broadcasts, not the crash.
- `NRestarts>0` = actual crash-restart loop. Read `errors.log`, check
  `journalctl -u veltsupport.service`.

Then verify SIGTERM parent PID to prove it was systemd (not something
else, like a rogue script) sending the signal:

```bash
grep "Shutdown context" /opt/veltsupport/hermes_home/logs/gateway.log | tail
# parent_pid=1 parent_name=systemd -> systemd. Expected on normal restart.
```

## Related knobs also worth setting on a public bot

`gateway.platforms.discord.extra.slash_commands: false` — a public
support bot has no reason to expose slash commands (`/reset`,
`/cost`, `/undo`, etc.) to unauthenticated community members. Same
category of "silent on operational actions" hygiene.
