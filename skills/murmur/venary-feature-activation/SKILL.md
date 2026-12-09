---
name: venary-feature-activation
description: Use for Venary feature activation across DB, bot, and UI.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
tags:
  - venary
  - activation
  - production
  - postgres
  - discord
  - admin-ui
  - rollback
---

<!-- provenance: hermes-oro:vonix/venary-feature-activation sha256:366742b93b219026; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Venary Feature Activation

Use this class skill when an accepted Venary candidate crosses from source into live state through any combination of a PostgreSQL migration, live configuration seed, gateway bot registration, protected Admin API, or nginx-served Admin MUI bundle.

This skill complements `production-change-verification`, `production-deployment-operations`, `venary-discord-bot`, and `production-static-artifact-publishing`; it does not replace their domain-specific gates. Source acceptance, live effects, and real user-path verification remain separate records.

## Operating contract

- Treat activation as R3/R4 production work. A green build, independent candidate verdict, service-active state, or bot startup message never authorizes live effects.
- Require explicit owner effect authority bound to the accepted source pin, configuration digest, target service/database/guild, and effect scope.
- Inspect the live unit, dirty-tree scope, database ledger/schema, static root, and rollback locations before writing.
- Keep credentials in protected runtime scope only. Never print or persist passwords, tokens, cookies, connection strings, applicant answers, or raw protected payloads.
- Preserve unrelated worktree changes. If the service runs directly from a dirty editable tree, a restart is a whole-tree effect unless an immutable release has been staged.
- Workers and verifiers produce evidence; Hermes records acceptance and effect outcomes.
- Before payment or rank activation, reconcile the runtime secret/config source with the admin surface. If the processor reads `process.env` or a secret manager, admin settings must not persist parallel credential fields as if they activate the processor; status/save responses must use the same source and expose only set/unset metadata.
- For combined dashboard/control features, keep presentation, credential onboarding, backend telemetry, server linkage, read-only readiness, bounded manual controls, and automatic remediation as separate activation gates. A UI-only deploy must be labeled inactive; never infer live controls from route reachability, service-active state, or a worker completion message.
- For donation or entitlement automation, model readiness as an ordered chain: rank/catalog definition → admin CRUD and lifecycle controls → payment checkout/receipt → signed webhook and idempotency → entitlement grant/expiry → server transport → LuckPerms/group application → player-join resynchronization → audit/read-back. Record `PASS`, `PARTIAL`, or `UNAVAILABLE` for every cell; overall readiness is the weakest required cell, not the strongest source test.
- Treat `ACCEPTED_SOURCE_ONLY` as source acceptance, never live readiness. Reconcile the accepted pin and hashes against the live checkout, applied migration, mounted routes, running service, deployed UI, installed companion artifact, and fresh user-path evidence before recommending payment enablement.
- Keep card payments disabled while any downstream entitlement, Minecraft transport, LuckPerms mutation, join-sync, or production read-back gate is unavailable. A passing payment/webhook unit test does not prove that a purchaser receives the intended in-game rank.
- When a core mod intentionally removes website transport, prove the separate companion as its own pinned, reviewed, built, installed artifact; source files in either repository do not prove the cross-system user path.
- For rank-admin readiness, verify the actual controls—not filenames or grep hits—for create, edit, activate/deactivate, grant, revoke/expire, prefix/color preview, LuckPerms mapping, duration, weight, permissions, and audit behavior. Mark visual preview and authenticated user-path behavior unavailable when they were not exercised.
- Audit donation-rank sync as two separate halves before making an end-to-end claim: site entitlement fulfillment and Minecraft transport/application. A completed payment, `user_ranks` row, or companion endpoint `200` proves only its own half; the overall result is the weakest required cell.
- For a live read-only sync audit, reconcile source status against the running checkout, query safe aggregate entitlement/link/expiry counts, probe every mapped server's config and player-entitlement route, inspect exact installed VSU/companion artifacts through the current Pterodactyl inventory, and read back `rank_apply`, `rank_remove`, and `sync` audit events. Fetch per-server API keys only through protected shell substitution or an approved helper; print response structure/counts, never keys, UUIDs, user IDs, or raw protected payloads.
- Treat `ACCEPTED_SOURCE_ONLY` or an accepted companion candidate as non-deployment until the exact artifact is installed on the target server and a fresh apply/remove or join-resynchronization path is observed. Source presence, a server `running` state, and a rank catalog response do not prove transport.
- Require expiry contracts to agree on both action and state. An expired entitlement must produce a removal/expired state consistently; `action=remove` paired with `status=active` is a contract defect even if the player would probably be removed.
- Interpret date-sensitive tests against the current clock before diagnosing implementation failure. Hard-coded expiry fixtures can become correctly expired after rollover; repair the fixture or mark the gate stale, but do not convert a failing gate into a pass.
- Pterodactyl activation must distinguish the panel base URL, Client API key, panel-account server access, Venary admin/panel permission, and per-server linkage. Verify configured/missing state without exposing key values. Prove server listing and fresh resource telemetry before power or console effects; require fresh player/offline state before player-impacting actions.
- Stored panel API keys are encrypted at rest and depend on `PTERODACTYL_SETTINGS_KEK` in `/etc/venary.env`; a database migrated without that variable leaves every key `encrypted_unreadable`, so the form shows it saved while every panel route 503s "not configured". Classify with `classifyApiKeyStorage()` before diagnosing, install a fresh KEK if it is absent, and have the owner re-enter each panel's key — ciphertext under a lost KEK cannot be recovered. Return distinct `PTERODACTYL_KEY_UNREADABLE` / `BASE_URL_MISSING` / `API_KEY_MISSING` codes instead of one generic message. See `references/multi-panel-pterodactyl-activation.md` → "Stored panel credentials".
- If an accepted candidate depends on a secret, the owner enters it through an authenticated protected form or runtime secret channel. Never request or transmit the secret in Discord, prompts, worker logs, evidence packets, or reports. If no safe setup surface exists, add one within the accepted scope or stop at an explicit manual gate.
- When an async worker is interrupted, inspect its exact worktree and durable transcript, preserve partial files, stop duplicate writers, and re-pin any material successor. A fallback worker may continue only after the preferred route is demonstrably stalled and must still pass fresh parent gates and independent verification.
- A reset/clear of live rows is destructive production work even when the owner names the surface directly. Resolve the serving route and the data source first (a built static page may still render live API data), inventory the table's consumers, snapshot with row-count parity before the delete, and read back through database, internal API, public API, and the rendered user path. See `references/live-table-reset-and-verification.md`.

