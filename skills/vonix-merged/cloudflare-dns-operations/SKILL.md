---
name: cloudflare-dns-operations
description: Evidence-gated Cloudflare DNS operations for Vonix domains, including IPv4-forced API access, Minecraft DNS-only A/SRV cutovers, wildcard behavior, public propagation checks, and verified announcements.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: devops
---

<!-- provenance: hermes-oro:devops/cloudflare-dns-operations sha256:d9f6802d9d947ad9; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Cloudflare DNS Operations

Use this skill for owner-authorized Cloudflare DNS inspection or mutation on Vonix domains, especially Minecraft hostnames. It is an operations skill, not a permission grant: DNS writes are external R3 state and must remain bounded, read back, and independently verified before any announcement.

## Trigger conditions

Load when the task involves:

- creating, updating, or removing `*.vonix.network` DNS records;
- mapping a Minecraft hostname to an origin IP/port;
- troubleshooting Cloudflare API zone access;
- retiring an old game-server hostname;
- verifying DNS propagation before a Discord announcement;
- creating or verifying a DNS-only A record for a Headscale/Tailscale control plane or embedded DERP endpoint.

For the Vonix stack map, also load `vonix-network`. For official Discord channel delivery, use `venary-admin-api` when its PAT route is available; otherwise use the approved direct-Discord fallback and read the message back.

## Non-negotiable safety

1. Classify DNS mutation as R3. Unknown scope fails closed.
2. Require explicit owner authority for the record change and any external announcement.
3. Never print, echo, persist, or transmit token values. Inspect credential-bearing config only structurally.
4. Query the zone and all records for the exact hostname before mutation.
5. Do not remove a wildcard, unrelated record, or other subdomain as cleanup without separate scope.
6. Cloudflare orange-cloud proxy is not valid for ordinary Java Minecraft TCP. Minecraft A records must be DNS-only.
7. A successful API request is a candidate result, not acceptance. Require API after-state, public resolver checks, origin TCP, live server state, and independent verification.
8. Do not require a Cloudflare token merely because Certbot runs on the target. Require it only when DNS-01 automation or a Cloudflare DNS mutation is in scope.

## Certificate challenge decision

Decide certificate coverage and challenge type before asking the owner for credentials:

- **Wildcard coverage** (`*.zone`) requires DNS-01. Use a least-privilege DNS token or manual `_acme-challenge` TXT updates; HTTP-01 cannot issue wildcard certificates.
- **Exact hostnames only** can use HTTP-01 after public DNS points to the target and port 80 reaches nginx. This path does not need a Cloudflare API token, but every hostname must be listed and future subdomains are not covered.

For a DNS-01 token, require `Zone -> DNS -> Edit` plus `Zone -> Zone -> Read`, restrict resources to the named zones, and remove unrelated Account permissions. Treat the token name or dashboard label as non-authoritative; inspect the actual permission rows and resource scope.

When an owner supplies a token from local WSL, distinguish local storage from target installation. Transfer it by stdin over the approved SSH alias, verify only the target file path, owner, mode, field presence, and sanitized API status, then run Certbot. Never print the value or place it in shell argv.

## Public HTTPS service: tunnel first, port-forward only after a check

For any non-Minecraft service that must be reachable from the internet, a
Cloudflare Tunnel is the default, not a preference — it opens zero inbound ports,
keeps the origin IP out of DNS and CT logs, and has a one-step kill switch (stop
the service or delete the tunnel). A forwarded port is a standing hole someone
must remember to close.

Check the egress address before promising either:

```bash
curl -4 -s --max-time 10 https://api.ipify.org
```

A result in CGNAT space (`100.64.0.0/10`) or a carrier range means a router
port-forward is **not possible at all**, so proposing one sends the owner chasing
an unachievable step. Re-check rather than asserting a remembered address — ISP
and failover changes move it.

`cloudflared` needs no inbound rule and no HTTP-01 certificate: Cloudflare
terminates TLS. If the tunnel is the route, do not also plan certbot work.

### A tunnel origin must count real visitors, not loopback

Any app the tunnel fronts sees **every** visitor as `127.0.0.1`. An origin that
rate-limits, caps sockets, or throttles logins **per client IP** therefore puts
all public traffic into one bucket: normal concurrency hits the cap, the app
starts answering `429`, and the UI hangs on "connecting" with no visible reason.
It is invisible in a local test, because localhost traffic rarely exceeds the cap.

Fix it on the origin, not the tunnel: set the trust-proxy flag and read
`cf-connecting-ip` (cloudflared sets it) before `X-Forwarded-For`, and honour
those headers **only** when that flag is on — otherwise a directly reachable
origin lets any client forge its address. Verify by emulating the tunnel with a
local proxy that injects distinct `cf-connecting-ip` values, then separately
with one shared value to prove the cap still holds. Also test the client on
refusal: a silent retry loop renders as a permanently disabled button rather
than an error, which is what makes this class of bug so hard to report.

### Ingress path allowlist — the object that actually bounds exposure

