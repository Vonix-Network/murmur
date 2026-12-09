# Pterodactyl panel credentials in the Rust Vonix webapp

Use this reference when a Rust Vonix admin surface reports a Pterodactyl panel as missing, unreadable, or needing a key rotation. The workflow is credential-safe and applies to both supported panel slugs: `thegamehosting` and `kinetic`.

## Storage and truth boundaries

- `pterodactyl_settings` stores the panel base URL and an encrypted API-key envelope. The plaintext client key is not recoverable from the database.
- The envelope is opened with the running service's `PTERODACTYL_SETTINGS_KEK`. Inspect only key names, row presence, lengths, envelope classification, and process-environment key-name presence through an approved secret-safe route; never select, print, copy, or report the value.
- `mc_servers.pterodactyl_server_id` and `mc_servers.pterodactyl_panel` are the authoritative server-to-panel mappings. A key save does not create or repair a mapping.

## Interpret the status card correctly

The admin MCP pane calls `GET /api/admin/pterodactyl/status` with the `infra.mcp_invoke` permission. A panel marked **stored key readable** means the envelope opened under the current server key; it does **not** prove that the panel is reachable or that a live server command succeeded. A warning reason such as unreadable ciphertext means re-entry is required.

Do not collapse these states into one generic “not configured” message:

- no row/key exists;
- the stored envelope cannot be opened under the current KEK;
- the base URL is missing or invalid;
- the panel rejects the submitted key;
- the database or service is unavailable.

## Safe recovery procedure

1. Resolve the affected panel slug and inspect status through the authenticated admin UI or approved read-only API route.
2. If the envelope is unreadable or the key is missing, generate a fresh client API key in that panel's own account/API-credentials page. Never put the key in Discord, a ticket, a prompt, a worker packet, or a log.
3. Paste it only into the matching write-only admin card and submit once. The backend validates the key against the panel by listing the panel-visible servers before writing anything; a rejected key leaves the prior stored value unchanged.
4. The successful response contains metadata only: panel slug, base URL, visible-server count, fingerprint, and saved status. The key is never returned, rendered after submission, or written to an audit detail.
5. Confirm the card reports readable and that the visible-server count is plausible. Then perform one read-only `pterodactyl.server` lookup against a known mapped server.
6. Only after read-only verification should an owner separately authorize power, console, deployment, or other live effects.

## KEK loss and mapping recovery

If the KEK changed or disappeared, old ciphertext cannot be decrypted by design. Re-enter a fresh panel key for each affected panel; do not attempt to “repair” ciphertext or copy a secret between hosts. Base URLs may remain readable because they are not the API key.

If a server is registered but not panel-managed, repair its `mc_servers.pterodactyl_server_id` and `mc_servers.pterodactyl_panel` values through the separately authorized database/admin procedure. Do not infer a panel ID from a successful credential save, hostname, or server count.

## Evidence and reporting

Report only the panel slug, status classification, non-secret metadata, exact read-only commands/results, changed paths, and owner actions. Never include key values, bearer headers, cookies, protected env contents, or full encrypted envelopes. Treat source presence, a green build, or a running service as insufficient proof that the deployed admin surface or panel control path is live.