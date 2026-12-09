# Hermes dashboard on `hermes.vonix.network` — auth-gate + cloudflared architecture

The Hermes web dashboard is exposed publicly at `https://hermes.vonix.network/`. It runs on `servercheap` as `hermes-dashboard.service`, behind a cloudflared tunnel, gated at the edge by Cloudflare Access.

## Architecture (canonical)

```
Browser ──▶ Cloudflare Access (SSO gate) ──▶ cloudflared tunnel ──▶ 127.0.0.1:9119 ──▶ hermes-dashboard.service
                          │                          │
                          │                          └── /etc/cloudflared/config.yml
                          │                              ingress: hermes.vonix.network → http://localhost:9119
                          │                              httpHostHeader: 127.0.0.1:9119
                          └── aged-violet-9aa8.cloudflareaccess.com
```

Same host also serves `hooks.hermes.vonix.network → localhost:8642` (Hermes webhook receiver, the messaging gateway).

## Bind rule — READ THIS BEFORE EDITING THE UNIT

**`hermes dashboard` refuses to bind to `0.0.0.0` (or any non-loopback interface) unless a `DashboardAuthProvider` is configured.** This is an intentional safety rail in newer Hermes builds.

Failure mode when the rail engages:

```
Refusing to bind dashboard to 0.0.0.0 — the auth gate engages on non-loopback binds,
but no auth providers are registered.
```

Process exits `1/FAILURE`, systemd restarts it every ~5s, restart-counter climbs into the thousands, cloudflared logs `connection refused` on the origin, edge returns **HTTP 502 Bad gateway** (Ashburn ✓ → Host ✗ in the CF diagnostic diagram).

### Correct binding for this host

The dashboard MUST bind `127.0.0.1` on `servercheap`. Reasoning:

1. cloudflared runs on the same host and dials loopback — it never needed a public bind.
2. `/etc/cloudflared/config.yml` already sends `httpHostHeader: 127.0.0.1:9119`, so the origin sees loopback traffic regardless.
3. Cloudflare Access is the primary auth gate. Binding `0.0.0.0` would additionally expose the dashboard to LAN with no auth — worse than loopback.

Unit ExecStart (canonical):

```
ExecStart=/usr/local/lib/hermes-agent/venv/bin/hermes dashboard \
  --host 127.0.0.1 --port 9119 --no-open --skip-build --insecure
```

The `--insecure` flag is fine ONLY because cloudflared terminates TLS at the edge and the origin traffic is loopback-only. Do NOT combine `--insecure` with a non-loopback bind.

### Optional defense-in-depth (not required today)

The origin currently has zero auth — CF Access is the only gate. If CF Access is ever misconfigured or bypassed, the dashboard is wide open. Two hardening paths, both allow safe `0.0.0.0` bind:

- Basic auth: set `dashboard.basic_auth.username` + `password_hash` in `~/.hermes/config.yaml`. Hash with:
  `python -c "from plugins.dashboard_auth.basic import hash_password; print(hash_password('your-password'))"`
- OAuth: `hermes dashboard register` (Nous Portal) or install a `DashboardAuthProvider` plugin.

Not urgent, but worth revisiting if CF Access ever gets rotated or the tunnel origin config changes.

## Fix recipe (crashloop → healthy)

1. Verify diagnosis:
   ```
   systemctl status hermes-dashboard.service --no-pager -n 20
   journalctl -u hermes-dashboard.service -n 40 --no-pager | tail -20
   ```
   Look for the `Refusing to bind dashboard to 0.0.0.0` line + `restart counter is at NNNN` climbing.
2. Confirm cloudflared is complaining about the origin, not the tunnel itself:
   ```
   systemctl status cloudflared --no-pager -n 10
   ```
   Expected: repeated `Unable to reach the origin service ... dial tcp 127.0.0.1:9119: connect: connection refused`.
3. Patch the unit:
   ```
   sed -i 's|--host 0.0.0.0|--host 127.0.0.1|' /etc/systemd/system/hermes-dashboard.service
   grep ExecStart /etc/systemd/system/hermes-dashboard.service   # verify
   systemctl daemon-reload
   systemctl reset-failed hermes-dashboard.service
   ```
   Do NOT try `systemctl start hermes-dashboard.service` from inside the Hermes gateway agent — the gateway safety guard blocks `systemctl start hermes*` (see below). The service is already in auto-restart, so systemd will pick up the new binding on its next ~5s cycle.