`cloudflared` ingress rules **match** paths; they cannot rewrite them. That single
fact decides the public URL shape, so settle it before writing the config.

Expose an explicit set of paths per hostname and let a hostwide 404 catch the
rest. Use an alternation, never a subtree wildcard:

```yaml
ingress:
  - hostname: <host>
    path: ^/p/<profile>/v1/(chat/completions|responses|models|capabilities)(/[A-Za-z0-9_-]+)?$
    service: http://127.0.0.1:8642
  - hostname: <host>
    service: http_status:404      # hostwide catch-all
  - service: http_status:404      # required terminal rule
```

A subtree form like `^/app(/.*)?$` looks equivalent and is not: it silently
passes sibling endpoints such as a browser-control ticket minter, an artifact
uploader, or a jobs API. An allowlist is also forward-safe — a route the origin
adds later stays dark until it is listed.

### Distinguish a disconnected tunnel from a rejected path

Read the status code before debugging DNS, TLS, or auth:

- **`530`** = Cloudflare error 1033, **no connector**. The tunnel is registered but
  no `cloudflared` process is connected. Confirm with
  `cloudflared tunnel info <name>` — healthy prints a `CONNECTOR ID` row, dead
  prints "does not have any active connection".
- **`404`** = connected, and the ingress rules rejected that path. Correct
  intermediate state while the origin is still being built.

### Run the tunnel as a service, never as an agent background job

A `cloudflared ... run` started as a session background job dies when the session
ends, and the hostname that worked earlier starts returning `530`. Install a
**systemd user unit** instead (`Restart=always`, `WantedBy=default.target`,
`systemctl --user enable --now`). With linger enabled
(`loginctl show-user <user> -p Linger`) it survives logout and reboot and needs no
root — preferred when the origin is owner-owned, since the unit must run as that
user to reach their loopback port. Include `~/.local/bin` in the unit's `PATH`
when `cloudflared` is a user-local binary.

Create DNS with a **deny-all** ingress first (every path `http_status:404`), bring
the origin up, then swap in the allowlist. The hostname is then provably closed
for the whole configuration window instead of briefly open.

Reuse caution: `cloudflared tunnel list` before creating one. A dormant tunnel
from an earlier setup carries unknown ingress history; a dedicated tunnel is the
safer default, and unfamiliar tunnels get reported, not repurposed or deleted.

## Headscale with embedded DERP: direct-origin exception

Headscale with an owner-requested embedded DERP/STUN endpoint is an explicit direct-origin exception to the normal tunnel-first guidance. Keep the exact A record DNS-only (`proxied=false`) so UDP 3478 reaches the VPS; retain the existing TCP 443 TLS vhost and do not change the home router. Query the exact hostname and all record types before mutation, change only that record, and verify the Cloudflare after-state plus public resolver answers before removing any temporary `/etc/hosts` bootstrap mapping.

## Canonical workflow

### 1. Preflight and scope

Record the exact:

- Cloudflare zone name;
- hostname;
- origin IP;
- Minecraft port;
- record delta (A, CNAME, SRV, or deletion);
- whether a portless hostname is actually required.

Use the owner’s Minecraft cutover default: create the DNS-only A record and the `_minecraft._tcp.<host>` SRV record as a pair, so the public connection name is portless. If a portless hostname is not desired, explicitly record that decision and announce `<host>:<port>` instead. For SRV, use priority/weight/port/target fields, verify the authoritative record separately from the A record, and do not claim portless connectivity until public SRV queries pass.

When retiring a Minecraft hostname, query **all record types** for the exact old name and its `_minecraft._tcp.<old-host>` name. Remove the obsolete explicit A and SRV records that match the owner’s retirement scope, capturing each ID/content first. Never treat removal of only the A record as complete retirement when an old SRV can still direct clients to the retired hostname.

### 2. Resolve and verify the token safely

Resolve the approved token from the configured Hermes/env path without exposing its value. Emit only source path, presence, and length if needed.

Before mutation, verify:

- `GET /client/v4/user/tokens/verify`;
- `GET /client/v4/zones?name=<zone>&status=active`.

Confirm the zone ID by API response; never invent it from memory.

### 3. Diagnose route-specific Cloudflare failures

On the Vonix host, the default dual-stack route can select IPv6 and hit Cloudflare's IP access policy even when the token and zone permissions are valid. A `401`/`403` from the normal path does not prove that zone access is absent.

Retry through a pinned IPv4 path before escalating:

- `curl -4`, or
- a short Python HTTPS client that resolves `api.cloudflare.com` to IPv4 and connects with SNI `api.cloudflare.com`.

Keep the token inside the process; do not put it in shell argv, command history, or printed output. Emit only HTTP status, `success`, and sanitized error metadata.

### 4. Apply the smallest idempotent delta

For a Minecraft hostname, the normal target is the paired cutover:

```text
A <host> → <origin-ip>, proxied=false, TTL=120
SRV _minecraft._tcp.<host> → priority=1, weight=1, port=<port>, target=<host>, proxied=false, TTL=60
```

