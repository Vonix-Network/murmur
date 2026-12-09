# Serving a loopback origin through a tunnel, path-allowlisted

## When to Use

Load when a localhost-bound service must be reachable from a cloud client (an
agent on someone else's VM) and the goal is *deny-by-default at the edge* rather
than Cloudflare Access. Covers provisioning without an API token, ingress path
allowlisting, edge-first sequencing, and running the tunnel durably. For the
Access-application route use `cloudflare-access-tunnel-provisioning.md`.

## Tunnel beats a port-forward when the egress is CGNAT

Check `curl -4 -s https://api.ipify.org` before proposing a router forward. A
carrier-grade-NAT address (and many residential connections) cannot accept
inbound at all, and a tunnel is also the safer shape regardless: `cloudflared`
dials **out** over 443, so no inbound port is open, the origin IP never appears in
DNS or certificate transparency, and the kill switch is stopping one service.

## The tunnel name and the tunnel ID are not hostnames

The tunnel name (`hermes-muse`) and its UUID are identifiers, not DNS records.
On a zone with a proxied `*` wildcard, requests to `<name>.zone` and
`<uuid>.zone` **resolve and return a generic 404** instead of failing loudly — so
the owner trying those hostnames sees "not responding" with no error explaining
why. State the actual routed hostname explicitly, and say up front that the
name/ID are not addresses.

## Browser login sidesteps a dead API token

`cloudflared tunnel login` opens a browser, has the owner pick the zone, and
writes `~/.cloudflared/cert.pem`. With that file, `tunnel create`, `tunnel route
dns` and `tunnel run` all work with **no API token at all**. When an API token is
invalid or absent, reach for this before declaring the work blocked — it is the
first-party path, not a workaround. Never print the cert or paste it into chat;
report only that `cert.pem` exists with mode `0600`.

## Path allowlist: explicit alternation, never a subtree match

`cloudflared` ingress matches paths but **cannot rewrite them**, so the public
URL keeps the origin's real prefix (for a multiplexed Hermes profile that means
`/p/<profile>/v1/...`, which is ugly but unavoidable — do not promise a clean
short path).

A subtree regex like `^/p/<p>/v1(/.*)?$` validates fine and silently forwards
**every** sibling route under that prefix. On a real service that leaked a
browser-control ticket minter and a file-upload endpoint. Enumerate the allowed
routes instead:

```yaml
- hostname: <host>
  path: ^/p/<p>/v1/(chat/completions|responses|models|capabilities)(/[A-Za-z0-9_-]+)?$
  service: http://127.0.0.1:8642
- hostname: <host>
  service: http_status:404      # hostwide catch-all, never the origin
- service: http_status:404      # required terminal rule
```

An allowlist also fails safe over time: a route the origin adds later stays dark
until someone adds it here, whereas a denylist leaks whatever is new.

## Verify per-URL before deploying

Both commands work offline against a candidate config — use them as the gate
instead of deploying and probing:

```bash
cloudflared tunnel --config cfg.yml ingress validate
cloudflared tunnel --config cfg.yml ingress rule https://host/some/path
```

`ingress rule` prints the matching rule, so it proves *which* decision a URL gets.
Keep a negative table and re-run it after any regex edit: traversal
(`/allowed/../../../admin`), sibling prefixes, the default-profile unprefixed
path, and each known-sensitive route. This is what catches an over-broad regex
before it is internet-facing.

## Sequence: edge locked before the origin exists

Create the DNS record with a **deny-all** ingress (every path → `http_status:404`)
first, then bring the origin up, then swap in the allowlist. The hostname is then
provably closed at the edge the whole time the origin is being configured, rather
than briefly open. A public `404` on every path is the correct intermediate
state; `530` is not.

## `530` / error 1033 means no connector, not bad config

An unauthenticated request returning Cloudflare `530` (error 1033) means the
tunnel is registered but **no `cloudflared` process is connected**. Distinguish it
from `404` (connected, ingress rejected the path) before debugging DNS or auth.
Confirm with `cloudflared tunnel info <name>` — a healthy tunnel lists a
`CONNECTOR ID` row; a dead one prints "does not have any active connection".

### Never run the tunnel as a foreground/background job in an agent session

A `cloudflared ... run` launched as a session background job dies when the
session turns over, taking the connector with it — the symptom is a hostname that
worked earlier now returning `530`. Install a **systemd user unit** instead
(`~/.config/systemd/user/<name>.service`, `Restart=always`, `WantedBy=default.target`,
`systemctl --user enable --now`). With linger enabled
(`loginctl show-user <user> -p Linger`) a user unit survives logout and reboot and
needs no root — prefer it over the system-unit variant when the origin is
owner-owned, since the unit must run as that user to reach their loopback port.
The user unit needs `PATH` including `~/.local/bin` when `cloudflared` is a
user-local binary.

## Reusing an existing tunnel

List first (`cloudflared tunnel list`). A dormant tunnel from an earlier setup may
carry unknown ingress history and its credentials file may be stale; a dedicated
tunnel for a new endpoint is the safer default. Leave unfamiliar tunnels alone
and report them rather than repurposing or deleting them.
