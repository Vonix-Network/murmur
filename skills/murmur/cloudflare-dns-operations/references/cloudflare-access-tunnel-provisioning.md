# Cloudflare Tunnel + Access provisioning reference

Use this reference when a hostname must be added to an existing named tunnel and protected by Cloudflare Access.

## Separate the three credentials/states

Do not conflate:

1. **Runtime tunnel credential** — used by `cloudflared tunnel run`; it connects one tunnel but does not grant API permission to create Access applications or DNS records.
2. **Provisioning API token** — short-lived, owner-staged credential used for bounded API writes. Minimum intended scopes are account-level Tunnel edit, account-level Access Apps and Policies edit, and zone-level DNS edit for the target zone.
3. **Existing Access application** — an edge policy object that may predate the current host/server. A tunnel can be restored successfully while the Access application remains an inherited object that the current API token cannot create or modify.

A public Access redirect proves an Access application exists for that hostname; it does not prove the current token can list or edit it.

## Secret-safe capability audit

Keep every credential in-process. Never put it on argv, print it, copy it into a transcript, or store it in a world-readable environment file. Emit only source metadata, length if needed, a short non-reversible fingerprint for comparing sources, HTTP status, `success`, sanitized error codes, and bounded result counts.

Use an IPv4-forced HTTPS client or `curl -4` because a dual-stack route can misdiagnose Cloudflare IP access controls as missing permissions.

Run, in order:

- `GET /client/v4/user/tokens/verify`
- `GET /client/v4/zones?name=<zone>&status=active`
- `GET /client/v4/accounts/<account>/cfd_tunnel/<tunnel>/configurations`
- `GET /client/v4/accounts/<account>/access/apps?per_page=100`
- `GET /client/v4/accounts/<account>/access/policies?per_page=100`

To distinguish missing write permission without creating an object, send a deliberately invalid Access application body to the create endpoint, for example an invalid type and missing required fields. A `403`/`auth.forbidden` is evidence of denied write capability; a validation `4xx` indicates the request reached application validation but is not by itself proof of complete write scope. Never use a valid payload merely to test permissions.

Interpret results independently:

- Token verify 200 + zone/tunnel reads 200 = token is valid for those scopes.
- Access apps read 200 with zero results = the endpoint is readable and currently reports no apps visible to that token; do not phrase this as “token does not work.”
- Access write 403 = Access application/policy write is unavailable, even if tunnel and DNS writes work.
- Public `302` to `*.cloudflareaccess.com` = the edge Access gate is present for that hostname.
- Public generic wildcard/404 page = the hostname is not currently reaching the intended tunnel route; do not claim Access protection.

## Existing Access gate versus new hostname

Before creating an application, check whether the requested hostname is already covered by an existing self-hosted Access application or wildcard policy. If the current token cannot edit Access, do not create DNS first: that can expose an unauthenticated origin. Use the Cloudflare Dashboard or an owner-staged provisioning token with Access Apps and Policies edit, then read back the application and least-privilege allow policy before DNS cutover.

For a new hostname on an existing tunnel:

1. Read and pin the existing ingress list.
2. Add exactly one hostname route before the catch-all.
3. Preserve every unrelated ingress route byte-for-byte in meaning.
4. Read back the tunnel configuration.
5. Create or read back the Access application and policy.
6. Only then create the explicit proxied CNAME to `<tunnel-id>.cfargotunnel.com`; do not delete a wildcard without separate scope.
7. Verify the unauthenticated public request returns an Access challenge, not origin content.

## Historical/setup reconciliation

When a previous setup “worked,” inspect the historical record and live edge separately. The earlier setup may have used a pre-existing Access app, a Dashboard click-path, or a short-lived provisioning token that was later revoked. Do not infer current write authority from a historical success report. Prefer live API status plus a public redirect and exact tunnel/DNS read-back.

## Credential exposure response

If a credential value appears in tool output, a log, a shell history line, or a user-visible transcript:

1. Stop further Cloudflare API calls and external mutations immediately.
2. Report only the credential kind and storage handle/path; never repeat or partially quote the value.
3. Require owner rotation/revocation through Cloudflare Dashboard or the approved secret path.
4. Remove long-lived provisioning credentials from world-readable environment files and shell history through an owner-approved cleanup path.
5. Resume only after a fresh credential is staged and verified secret-safely.

The tunnel runtime credential and API provisioning token have different blast radii; rotate the exposed credential that actually leaked, and review both if their storage or contents were conflated.