Create each record only when absent. If conflicting records exist, stop and inspect instead of silently widening scope.

For retirement, delete only the exact old record after capturing its ID and content. Keep a sanitized evidence object with before-state, action statuses, record IDs, and after-state.

### 5. Verify the live path

Do not announce until all gates pass:

- Cloudflare API after-state matches the intended A/SRV delta;
- `dig` from `1.1.1.1`, `8.8.8.8`, and `9.9.9.9` returns the intended A address and expected `_minecraft._tcp.<host>` SRV;
- if a retired SRV is briefly cached, re-query after its TTL and do not reverse the authoritative deletion;
- origin `<ip>:<port>` accepts TCP;
- Pterodactyl/live service state is running;
- boot log has a real `Done (` readiness marker;
- required Vonix mods initialize;
- no fatal mod-loading or OOM marker appears;
- actual independent verifier accepts the combined result.

### 6. Wildcard behavior

Removing an explicit `sunlitmon.vonix.network` A record, for example, may still leave that name resolving to Cloudflare anycast because a zone-wide wildcard matches it. That is not evidence the explicit record remains. Verify the record through Cloudflare API and do not delete the wildcard without broad owner scope.

### 7. Announcement

Official Vonix channel posts should use Venary's `/api/admin/discord/send` with an approved PAT when available. If PAT delivery is unavailable but the owner authorized the target post, use the direct Discord REST fallback with the bot token without exposing it, then fetch the exact message by ID and verify the embed title/content.

State the exact connect hostname and port. Do not claim portless connectivity unless the SRV record exists and has been independently verified.

## Evidence contract

Store sanitized evidence under `/tmp` or the task evidence directory. Include:

- token verification status and zone lookup status (never the token);
- before/after Cloudflare records;
- HTTP statuses and record IDs;
- public resolver answers;
- TCP check;
- server readiness and mod evidence;
- independent verifier verdict;
- Discord message ID and read-back status, if announced.

A worker self-report, cached DNS answer, service-active state, or checklist claiming execution is insufficient.

## Pitfalls

- **`cloudflared tunnel route dns <name> <host>` can attach the record to the
  WRONG tunnel.** It resolves the tunnel by name and, in a home directory holding
  several tunnels, can bind an existing hostname to an unrelated tunnel id. After
  routing, read the record back (`GET /zones/<z>/dns_records?name=<host>`) and
  confirm the CNAME target is `<expected-tunnel-uuid>.cfargotunnel.com`. Repair
  with a `PUT` on the record id, never delete-and-recreate.
- **`cloudflared tunnel info <name>` can print a different tunnel's details** when
  the name does not resolve as expected. Pass the tunnel UUID when verifying
  connector state.
- Treating a per-IP limit as fine because it works on localhost; behind a tunnel
  it is effectively a global limit.

- **`cloudflared tunnel ingress validate` returning OK does not mean the path
  rules classify correctly.** It only proves the file parses. A rule can validate
  and still route everything to the origin. Test each rule against real URLs: `cloudflared tunnel --config <f> ingress rule <url>` — expect the origin service
  for allowed paths and `http_status:404` for denied ones. Gate the *negative*
  cases; they are the ones that fail open.
- Misdiagnosing IPv6/IP-lock rejection as missing `Zone:DNS:Edit` access.
- Using an orange-cloud record for raw Minecraft TCP.
- Deleting a wildcard because the retired hostname still resolves.
- Adding SRV without explicit scope or announcing a portless address without SRV.
- If public resolvers temporarily return the retired SRV immediately after deletion, do not re-create it or broaden the deletion. Re-query after the old TTL/negative-cache window and compare against the authoritative Cloudflare after-state; public propagation is a verification timing issue, not permission evidence.
- For release announcements that request an image, use an official project image (for example, the verified Modrinth/CurseForge project icon), verify the image URL returns an image before sending, include it as the embed image, and read back both the message and image URL.
- Announcing immediately after Cloudflare API success without public DNS/TCP/live-server verification.
- Treating `curl https://<host>/health` as public-DNS evidence while `/etc/hosts` maps the hostname to the origin; use `dig @<resolver>` or DNS-over-HTTPS and test the returned public address separately.
- Using Hermes plain messaging for an official Vonix channel when Venary PAT delivery is available.
- Printing tokens while debugging auth or passing them on command lines.

## Detailed reference

See `references/cloudflare-dns-cutover.md` for the compact, rerunnable cutover and verification runbook.
See `references/tunnel-path-allowlist-serving.md` for serving a **loopback** origin
through a tunnel: `cloudflared tunnel login` as the no-API-token provisioning path,
the name-vs-UUID-is-not-a-hostname confusion, per-URL ingress gates, the deny-all
first sequence, `530`-vs-`404` triage, and the durable user unit.
See `references/cloudflare-access-tunnel-provisioning.md` when the route must also
carry a Cloudflare Access application and policy.