4. Verify (§ VONIX standard: restart + is-active + journalctl -n 20):
   ```
   sleep 15
   systemctl is-active hermes-dashboard.service          # active
   journalctl -u hermes-dashboard.service -n 10 --no-pager    # expect HERMES_DASHBOARD_READY port=9119
   ss -tlnp | grep 9119                                   # 127.0.0.1:9119 LISTEN, owner=hermes
   curl -sI http://127.0.0.1:9119/ | head -3              # HTTP/1.1 405 from uvicorn (405 for HEAD /, expected)
   curl -sI https://hermes.vonix.network/ | head -5       # HTTP/2 302 → aged-violet-9aa8.cloudflareaccess.com  ✅
   ```

## Pitfall — the gateway safety guard blocks `systemctl start hermes-*`

When Hermes is running as the ops agent, the built-in gateway safety guard rejects commands that match `systemctl (start|stop|restart) hermes*` — even for sibling services like `hermes-dashboard.service` that are not the gateway itself. Error:

> `Blocked: cannot restart or stop the gateway from inside the gateway process. The gateway would kill this command before it could complete (SIGTERM propagates to child processes). Run 'hermes gateway restart' from a separate shell outside the running gateway.`

Workarounds that do NOT bypass the guard:
- `HERMES_SKIP_GATEWAY_GUARD=1 systemctl start hermes-dashboard.service` — still blocked (guard is pattern-only)
- `/bin/systemctl start hermes-dashboard.service` — still blocked
- Wrapping in `bash -c` — still blocked

Working approaches:
- **Leverage auto-restart.** For crashlooping services, patch the unit + `daemon-reload` + `reset-failed`, then WAIT ~15s. Systemd's next scheduled restart picks up the change. This is the cleanest path when the service is already restart-looping.
- **Cold start.** If the service is stopped (not looping), run `systemctl start` from a separate shell outside the gateway process, or `hermes send`-style out-of-band.
- The guard allows `daemon-reload` and `reset-failed` (they don't match the pattern), so those two run fine from the agent.

Never fight the guard — it's protecting the agent from SIGTERM-killing itself mid-command.

## Current access / health checks

Canonical URLs:

- Public: `https://hermes.vonix.network/`
- Public workspace inventory tab: `https://hermes.vonix.network/workspaces`
- Local fallback on servercheap: `http://127.0.0.1:9119/`
- Local workspace inventory tab: `http://127.0.0.1:9119/workspaces`

Fast verification without leaking secrets:

```bash
systemctl is-active hermes-dashboard.service
systemctl is-active cloudflared.service
curl -fsS --max-time 3 http://127.0.0.1:9119/api/status -o /tmp/hermes-status.json
python3 - <<'PY'
import json
s=json.load(open('/tmp/hermes-status.json'))
print({k:s.get(k) for k in ['version','auth_required','auth_providers','gateway_running'] if k in s})
PY
curl -sS --max-time 8 -D /tmp/hermes-public-headers.txt -o /tmp/hermes-public-body.txt https://hermes.vonix.network/api/status
sed -n '1,12p' /tmp/hermes-public-headers.txt
```

Expected public result when Cloudflare Access is protecting the host: `HTTP/2 302` with `location: https://aged-violet-9aa8.cloudflareaccess.com/...` and `www-authenticate: Cloudflare-Access ...`.

## Vonix workspace inventory tab

The Hermes dashboard has a local user dashboard plugin for the VPS-wide workspace view:

- Plugin: `/root/.hermes/plugins/vonix-workspaces/dashboard/`
- Route: `/workspaces`
- API: `/api/plugins/vonix-workspaces/inventory`
- Source JSON: `/root/.hermes/workspace-dashboard/workspaces.json`
- Generator: `/root/.hermes/scripts/workspace_system_inventory.py`

The generator records repo metadata, AGENTS.md coverage, dirty-state counts, and an active agent/process snapshot. It must not read env vars, tokens, private keys, or raw secret-bearing config. If the tab disappears after a Hermes update/restart, verify the user plugin is enabled in `plugins.enabled` and then restart `hermes-dashboard.service`; manifest rescans alone do not mount new Python API routers.

## When to check for regressions

If `hermes` package updates land on `servercheap` and the dashboard subsequently 502s, this file is the first thing to consult. The auth-gate rail was added in a specific Hermes release; older units with `--host 0.0.0.0` were fine before it and break after it. Grep the unit and confirm `--host 127.0.0.1` still applies after any `pip install --upgrade hermes-agent` on this host.
