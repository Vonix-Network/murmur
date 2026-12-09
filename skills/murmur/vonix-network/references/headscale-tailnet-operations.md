# Private Headscale/Tailscale tailnet operations

Use this reference for an owner-authorized private tailnet joining a production VPS, a home Linux host, and later nodes. It is a direct-origin networking operation: classify it as R3/R4 when it changes public DNS, firewall exposure, production services, credentials, or routes into a real LAN.

## 1. Freeze scope before effects

Record the exact VPS alias/IP, public Headscale hostname, existing HTTPS vhost/certificate, node hostnames, home LAN CIDR, allowed new exposure, and rollback paths. The normal narrow scope is an existing TCP 443 listener plus UDP 3478 for embedded DERP/STUN; do not change the home router. Inspect first:

```bash
ssh "$VPS" 'systemctl is-active nginx; ss -lntup; ufw status numbered'
ssh "$VPS" 'dpkg-query -W headscale tailscale 2>/dev/null || true; systemctl is-enabled headscale tailscaled 2>/dev/null || true'
systemctl is-active tailscaled 2>/dev/null || true
```

Also query public DNS independently of any local bootstrap override. A temporary `/etc/hosts` entry can make `curl https://<host>/health` hit the origin while public resolvers still return Cloudflare anycast; use `dig @<resolver>` or DNS-over-HTTPS and record the origin and public answers separately.

## 2. Install reproducibly

Install Headscale from a pinned release and the official Tailscale repository only after checking the target OS, package state, and service inventory. Verify the published checksum before `apt install`; Headscale checksum manifests use the checksum in field 1 and the package filename in field 2:

```bash
PKG="headscale_<version>_linux_amd64.deb"
expected=$(awk -v p="$PKG" '$2==p {print $1}' checksums.txt)
actual=$(sha256sum "$PKG" | awk '{print $1}')
test -n "$expected" && test "$actual" = "$expected"
```

Run multi-line remote work through a quoted heredoc (`ssh "$VPS" 'bash -s' <<'EOS' ... EOS`) rather than nested `ssh "...awk '...'"` quoting; the heredoc keeps the remote shell's `$`, quotes, and awk program intact. Never put auth keys or other secrets on argv or in logs.

## 3. Configure the direct HTTPS control plane and embedded DERP

Keep Headscale on loopback and use a dedicated existing-nginx HTTPS server block:

```yaml
server_url: https://<headscale-host>
listen_addr: 127.0.0.1:8080
node:
  expiry: 0
 derp:
  server:
    enabled: true
    ipv4: <vps-public-ip>
    ipv6: ""
  urls: []
  auto_update_enabled: false
```

Match the installed release's actual config schema and indentation; the sample above is illustrative. Keep metrics/debug on loopback, proxy the control path with HTTP/1.1 and forwarded headers, run `nginx -t`, reload, and read back the origin `/health` with the real SNI and certificate. Do not expose a second public metrics listener.

A validation command can initialize the embedded DERP private-key file as the invoking user. If `headscale configtest` or another root-run probe creates `/var/lib/headscale/derp_server_private.key`, repair ownership before restarting rather than accepting a crash loop:

```bash
chown headscale:headscale /var/lib/headscale/derp_server_private.key
chmod 0600 /var/lib/headscale/derp_server_private.key
systemctl restart headscale
systemctl is-active headscale   # must be exactly active, not activating
systemctl show headscale -p NRestarts --value
```

Read the journal whenever the unit reports `activating`; `Restart=always` can hide a permission/config failure behind repeated starts.

## 4. Bootstrap nodes without interactive sign-in

Create one Headscale user, then mint a short-lived reusable bootstrap key only for the two initial nodes. Keep it in a root-only file (`umask 077`, mode `0600`), use `tailscale up --auth-key=file:<path>`, and remove the file after both nodes are online. Revoke the reusable bootstrap pre-auth key after registration; registered nodes do not need the key to remain valid.

Use explicit client flags so the VPS consumes the home route and the laptop preserves its normal DNS:

