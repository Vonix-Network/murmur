# cloudflared live-preview failure chain (WebXpress session, 2026-07-17)

Goal: let owner watch a static site at `localhost:8099` live. Host has public IP 65.75.201.39,
`ufw` active (allows only 22/80/443/25700), `cloudflared` present.

## Attempt 1 — `cloudflared tunnel --url http://localhost:8099`
- Tunnel registered OK (trycloudflare URL issued), but every path returned **404**.
- Diagnosis: `localhost` → `::1` (IPv6) via `/etc/hosts`; `python -m http.server 8099`
  binds IPv4 only. cloudflared's connection to the origin failed silently → 404.

## Attempt 2 — `cloudflared tunnel --url http://127.0.0.1:8099`
- Tunnel registered OK, but every path returned **530 (origin unreachable)**.
- `curl --noproxy '*' http://127.0.0.1:8099/` from the same shell returned 200, so the
  server was fine — cloudflared's egress to localhost was being intercepted/blocked.

## Attempt 3 — firewall port (WORKED)
- `ufw allow 8099/tcp comment "WebXpress preview (Hermes)"`
- Server already bound `0.0.0.0:8099` (from `python3 -m http.server 8099`, default bind
  is 0.0.0.0).
- `curl http://65.75.201.39:8099/` → 200; `/logo.png` → 200.
- Owner accessed `http://65.75.201.39:8099/` directly and watched edits live.

## Lessons
- On this host, the ufw-port method beats cloudflared for localhost preview. cloudflared
  is fine for *remote* origins or when no public IP / port-opening is allowed; here it was
  the wrong tool.
- Always know whether the server binds 0.0.0.0 (default for http.server) vs 127.0.0.1.
- The pre-existing system tunnel `cloudflared --config /etc/cloudflared/config.yml` must be
  left alone; filter it with `grep -v config.yml`.
