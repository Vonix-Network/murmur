---
name: roku-ecp-control
description: Use for Roku ECP control: POST delay, discovery, deploy.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: devops
---

<!-- provenance: hermes-oro:devops/roku-ecp-control sha256:a59fb5b9a07df7a9; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Roku ECP control and roku-mcp deployment

## When to Use

- Deploying, running, or debugging `roku-mcp` or any Roku ECP client.
- A keypress / launch / power / volume call "fails" against real hardware
  while device-info reads work.
- Wiring a remote agent (Muse, a bridge, a connector) to a Roku on a home
  LAN through a tunnel.
- Taking TV control down again, or re-enabling it after an owner stop.

Support files: `scripts/ecp_probe.py` (deterministic discovery + GET/POST
latency probe), `templates/roku-mcp.service` (hardened standard unit),
`templates/roku-mcp-relay.socket` + `templates/roku-mcp-relay.service`
(socket-activated tunnel relay).

## The 5-second POST trap (read this first)

**Roku firmware holds the `202 Accepted` response to a `POST` for ~5.0 s
before it reaches the socket.** A `GET` on the same host answers in ~10 ms.

Measured on a 43" Element Roku TV, Roku OS 16.0.4 — every variant was
identical 5.03 s: keep-alive, `Connection: close`, write half-close
(`shutdown(SHUT_WR)`), `Transfer-Encoding: chunked`, and no
`Content-Length`. So it is inherent firmware pacing, **not** a connection,
body, or half-close problem. Do not chase those.

Consequences:

- An HTTP client with a single 5 s timeout fails **every** mutating call
  with an opaque `error sending request ... -> operation timed out`, while
  reads keep working. It looks like the TV rejects commands; it does not —
  the TV already accepted them.
- Give POST its own ceiling of at least 15 s (3x the floor). Keep GET
  short (5 s) so a powered-off TV still fails fast.
- One keypress = ~5 s wall-clock. A 20-step volume call = ~100 s. Budget
  caller timeouts accordingly; batching steps inside one HTTP request does
  not help because each keypress is its own POST.
- Diagnose with **byte-level socket probes**, not curl. `curl` hides the
  delay behind its own defaults. Time `sendall` → first response byte.

When a transport error has no cause attached, walk the
`std::error::Error::source()` chain (Rust) before concluding anything —
reqwest's `Display` is a single opaque line and hides the real reason.

## Discovery

- SSDP `M-SEARCH` to `239.255.255.250:1900` with `ST: roku:ecp`. The reply
  carries `USN: uuid:roku:ecp:<SERIAL>`, `Server: Roku/<os>`, and
  `LOCATION: http://<ip>:8060/`.
- Multicast is **link-local**: the client must sit on the TV's own L2
  segment. It does not cross VLANs, subnets, VPNs, or WireGuard. A server
  reached over a tunnel still discovers fine **as long as the server
  process itself is on the TV's LAN**.
- A router on the same segment answers `ssdp:all` with IGD replies — filter
  on `ST: roku:ecp` or on `Server: Roku/`, not on "any SSDP responder".
- `GET /query/device-info` gives serial, model, `software-version`,
  `power-mode`, and `user-device-name`; use it to identify a responder.

## Deploying roku-mcp

- Only required env var is `MCP_API_KEY`. `ROKU_HOST` is an optional
  override; leave it unset and let discovery work. Set `ROKU_SERIAL` only
  if discovery returns more than one Roku.
- Bind to the tunnel address, not `0.0.0.0` and not loopback, when the
  consumer arrives over a tunnel. Binding `127.0.0.1` makes the tunnel leg
  unreachable; the health check silently proves the wrong thing.
- Measure the footprint before claiming it is light: `MemoryPeak` from
  `systemctl show` plus RSS sampling under a concurrent wave. A
  `current_thread` Rust axum service running this shape measured ~2.8 MiB
  idle, ~3.4 MiB under 40 requests, ~72 ms CPU total.

## Relay leg without a resident process

For VPS → WireGuard → LAN-box, prefer socket activation over nginx `stream`
or socat: `systemd-socket-proxyd` with `--exit-idle-time=60`. The socket
stays listening while the proxy process exits after the idle window, so
idle RSS is **zero** and connections still trigger instant re-activation.
Verify the cycle explicitly (sleep past the window, confirm the socket
still listens, then confirm a request re-activates it) — do not assume it.

Bind the relay to `127.0.0.1` and let the consumer reach it over its
existing SSH route (`ssh -L`). Then confirm `ss -tln` shows **no**
`0.0.0.0:<port>` listener: a relay that quietly binds publicly is the whole
risk on a service with no auth beneath it.

## Authorization model

- Roku ECP has **no authentication**. Anything that can reach port 8060
  controls the TV. Never port-forward or publicly expose 8060.