## Canonical activation sequence

### 1. Freeze identities and authority

Record:

- accepted source candidate pin and independent verdict;
- exact accepted runtime paths and their fresh hashes;
- separate live configuration candidate and digest (names/slugs, enabled flags, limits, ordered questions or policy rows);
- owner effect authority for migration, seed, restart, Discord registration, static publication, and any separately scoped external writes;
- forbidden effects and unexercised user paths.

Do not invent user-facing definitions during a live write. If the owner gives a role recommendation but not exact wording, produce a bounded industry-grade catalog candidate and record the catalog digest before mutation.

### 2. Establish rollback before schema/config effects

Create a root-only, mode-0600 custom-format Postgres backup before migration. Verify `pg_restore --list`, bytes, checksum, ownership, and the retained path. Label it as rollback material; archive readability is not a restore drill.

For static UI publication, archive the complete active `dist` tree before building. Stage the candidate outside the active nginx root, preferably on the same filesystem, and retain the old tree until cleanup authority is explicit.

### 3. Apply and verify the database migration

Prefer the repository's canonical migration runner. A bounded one-shot initialization is acceptable only when it uses the same production configuration resolution, adapter, migration ledger, and SQL path as service boot.

After application:

- read back the exact migration ledger filename;
- verify every declared target table/column/index/constraint material to the feature;
- verify safe row counts and the absence of unintended feature data;
- do not treat a migration ledger row as proof that live configuration exists.

Before applying, inspect the live migration-ledger columns and target objects. If the target migration IDs and objects are already present, do not reapply them; use only a new pending forward migration and read back its exact schema effects.

### 3a. Activate multi-panel Pterodactyl routing explicitly

When one Venary dashboard spans multiple Pterodactyl panels, never infer a panel from hostname, server name, or a generic HTTP response. Model the routing tuple explicitly as `(panel_slug, panel_base_url, server_id)` and keep panel-scoped settings, client caches, RAM policy/history keys, uniqueness constraints, and admin read-back aligned to that tuple.

