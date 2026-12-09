# Current stack map

Use this as a map, not live proof. Every row below is a **snapshot**, and snapshots
rot. Re-probe before acting:

```bash
# service identity, one ssh call
timeout 25 ssh vonix 'systemctl is-active venary nyx nyx-control tectonic-preview-responsive hyatlas gamified-realm nginx postgresql@18-main'
# listeners
timeout 20 ssh vonix 'ss -tlnp | awk "NR>1{print \$4, \$6}"'
# nginx vhosts and their upstreams
timeout 20 ssh vonix 'ls /etc/nginx/sites-enabled/; grep -h proxy_pass /etc/nginx/sites-enabled/*.conf | sort -u'
# public path per vhost
for h in vonix.network admin.vonix.network api.vonix.network wiki.vonix.network social.vonix.network docs.vonix.network; do
  printf '%-28s %s\n' "$h" "$(curl -s -o /dev/null -w '%{http_code}' -m 8 https://$h/)"
done
```

Historical detail lives in `references/optimized-split/` and the branch references named at
the bottom of this file. Do not preload the archive.

## Two-host split (this matters more than any port number)

| Host | Identity | Runs |
|---|---|---|
| `ssh vonix` | 162.35.98.134, VPS, ~1.6 GB RAM | All public web services, Postgres, HyAtlas, bots |
| local box | CachyOS laptop, ~15 GiB RAM, native Linux (no `/mnt/c`) | Hermes gateway, all profiles, Jarvis dashboard on the LAN |

`webserver` (65.75.200.189) is **decommissioned**. Never route work there.

## VPS services and listeners

nginx and Postgres front everything; only 80/443 and 22 are public.

| Port | Bound | Process | Serves |
|---|---|---|---|
| 3199 | 127.0.0.1 | node | **Venary** — the upstream behind `admin`, `betaadmin`, `wiki` vhosts |
| 4320 | 127.0.0.1 | node | **Wiki (new, dynamic)** — `vonix-wiki-dev.service`, `/opt/vonix-wiki-dev`, rendered through the `wiki-preview.vonix.network` vhost. Distinct from the legacy wiki SPA on 3199 |
| 3462 | 127.0.0.1 | next-server | Next.js app (docs/preview lane) |
| 3810 | 127.0.0.1 | node | **gamified-realm** (`gamified.vonix.network`), `/api/healthz` |
| 8088 | 127.0.0.1 | tecton-control-plane | Tecton control plane, `/healthz` + `/api/metrics` |
| 19528 | 127.0.0.1 | hyatlas-go | HyAtlas memory service |
| 5432 | 127.0.0.1 | postgres | `postgresql@18-main` |

`nyx`, `nyx-control`, `tectonic-preview-responsive`, and `aetherbound` do **not** appear in the
listener table on their own — Nyx is reached through the Venary upstream or its own socket, and
`aetherbound` is down (see `aetherbound-live-ops`).

### Enabled vhosts

`vonix.network` (+ `www`), `admin`, `betaadmin`, `api`, `agents`, `docs`, `gamified`, `modwiki`,
`preview`, `share`, `social`, `wiki` — all under `vonix.network`; plus `tectonicagents.net`,
`preview.tectonicagents.net`, `privinfo.tectonicagents.net`. A catchall `000-catchall.conf`
returns 404 for anything unmatched.

**A `404` on `/` with `200` on `/health` is a normal API shape, not an outage.**
`api.vonix.network` is exactly this. Probe the health path before reporting a service broken.

## The two wiki surfaces are different things

`wiki.vonix.network` still serves the legacy Venary SPA whose `/api/wiki/*` calls
return `503 wiki_not_configured` — a dead shell. The replacement is the new wiki
at `~/DEV/vonix-wiki` (source) / `/opt/vonix-wiki-dev` (VPS), previewed on
`wiki-preview.vonix.network`.

- It renders `content/**.md` **per request**; `build.mjs` is an exporter only.
  Saving a file is the publish action — there is no rebuild step to run.
- `content/_staging` holds uncurated converted pages and is excluded from the
  build by the `_`-prefix rule, not by being inside the content tree.
- Identity comes from the Rust app: `VONIX_AUTH_BASE` → `GET /api/auth/me` with the
  forwarded `vonix_session` cookie. No wiki user store.
- Do not confuse it with `/opt/veltsupport/wiki` — that is Nyx's markdown corpus,
  not a service root.

## Minecraft estate is NOT on this VPS

The Pterodactyl panel is at **`panel.thegamehosting.com`** (client API, key in the `pterodactyl`
MCP server env). `wings` is inactive on the VPS; do not look for game servers in `systemctl`
there. Server IDs and their state live in the panel — see `pterodactyl-game-server-ops`.

## Hermes runtime on the local box

- Gateway state: `~/.hermes/gateway_state.json` — read `gateway_state`, `platforms`,
  `served_profiles`, `code_version`, `active_work`, `parked_profiles`.
- Profiles: `default`, `jarvis`, `oro`, `venix`. A profile being *served* does not mean it is
  *connected* to a platform — check `platforms`, not `served_profiles`.
- Jarvis runs as **user systemd units**, both `enabled` so they survive reboot —
  check `systemctl --user is-active` before starting anything by hand:
  - `jarvis-dashboard` — `0.0.0.0:9120`, cookie login, creds in
    `~/jarvis-lan-login.txt` (600). Non-loopback bind engages Hermes's auth gate;
    a bare `GET /` answers `302 → /login`, which is health, not an outage.
  - `jarvis-stt` — `127.0.0.1:8820`, local Whisper. `GET /health` is the liveness
    probe; a real transcript needs a `POST /stt` with a WAV.
- LAN address is **DHCP** (`nmcli -t -f ipv4.method connection show <conn>` →
  `auto`), so a pinned IP rots. `avahi-daemon` is active and the box answers
  `<hostname>.local` over IPv4 — prefer the name for anything durable.

## Branch references

Load only the one you need: `remote-vonix-hosts.md`, `veltsupport-active-stack.md`,
`hermes-dashboard-cloudflared.md`, `tecton-control-plane-standup.md`, `service-deployment.md`,
`secret-safe-config.md`, `data-and-storage.md`.

Use `project-locations` or a product-specific skill when the request names a product. Do not
route Venix requests through Venary by default.