- Keep the bearer key on the `roku-mcp` side even when the path is a private
  tunnel — tunnel reachability is not authorization.
- Cloudflare Tunnel exposure is only acceptable behind Cloudflare Access
  with a Service Token, **plus** the server's own bearer check as a second
  independent lock.
- Keep the server bound to the tunnel address alone (`10.x.x.x:PORT`), never
  `0.0.0.0`. Confirm with `ss -tln` that no wildcard listener exists — a
  wildcard bind silently re-exposes an unauthenticated protocol on every
  interface, and the `/health` check still passes so nothing looks wrong.

## Bearer handoff to the consumer's host

When the consumer agent must present the bearer at call time and must never
read it from chat, deliver the value to a **root-only file on the consumer's
host**, then prove four separate facts. Never paste the value into a chat
reply, a command argument, or a remote command string.

1. **Check the target first** — if the file already exists, stop and inspect
   before overwriting someone else's credential.
2. **Stream it over stdin**, sourced from the protected file, so the value
   never enters an argv or a shell history:
   ```sh
   grep '^MCP_API_KEY=' /opt/roku-mcp/.env | cut -d= -f2 | tr -d '\n' | \
     ssh -o BatchMode=yes host \
     'umask 077; cat > /etc/roku-mcp.key; chown root:root /etc/roku-mcp.key; chmod 0600 /etc/roku-mcp.key'
   ```
   Write the value **only**, with no trailing newline — a consumer doing
   `cat $(cat file)` or header interpolation breaks on a stray `\n`.
3. **Prove identity without printing it** — compare `sha256sum` of the file
   against a sha256 of the source computed on the source host. Equal hashes
   is the proof; never echo the value to compare it.
4. **Prove it is usable and still restrictive** — read the key *from that
   file* inside a gate script and run a real authenticated call, assert a
   wrong bearer still returns `401`, and assert a non-root user is denied:
   ```sh
   setpriv --reuid=nobody --regid=nogroup --clear-groups cat /etc/roku-mcp.key
   ```
   Mode bits alone are not proof; `setpriv` actually attempts the read.

Also confirm the shape: byte count, line count `0`, no trailing newline, and
the expected charset. Then grep the repo and scratch dirs for the value to
show it landed nowhere it shouldn't.

Report the duplication honestly: a delivered key means the secret now exists
twice (server-side env plus consumer-side file). That is inherent to the
split, not a mistake to hide — state it and offer the single-source options
(a distinct key per consumer, or the consumer fetching from the server host)
rather than implying one source of truth.

## Teardown and re-enable

An owner stop means control is off everywhere, verified — not reported from
someone else's message.

```sh
sudo systemctl disable --now roku-mcp     # stop + drop the boot link
```

`disable` alone is not proof it stays down. Verify all of:

- `systemctl is-active` → `inactive`, `systemctl is-enabled` → `disabled`,
  and `systemctl show -p UnitFileState` → `disabled`.
- The boot symlink is gone: `[ -L /etc/systemd/system/multi-user.target.wants/roku-mcp.service ]`.
  A lingering `.wants` link is exactly the thing that restarts it on reboot,
  and `is-enabled` can read `disabled` while a stale link survives.
- `pgrep -c roku-mcp` → `0`, and `ss -tln` shows no listener on the port.
- `curl` refuses from **every** hop: the server's own loopback, its tunnel
  address, and the relay host reaching across the tunnel.

For the relay leg, confirm `roku-mcp-relay.socket` is `inactive` **and**
`disabled`, zero `systemd-socket-proxyd` processes, and no 8787 listener
anywhere (not even loopback).

**Verify a sibling's claimed teardown independently.** When another operator
or agent reports "I already disabled my side," run the checks on that host
before reporting the system as off. Relaying their claim makes your report
only as good as their word, and the whole point of a stop is that nothing is
reachable.

Leave the unit files, binaries, and credentials in place unless deletion was
requested — an inert unit is a one-command re-enable, while removal forces a
rebuild and re-key. State plainly which of the two you did.

## Device prerequisites

- Roku OS 14.1+: Settings → System → Advanced system settings → **Control
  by mobile apps** must be **Enabled**, or keypresses are refused.
- The `search/browse` endpoint was removed in OS 12; it now types the
  literal string "keyword". Do not build on it.
- Deep linking (`POST /launch/<id>?contentId=...&mediaType=...`) still works
  and is the supported machine path.

## Verify before reporting success

Run the full gate set through the **exact** path the consumer will use, not
just on the server's own loopback: unauthenticated → 401, wrong bearer →
401, `initialize`, `tools/list` (assert the tool **count**), discovery,
the `invalid key` rejection, and one real write that changes observable TV
state. A 200 on `/health` proves neither auth nor the ECP hop.