Before any write, inventory each configured panel through its protected Client API and reconcile every intended dashboard link against the live inventory. Apply the reviewed links in one guarded transaction: assert the exact pre-state, update only the allowlisted rows, assert the exact post-state, and read the committed rows back. Then perform a fresh panel-inventory comparison proving every stored `(panel_slug, server_id)` exists on its assigned panel.

Keep deployment/migration authority separate from server-link-write authority, and keep both separate from operational authority. A successful routing deploy must not enable RAM automation, Controls, power, console, file, restart, or Minecraft actions. Public server payloads must remain an allowlist and must not expose panel slugs, server IDs, or credential metadata.

### 4. Seed live configuration transactionally

Use one transaction for a new catalog or pinned pre-state for an update. Guard against unexpected existing rows before destructive replacement. Insert parent definitions and ordered child rows together. Use stable, non-secret actor metadata and audit only counts, IDs/slugs, action, and configuration digest.

Read back every parent field and every child row by order/content hash. Confirm enabled state, runtime bounds, duplicate uniqueness, and zero accidental submissions. Never put applicant text or prompts in service logs or evidence packets unless the exact route explicitly permits protected data.

### 5. Activate and verify the bot/runtime

Restart only after active-path, schema, config, and writable-log preflights pass. Verify fresh PID/start timestamp, `active/running`, exit status, restart count, startup errors, and readiness. If the tree is dirty, state exactly which unrelated changes were activated by the authorized restart.

For Discord slash commands, startup output such as “commands deployed” is only a lead. Read back the actual guild command registry through Discord REST while keeping the bot token in-process. Assert the exact command name, option name, option type, and required flag. Resolve every configured definition through the same runtime lookup used by the command.

Do not synthesize a Discord member or send a real DM merely to manufacture intake evidence. A real applicant must run the command for the end-to-end DM path. A protected Admin API returning `401` without credentials proves route protection/presence only, not authenticated UI behavior.

### 6. Publish the Admin MUI safely

Build with mocks explicitly disabled into isolated staging. Do not build in the nginx-served root. Verify the staged file manifest and preserve ownership/modes. Run `nginx -t` before the exchange. Atomically swap only the intended `dist` directory; an unchanged vhost normally needs no nginx reload.

Verify:

- origin HTML shell and fingerprinted JS/CSS status/content type;
- active local hashes equal the staged candidate;
- public HTTPS fingerprinted JS/CSS bytes equal the active local files;
- route shell status and representative asset paths;
- protected API route behavior without credentials;
- dotfile/backup containment where relevant.

CDN/security layers may transform HTML (for example, inject wrapper or protection markup) while serving exact hashed assets. Record that as a bounded edge residual when the shell references the verified candidate assets; do not incorrectly demand raw origin/public HTML byte equality. A public HTTP 200 alone is never sufficient.

### 7. Durable closeout

Write an activation record containing owner authority, source/config digests, backup handles, migration result, seed counts, service identity, Discord registry read-back, static rollback paths, origin/public evidence, residuals, and unexercised user paths. Update the project handoff and acceptance ledger separately from the source acceptance record. Retain rollback artifacts until explicit cleanup authority.

## Monetization and entitlement readiness matrix

Use this compact matrix before enabling any paid or donation-backed entitlement:

| Cell | Minimum evidence | Not sufficient |
|---|---|---|
| Catalog/rank definition | exact persisted fields and safe lifecycle read-back | a form component or migration row |
| Admin controls | authenticated create/edit/grant/revoke/expire path plus audit read-back | route existence or source text |
| Payment | test-mode checkout and signed receipt path | processor configured or UI toggle |
| Fulfillment | transactional grant, expiry, retry, and idempotency read-back | webhook handler unit tests alone |
| Minecraft bridge | exact companion artifact hash, target install, and transport response | core-mod source or accepted backend candidate |
| LuckPerms | group create/update/apply/remove evidence on a disposable target | configured group name |
| Join sync | fresh leave/join or reconnect test with expected rank state | periodic task source |
| Production closure | service/runtime identity, logs, audit row, and purchaser-visible result | `systemctl active`, panel `running`, or HTTP 200 |

