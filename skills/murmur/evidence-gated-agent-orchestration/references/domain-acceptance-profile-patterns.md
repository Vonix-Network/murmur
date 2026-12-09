# Domain Acceptance Profile Patterns

Use these as profile-building patterns, not universal hardcoded commands. Pin exact repository scripts, versions, targets, expected markers, and authority in the ticket.

## Minecraft mods and releases

- Build/test every loader × Minecraft × JDK tuple; one subproject is not the matrix.
- Inspect JAR metadata, mixins/refmaps, access wideners/transformers, embedded dependencies, and secrets.
- Enforce no loader-only imports in common source.
- Run dedicated-server classloading/startup smoke and a behavior-level client smoke.
- Test upgrade from a prior world/config copy and record rollback.
- Pin version/changelog/artifact SHA-256; publishing is separately authorized and remotely re-verified.

## Pterodactyl and server operations

- Separate plan and apply into different packets/sessions.
- Pin target by immutable server UUID, node, and tenant—not display name.
- Inventory current state; describe exact diff, blast radius, abort condition, and rollback.
- Verify recent checksum-valid backup and restore capability for data-risking work.
- Apply only with authority; use operation/idempotency IDs where possible.
- Poll panel state, then probe game/application readiness and bounded logs.

## Rust, Axum, Postgres RLS, and billing

- Run format, clippy, all-target tests, locked release build, and SQL parse checks.
- Verify route registration, authentication, authorization, limits, and intended admin/tenant pool.
- For each tenant table: ENABLE + FORCE RLS, USING + WITH CHECK, grants, and no BYPASSRLS accident.
- Prove A→A and deny A→B read/insert/update/delete/inference through API and direct runtime-role SQL; missing tenant context fails closed.
- Upgrade a production-shaped prior schema; assess transactionality, lock duration, resumability, and rollback/roll-forward.
- Billing tests cover nonnegative balance, append-only ledger reconciliation, strict priced-model lookup, overflow, concurrent reservations, timeout/retry idempotency, and checkpoint/cancel cleanup.
- Prove denied reservations cannot reach the provider and errors fail closed.

## Behavioral parity for agent tools

- Define the user-visible behavior and named exclusions before testing. Compare behavior, not tool names or source presence; reuse an existing mechanism when it satisfies the agreed contract.
- On the packaged app, use a local scripted provider to choose deterministic calls while the real turn handler, registry, tool, and result path execute. For stateful tools, make the follow-up on a later turn. Record the exact returned behavior and identify what was scripted; this proves wiring, not live provider capability.
- When resource existence must be hidden, compare the complete client-visible denial for a fixture owned by another session/tenant with the denial for an absent fixture. Compare status, error code, and message for read, status, discovery, and mutation paths that accept the identifier — identical status alone misses existence leaks in message text. Assert owner success and that denied calls neither expose data nor change state. Name exercised consumers and any deliberate exclusions.

## Next.js and MUI

- Typecheck, lint, unit/integration tests, clean mock-off production build, and Playwright.
- Verify backend DTO/status semantics and no fake-success or swallow-and-mutate UI.
- Test loading, empty, error, unauthorized, disabled, slow, and success states.
- Capture mobile/tablet/desktop screenshots; inspect clipping, focus, contrast, and breakpoints.
- Check keyboard navigation, names/labels, dialog focus, reduced motion, hydration/console errors, and required requests.
- Inspect production bundles for fixtures/secrets and probe headers/CSP from a production server.

## Discord bots and Paper plugins

- Discord contract tests cover registration, defer/follow-up timing, permissions, DM/guild context, intents, rate limits, reconnect/resume, and duplicate delivery.
- Assert one valid initial interaction response and idempotent destructive commands with confirmation/audit.
- Paper checks metadata/API/dependencies/permissions/commands against code.
- Boot the exact Paper build, enable, exercise commands/events, and disable cleanly.
- Review blocking I/O versus server-thread API access; test config/data migration and permission cases.

## Modpacks

- Validate manifest/lock schema, immutable source IDs, sides, versions, hashes, dependencies, conflicts, compatibility, and licenses.
- Build separate client/server exports; smoke clean install and protocol join.
- Test upgrade from prior world/config with rollback.
- Harden archive extraction against traversal, symlink escapes, absolute paths, decompression bombs, and quotas.
- Enforce scratch-disk/concurrency/cleanup budgets and scan overrides for secrets/player data.
- Pin reproducible export digest; distribution rights and upload are separate gates.

## Infrastructure and deployment

- Separate desired-state plan from apply; pin account/project/host/region/workspace.
- Review plan for destroys/replacements, public exposure, privilege widening, and secrets.
- Run syntax/static/policy checks; establish backups, rollback, capacity, window, lock, timeout, and abort criteria.
- Apply only with operator authority.
- Probe process, socket, health, readiness, dependencies, TLS/DNS, and a user path.
- Verify logs/metrics/alerts, immutable digests, and an empty post-apply drift plan.

## Security audits

- Freeze commit plus deployed artifact/config digest, scope, threat model, tools, and exclusions.
- Stable finding IDs include severity, category, exact location, asset, preconditions, exploit evidence, required property, and verification procedure.
- Triage scanner output; manually test applicable trust boundaries and abuse cases.
- Map remediation diffs/tests to IDs. The security property outranks the suggested patch.
- High/critical re-verification is independent of auditor and implementer and searches for new attack surface.
- Risk acceptance needs named owner, rationale, controls, and expiry.

## Hermes SKILL.md

- Validate frontmatter, name/description limits, body, size, linked files, and correct profile/repository tree.
- Ensure instructions are current, actionable, progressively disclosed, and end in checkable criteria.
- Test safe commands/fixtures, positive trigger, counter-trigger, and fresh-session discovery/loading.
- Check overlap before creating; prefer patching an umbrella over a narrow duplicate.
