# Multi-panel Pterodactyl activation reference

Use this reference for Venary dashboard changes that route servers across more than one Pterodactyl panel.

## Proven activation pattern

1. **Inventory first.** Query each panel through its protected Client API and record only safe metadata: panel slug, base URL, HTTP result, inventory count, and server identifiers needed for reconciliation. Never record API keys, KEKs, signed URLs, or raw authorization headers.
2. **Use explicit routing.** Store and resolve `(panel_slug, server_id)` together. Do not derive the panel from hostname, display name, or a successful request to one default panel. Scope settings/client caches, policy/history keys, and uniqueness constraints by panel plus server ID.
3. **Separate effects.** Bind the accepted candidate pin and owner authority separately for deployment/migration, dashboard link writes, and operational actions. A routing activation does not authorize Controls, power, console, file, restart, RAM automation, or Minecraft operations.
4. **Guard the link transaction.** Assert the exact expected pre-state, update only the seven-or-whatever allowlisted rows, assert the exact post-state, and commit once. On any mismatch, abort with no partial update.
5. **Verify against live inventories.** After commit, read all stored links and compare each ID to the inventory of its assigned panel. Require exact `N/N` matches, not merely row counts.
6. **Gate startup correctly.** Capture the UTC start timestamp immediately before the supervised service start. Poll the exact readiness markers and runtime state for a bounded period; do not assert marker presence immediately after `systemctl start`. If the candidate fails, verify source/static rollback and inspect the migration ledger before deciding whether any schema effect occurred.
7. **Verify the public path.** Check the actual admin static origin, fingerprinted JS/CSS byte equality, file modes, nginx syntax, protected-route behavior, and public-payload redaction. A backend root shell or a CDN-transformed HTML response is not proof of admin-bundle correctness.

## Stored panel credentials are encrypted at rest — the KEK is a deployment dependency

`pterodactyl_settings` stores each panel's API key as an encrypted envelope (`v1:<iv>:<tag>:<ciphertext>`), decrypted with `PTERODACTYL_SETTINGS_KEK` from the environment (it is the only key source; there is no DB-held fallback). A database migrated from another host without that variable produces the most misleading failure state in the whole dashboard: **the row is present, the admin form shows the key as saved, and every panel route answers 503 "Pterodactyl not configured. Save Base URL and API Key first."**

Diagnose with the classifier, never with the error text:

```js
// run inside the app tree with the service env sourced; prints a state, never a value
m.classifyApiKeyStorage(storedValue)
// -> missing | legacy_plaintext | encrypted | encrypted_unreadable
```

- `missing` — no row. `legacy_plaintext` — usable without a KEK.
- `encrypted` — the KEK is present and readable.
- `encrypted_unreadable` — the key exists but THIS host cannot decrypt it. That is the KEK problem, not a missing-key problem, and re-saving the base URL alone will not fix it.

Rules:

- **Ciphertext under a lost KEK is unrecoverable.** Do not brute-force, do not copy another host's ciphertext, do not silently re-encrypt from a guessed value. Install a fresh KEK — append `PTERODACTYL_SETTINGS_KEK=<32 random bytes base64>` to `/etc/venary.env`, keep the file `0600 root:root`, back it up first — and let the owner re-enter each panel's key through the authenticated form. Every panel in the table needs its own re-entry (`api_key` and `kinetic.api_key` are separate rows).
- **Make the API say which state it is in.** A single generic message sends the operator hunting for a key that is already saved. Return distinct codes and text: `PTERODACTYL_KEY_UNREADABLE` ("cannot be decrypted — re-enter the API key"), `PTERODACTYL_BASE_URL_MISSING`, `PTERODACTYL_API_KEY_MISSING`. Read the panel settings once at the 503 site to pick the message; keep the details object to booleans plus `apiKeyStorage`.
- **Verify without secrets.** Query only key names plus `length(value)` and the `v1:` prefix from `pterodactyl_settings`, then assert the classifier output for each panel. Never select or print decoded values, and never echo the KEK.
- **Setting the KEK is an infrastructure fix, not a credential fix.** After it is installed the panel still reports unreadable until the owner saves a key; report `PARTIAL` with the owner action named rather than claiming the dashboard works.
- Keep base URLs readable in the DB (they are plaintext) so the owner's re-entry step is only the key itself.

## Evidence shape

Record: candidate ID and pin digest; activation backup; service PID/status; migration ledger and schema read-back; exact link rows; panel inventory results; public asset hashes; protected-route status; RAM policy counts; and explicit `NOT_PERFORMED` entries for operational effects. Keep the owner’s remaining UI credential action separate from activation acceptance.

## Session lesson

A deployment wrapper can fail closed even when the application candidate is valid if it checks startup markers before the supervised process has emitted them. The safe repair is to correct the wrapper’s readiness observation window, not to mutate the accepted application candidate or weaken the gate.