Do not collapse unavailable cells into `READY`. Report intended full scope separately from milestone-verified cells, then name the exact owner authority required for any remaining effect.

## Verification matrix

| Gate | Required evidence | Not sufficient |
|---|---|---|
| Source identity | fresh pin/path hashes | worker report or source presence |
| Database rollback | readable root-only dump + checksum | `pg_dump` exit alone |
| Migration | exact ledger row + schema read-back | service restart |
| Configuration | transactional write + exact parent/child read-back | row count alone |
| Bot command | Discord guild REST read-back | startup log |
| Runtime | fresh PID + stable restart/readiness | `systemctl active` alone |
| Admin route | protected API status and authenticated verification when available | unauthenticated 200 |
| Static publication | origin/public fingerprinted asset equality | HTML 200 |
| Applicant intake | real member DM path | synthetic user/test DM |

## Stop conditions

Stop and report `BLOCKED` on stale/mismatched pin, unexpected existing rows, missing backup, missing migration/schema evidence, invalid configuration, failed restart/readiness, command registry mismatch, static hash mismatch, secret exposure, ambiguous authority, or a required user-path verifier that cannot run. Never roll forward from a partially applied flawed candidate without a pinned successor and fresh gates.

### Venary migration and dialect conventions

- Add new tables only as a numbered forward migration. `server/db/schema.sql` is the historical base snapshot and does not carry migrations from `056` onward, so duplicating a new table into both creates conflicting definitions; the migration runner records applied files in `schema_migrations` by filename and is the authority.
- The runner splits each migration on `;` and strips SQL comments, so avoid semicolons inside string literals and rely on `CREATE ... IF NOT EXISTS` for re-runnable safety.
- The two adapters are not equivalent. The SQLite path rewrites `BIGSERIAL` and strips `ADD COLUMN IF NOT EXISTS`; the PostgreSQL path converts `?` to `$n` and rewrites `INSERT OR REPLACE` into `ON CONFLICT DO NOTHING`, which is a different semantic. Cross-check any new statement against both before accepting it.
- `mc_servers.pterodactyl_panel` was backfilled to a literal default by an earlier migration, so a lookup that defaults the column (`COALESCE(NULLIF(TRIM(col), ''), <default>) = <requested>`) silently fails for servers on any non-default panel instead of erroring. When adding a join on panel, handle the unset case explicitly and test a non-default panel.

## Common pitfalls

- Restarting a dirty editable tree while calling the effect “scoped.”
- Seeding questions one-by-one without a transaction or unexpected-row guard.
- Treating a migration ledger row as proof of usable application configuration.
- Trusting the bot's command-deploy log instead of reading back Discord's guild registry.
- Sending a real test DM or inserting a fake submission to close an evidence gap.
- Building directly into a live `dist` root and destroying the clean rollback point.
- Comparing raw public HTML hashes through a transforming CDN instead of verifying exact fingerprinted assets and known shell markers.
- Reporting an Admin API route as user-path healthy based only on an unauthenticated response.
- Clearing a live table without inventorying its consumers or proving the snapshot by row-count parity (`grep -c '^INSERT INTO'` == pre-reset count); a `pg_dump` exit 0 is not a backup.
- Promising a durable reset when the writer is a cumulative-counter push ingest — the old totals reappear on the next sync unless a baseline is recorded.

## Support reference

For multi-panel Pterodactyl routing, guarded link transactions, inventory reconciliation, and startup-marker timing, see `references/multi-panel-pterodactyl-activation.md`.

For the reusable six-lane Discord applications activation evidence shape, including secret-safe backup/read-back fields and bounded edge residual wording, see `references/discord-application-activation-example.md`.

For the concrete Venary Stripe activation recipe (env-only secrets in `/etc/venary.env`, hosted Checkout webhook path, publishable-key not required, and webhook-secret leak response), see `references/venary-stripe-activation.md`.

For the reusable donation-rank/Minecraft sync audit sequence, safe aggregate queries, endpoint probes, Pterodactyl artifact checks, and readiness disposition, see `references/donation-rank-sync-audit.md`.

For the destructive live-table reset sequence — route-to-table resolution, consumer inventory, snapshot with row-count parity, layered read-back, and the cumulative-ingest caveat — see `references/live-table-reset-and-verification.md`.
