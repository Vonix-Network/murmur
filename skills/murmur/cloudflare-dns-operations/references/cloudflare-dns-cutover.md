# Cloudflare DNS Cutover Reference

Use for a bounded, owner-authorized Minecraft hostname change on `vonix.network`.

## Preflight

DNS mutation is R3 external state. Record the exact hostname, origin IP, port, zone, and intended record delta. Query all existing records for the exact name before writing. Do not remove wildcard or unrelated records without separate owner scope.

Minecraft Java TCP requires **DNS-only** Cloudflare records. Vonix owner default for a public Minecraft hostname is a paired DNS-only A + SRV cutover:

```text
A <host> → <origin-ip>, proxied=false, TTL=120
SRV _minecraft._tcp.<host> → priority=1 weight=1 port=<port> target=<host>, proxied=false, TTL=60
```

If the owner explicitly chooses a ported address instead, record that decision and announce `<host>:<port>`. Never call a hostname portless until the SRV exists and public SRV queries pass.

## Certificate method decision

Certbot runs on the target server; Cloudflare is only involved when the selected ACME challenge needs Cloudflare DNS access.

- Use **DNS-01** for wildcard certificates. HTTP-01 cannot issue `*.zone` certificates.
- Use **HTTP-01** for an explicit hostname set when public DNS already points to the target and port 80 reaches nginx. No Cloudflare API token is needed, but every hostname must be named explicitly.
- If DNS-01 automation is selected, use a token with only `Zone -> DNS -> Edit` and `Zone -> Zone -> Read`, scoped to the exact zones. A dashboard token name is not evidence of permissions.

For a token supplied from local WSL, install it on the target without shell argv or chat transport:

```bash
read -rsp 'Cloudflare API token: ' CF_TOKEN
printf '\\n'
printf 'dns_cloudflare_api_token = %s\\n' "$CF_TOKEN" \\
  | ssh vonix \\
      'umask 077; cat > /etc/letsencrypt/cloudflare.ini; chmod 600 /etc/letsencrypt/cloudflare.ini'
unset CF_TOKEN
```

Verify the target credential structurally before Certbot: path, owner, mode, field presence, token verification status, and exact zone lookup. Never print the token.

## Safe authentication

Resolve the Cloudflare token structurally from the approved Hermes/env path. Print only presence, source path, or length; never print the value or place it in command argv.

Verify first:

- `GET /client/v4/user/tokens/verify`
- `GET /client/v4/zones?name=vonix.network&status=active`

## IPv4 route diagnosis

On the Vonix host, the default dual-stack path can select IPv6 and hit Cloudflare's IP access policy. This can produce misleading `401`/`403` responses even though the token and zone permissions are valid.

Retry using a pinned IPv4 path:

- `curl -4`, or
- a Python HTTPS client that resolves `api.cloudflare.com` to IPv4 and uses SNI `api.cloudflare.com`.

Keep the token in process memory and redact all auth output. Emit only status, success, and sanitized errors.

## Minimal record delta

For a Minecraft A record:

```text
A <host> → <origin-ip>, proxied=false, TTL=120
```

Create only if absent; skip an already-correct record. Stop on conflicts. For retirement, query all record types for both the exact old hostname and `_minecraft._tcp.<old-host>`. Capture each matching explicit record ID/content, then remove the obsolete A and SRV records within scope; deleting only the A can leave clients directed through the old SRV. Save sanitized evidence with `before`, `actions`, and `after` objects. Include HTTP statuses, IDs, content, proxied state, and TTL; never include credentials.

## Verification gates

1. Cloudflare API after-state matches the requested A/SRV delta, including no explicit retired A/SRV records.
2. `dig` against `1.1.1.1`, `8.8.8.8`, and `9.9.9.9` returns the new A and the expected `_minecraft._tcp.<host>` SRV.
3. If a deleted record appears briefly in public caches, wait/re-query after the old TTL; do not undo the authoritative deletion.
4. TCP `<origin-ip>:<port>` is open.
5. Pterodactyl/live service state is running.
6. Boot log contains `Done (` and required Vonix initialization.
7. No fatal mod-loading or OOM marker is present.
8. Actual independent verifier accepts the combined result.

For an image-bearing release announcement, verify the official project image URL returns an image before posting; read back the exact Discord message and confirm both the embed title and image URL.

## Wildcard nuance

An explicit old record can be deleted while the hostname still resolves through a remaining `*.vonix.network` wildcard to Cloudflare anycast. That is expected wildcard behavior, not proof that the explicit record survived. Verify through the Cloudflare API and do not delete the wildcard without broad owner scope.

## Announcement gate

Use Venary `/api/admin/discord/send` with an approved PAT for official Vonix channel announcements. If PAT delivery is unavailable but owner authority covers the post, use direct Discord REST without exposing the bot token, then fetch the exact message by ID and verify the embed.

Include the exact hostname and port. Claim portless access only after an SRV record is explicitly created and independently verified.
