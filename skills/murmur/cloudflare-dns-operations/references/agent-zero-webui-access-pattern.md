# Agent Zero Web UI behind an existing Cloudflare Tunnel

Use this pattern when an Agent Zero instance is already running locally and must be exposed at a Vonix hostname without opening its host port.

## Target topology

```text
Browser
  -> Cloudflare Access self-hosted application
  -> proxied CNAME: agent-zero.vonix.network
  -> existing named tunnel
  -> cloudflared
  -> 127.0.0.1:<host-port>
  -> Agent Zero container :80
```

The Agent Zero service should publish only to loopback, for example:

```text
127.0.0.1:5080 -> container:80
```

Do not use a public bind or add an Nginx public origin when the existing Cloudflare Tunnel is the chosen route.

## Credential separation

Keep these states distinct:

- **Runtime tunnel credential:** used by `cloudflared tunnel run`; it does not create Access apps or DNS records.
- **Short-lived provisioning API token:** owner-staged for bounded API writes; requires account Tunnel edit, account Access Apps and Policies edit, and zone DNS edit for the target zone.
- **Cloudflare Access application/policy:** the edge authorization object; it may already exist from an earlier setup even when the local service or tunnel is gone.

Never print or put a provisioning token on argv. If a token appears in shell history, logs, or tool output, stop mutations, rotate/revoke it, remove unsafe copies through an approved path, and verify a fresh token secret-safely before resuming.

## Safe order for a new hostname

1. Inspect the local Agent Zero service, container image, persistent mount, loopback listener, and local HTTP response.
2. Read and pin the existing tunnel ingress. Add one hostname route before the catch-all and preserve unrelated routes.
3. Query all DNS record types for the exact hostname. Do not delete or rely on a wildcard as a substitute for the explicit final record.
4. Read the existing Access apps. A zero-result read is a successful readable state, not proof that the token is broken.
5. If Access write capability is uncertain, send a deliberately invalid create payload. A validation 4xx means the request reached Cloudflare application validation; a 403/auth.forbidden means Access write is unavailable. Never create a valid object merely to test permissions.
6. Create a self-hosted Access application for the exact hostname with a single least-privilege allow selector. When the same owner identity is already authorized for a sibling protected app, copy that exact selector in-process rather than guessing an email; never emit the identity value.
7. Read back the application and policy. Require the exact hostname/type, one allow selector, zero excludes, and zero requires.
8. Only after Access read-back passes, create a proxied CNAME to `<tunnel-id>.cfargotunnel.com`.
9. Read back the DNS record and verify the public unauthenticated request returns a Cloudflare Access redirect, not Agent Zero content. Verify the local origin remains loopback-only.

## Evidence boundaries

Record IDs, hostnames, route targets, HTTP statuses, policy counts, service state, and hashes are safe evidence. Do not record email addresses, token values, tunnel token contents, model credentials, or raw Access login URLs containing transient parameters.

A public HTTP 302 to `*.cloudflareaccess.com` proves the edge gate is active. It does not prove successful user authentication or Agent Zero model configuration. A local HTTP 200 proves only that the origin is running.

## Rollback

For a failed post-create gate, delete only the newly created DNS record by read-back ID and the newly created Access application by read-back ID. Restore the prior tunnel ingress if and only if this change modified it. Preserve Agent Zero persistent data unless the owner separately authorizes cleanup.
