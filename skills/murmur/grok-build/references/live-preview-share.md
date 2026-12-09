# Live preview share — ip:port vs tunnel (owner watching progress)

From the WebXpress session (2026-07-17): the owner wanted to watch the build update live
while Hermes + Grok edited files. Two approaches, and which won.

## ip:port (what the owner actually wanted, and it worked)
- The server was a plain `python3 -m http.server 8099` bound to `0.0.0.0`.
- Box had a public IP and `ufw` active — only SSH/80/443/25700 were open, so :8099 was
  blocked by default.
- Fix: `ufw allow 8099/tcp comment "WebXpress preview (Hermes)"`. Then
  `http://<public-ip>:8099/` is reachable externally. Clean, no extra process, serves the
  live working directory so edits show on refresh.
- Owner preference: "We could just access from ip:port if you just open the port?" →
  simpler than a tunnel, no third-party dependency.

## cloudflared tunnel — why it failed here (do not repeat blindly)
- `cloudflared tunnel --url http://localhost:8099` returned **404 / 530** for every path.
- Root cause: `localhost` resolved to IPv6 `::1`, but `python -m http.server` only binds
  IPv4 `0.0.0.0`. cloudflared's upstream connection to `localhost` hit nothing.
- Fix if you must tunnel: `cloudflared tunnel --url http://127.0.0.1:8099` (force IPv4).
- Also: a separate persistent system `cloudflared` (`/etc/cloudflared/config.yml`) existed
  on the host — don't kill that one; only manage your ad-hoc `--url` process.
- `pkill -f "tunnel --url"` is risky: it can match your own shell command and self-kill
  (exit -15). Kill by explicit PID instead.

## Verify the preview is actually reachable (not just "server up")
```
curl -s -o /dev/null -w "local -> %{http_code}\n" http://127.0.0.1:8099/
curl -s -o /dev/null -w "external -> %{http_code}\n" http://<public-ip>:8099/
```
Both should be 200. If external is 404 but local is 200 → firewall/ufw or bind issue.