```bash
# VPS
sudo tailscale up --login-server=https://<headscale-host> \
  --auth-key=file:<bootstrap-file> --hostname=vps \
  --accept-dns=false --accept-routes=true

# Home laptop/subnet router
sudo sysctl -w net.ipv4.ip_forward=1
sudo tailscale up --login-server=https://<headscale-host> \
  --auth-key=file:<bootstrap-file> --hostname=laptop \
  --accept-dns=false --accept-routes=false \
  --advertise-routes=<LAN_CIDR> --snat-subnet-routes=true
```

Persist forwarding in a dedicated `/etc/sysctl.d/` file without overwriting an unrelated file. `--accept-routes=true` on the VPS is required for it to consume the laptop's advertised LAN route; route advertisement alone does not install a route on the VPS.

Read the available route back and approve exactly the intended CIDR:

```bash
headscale nodes list-routes
headscale nodes approve-routes --identifier <laptop-id> --routes <LAN_CIDR>
headscale nodes list-routes
```

The final table must show the CIDR as `Approved`, `Available`, and `Serving (Primary)`.

## 5. Mint later-node credentials safely

A key is not bound to a hostname; the joining client supplies `--hostname=muse`. For a later node, omit `--reusable` and use a bounded expiry:

```bash
headscale preauthkeys create --user <user-id> --expiration 24h > <protected-key-file>
chmod 0600 <protected-key-file>
```

Verify only sanitized metadata (`reusable=false`, `used=false`, owner, expiry). Transfer the key into a mode-0600 key-only artifact and deliver it as a file attachment, never as message text, logs, command output, or an evidence packet. Remove temporary server copies after a verified transfer. The report may state the path, mode, intended hostname, and expiry; it must not contain the key value.

## 6. Verification gates

Run fresh checks after setup and again after restarting the involved services:

```bash
headscale nodes list
headscale nodes list-routes
sudo tailscale status --json    # emit only BackendState, HostName, Online, TailscaleIPs
sudo tailscale debug prefs      # inspect AdvertiseRoutes/NoSNAT without printing keys
```

Require both nodes online with stable tailnet addresses, `expiry: null` in the node readback, and `node.expiry: 0` in config. Prove the actual paths, not just control-plane state:

```bash
tailscale ping --c=3 --until-direct=false <peer-tailnet-ip>
# run from each node
ip -4 route get <real-lan-device>
ping -c 3 -W 3 <real-lan-device>   # from the VPS, must select tailscale0/table 52
```

For embedded DERP, obtain the numeric region ID from `tailscale debug derp-map` and call `tailscale debug derp <region-id>`; the command expects the numeric ID, not the region code. Accept an IPv4 DERP/STUN success, but report an IPv6 error when the deployment intentionally has no IPv6 address. A single-region warning is an availability warning, not proof that embedded DERP is disabled.

For service-survival proof, require `is-enabled` and exact `active` for Headscale, nginx, and tailscaled; restart each one in a controlled sequence; wait for settle; re-read `NRestarts`, listeners, HTTPS health, node online state, both tailnet pings, route approval, and the real LAN-device ping. `active` alone is not a user-path health proof.

## 7. Public DNS completion and cleanup

For a Headscale hostname that must carry embedded DERP/STUN, make the exact A record DNS-only and point it to the VPS. An orange-cloud proxy can serve HTTPS while still preventing UDP 3478 from reaching the origin. Query the Cloudflare record before mutation, change only the named record, read back `proxied=false`, then verify A answers from multiple public resolvers or DoH and verify the origin certificate/HTTPS path.

If a temporary direct-origin `/etc/hosts` mapping was used for bootstrap, keep it until public DNS is confirmed direct; then remove it on every node and repeat the control-plane, DERP, and ping checks without the override. Do not report the public URL complete while the resolver still returns Cloudflare proxy addresses. Cloudflare authorization failure is a blocker, not a reason to claim the hosts-file path is public.

Retain sanitized evidence with the target identity, changed paths, package/config hashes, service/readiness results, route table, public DNS answers, and independent read-only verification. Never include pre-auth keys, private keys, certificate private-key material, or protected config values.