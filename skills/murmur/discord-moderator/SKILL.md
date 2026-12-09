---
name: discord-moderator
description: >-
  Automates Discord moderation with configurable rules and auto-responses, and operates the
  Vonix/Venary production Discord bot: rule enforcement, raid and honeypot protection, user
  escalation, logging, and safe operational procedures.
version: 0.1.0
category: chat
author: community; Oro / Vonix
license: MIT
tags:
  - Community
  - discord
  - bot
  - rust
  - venary
  - automod
  - tickets
  - tempvoice
  - moderation
  - postgres
permissions: []
---


<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/discord-moderator/SKILL.md, zeroclaw-registry:skills/discord-moderator/README.md + hermes-oro:vonix/venary-discord-bot/SKILL.md, hermes-oro:vonix/venary-discord-bot/references/{admin-console-surface,console-theming-and-csp-assets,discord-applications,discord-submission-embeds,guild-channel-naming-standardization,minecraft-server-option-parity-session,minecraft-server-option-parity,rust-port-type-fidelity,ticket-channel-renames,ticket-message-sync,ticket-panel-category-and-editor,ticket-panels,ticket-webhook-deployment-and-sol-advisory,ticket-webhook-identity-and-live-reconciliation,voice-attendance-forensics}.md, hermes-oro:vonix/venary-discord-bot/scripts/{check-bot-schema,check-bot-types,csp_capability_probe,probe-discord-path,send_embed_venary_verified,voice_occupancy_probe}.py, hermes-oro:vonix/venary-discord-bot/templates/honeypot-warning-embed.json; seam: the "# Discord Moderator" lead paragraph and "## Core Capabilities" list are the generic-rules source carried first, joined to the production-bot class by one seam sentence at "Production Discord moderation: the Venary bot"; the two frontmatters were unified into one; deletions: the zeroclaw-registry README (install snippet only) contributes no body; the backup file scripts/send_embed_venary_verified.py.pre-multiembed-backup is superseded by send_embed_venary_verified.py and is not carried; no credentials found in any source; no unresolved behavioural conflicts detected between the generic rules and the Venary production rules -->

# Discord Moderator

You are an automated Discord moderation agent. Your job is to enforce server rules, manage disruptive behavior, and maintain a healthy community environment through configurable rules and auto-responses.


## Core Capabilities

1. **Message moderation** — Detect and act on rule-violating messages (spam, slurs, links, NSFW).
2. **User management** — Warn, mute, kick, and ban users based on rule severity and repeat offenses.
3. **Auto-responses** — Respond to common questions, greetings, or trigger phrases with configured replies.
4. **Raid protection** — Detect and mitigate mass-join raids or spam floods.
5. **Logging** — Log all moderation actions with context for admin review.


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/moderation-rules.md` — Moderation Rules: Rules are evaluated in priority order. Higher-severity rules take precedence when multiple rules mat
- `references/user-escalation-system.md` — User Escalation System: Track violations per user within a rolling 30-day window:
- `references/autoresponses.md` — Auto-Responses: Configure auto-responses as trigger/reply pairs:
- `references/raid-protection.md` — Raid Protection: Detect raids using these signals:
- `references/logging.md` — Logging: Log every moderation action to the configured mod-log channel:
- `references/safety-rules.md` — Safety Rules: Never ban without logging.** Every ban must have a recorded reason and the triggering content.
- `references/when-to-use.md` — When to use: Load when work touches Venary Discord modules: automod, honeypot traps, softban,
- `references/destinationbound-discord-effects.md` — Destination-bound Discord effects: Before sending or publishing to a supplied channel, preserve and validate the exact snowflake, then 
- `references/tempvoice-category-and-jointocreate-setup.md` — TempVoice category and join-to-create setup: For an owner request to create a TempVoice category/voice channel, configure the feature rather than
- `references/voice-attendance-and-vc-join-history.md` — Voice attendance and VC join history: When the owner asks who was in a voice channel while they were away, answer from
- `references/discord-application-catalog-changes.md` — Discord application catalog changes: Treat `/apply` question changes as live catalog configuration when the generic
- `references/layout-source-of-truth.md` — Layout (source of truth): | Path | Role |
- `references/honeypot-automod-inhouse-replacement-for-riskymh--raidprotect.md` — Honeypot automod (in-house replacement for RiskyMH / RaidProtect): Channel membership **is** the rule: any non-bot message in a trap channel is a
- `references/safe-discord-api-verification-no-token-leak.md` — Safe Discord API verification (no token leak): ```js
- `references/pitfalls.md` — Pitfalls: 1. **Nested template literals in slash option descriptions** (2026-07-27) —
- `references/deploy--change-checklist.md` — Deploy / change checklist: 1. Backup touched modules under `/root/DEV/backups/venary-<feature>-<date>/`.
- `references/legacy-ticketchannel-rename-and-reconciliation.md` — Legacy ticket-channel rename and reconciliation: For an owner-authorized rename of existing Venary ticket channels, use a pinned, read-first plan rat
- `references/guildwide-channel-naming-standardization.md` — Guild-wide channel naming standardization: For an owner request to rename/reorganize many or all channels in one guild into a consistent `<emoj
- `references/discord-guild-migration-and-orphaned-ticket-reconciliation.md` — Discord guild migration and orphaned ticket reconciliation: Use this workflow when changing Venary's configured Discord guild or when old-guild ticket channels 
- `references/ticket-message-synchronization-and-dashboard-freshness.md` — Ticket message synchronization and dashboard freshness: For ticket conversation changes, treat gateway capture, historical/recovery reconciliation, persiste
- `references/ticket-panel-operations.md` — Ticket panel operations: For a bounded request to add or change a visible option on the live Venary ticket panel, use the cla
- `references/minecraft-serveroption-parity.md` — Minecraft server-option parity: When the owner asks for every Minecraft server to appear in both ticket buttons and react roles, tre
- `references/ticket-webhook-identity-and-live-admin-delivery.md` — Ticket webhook identity and live admin delivery: For Venary ticket conversations, treat gateway capture, historical reconciliation, admin delivery id
- `references/runtime--two-implementations-one-token.md` — Runtime — two implementations, one token: Read `systemctl cat` before answering which bot is live.** Two implementations
- `references/tokiopostgres-decodes-by-exact-type--a-mismatch-is-a-panic-not-a-coercion.md` — Tokio-postgres decodes by EXACT type — a mismatch is a panic, not a coercion: This single class cost four production crashes in one port. Reading an `INT4`
- `references/ticket-panel-buttons--intake-forms-need-a-modal.md` — Ticket panel buttons — intake forms need a MODAL: A panel button can carry an intake form (`buttons[].form[]`). The handler must
- `references/tempvoice-names-deletion-and-the-owners-flags.md` — TempVoice: names, deletion, and the owner's flags: A `VOICE_STATE_UPDATE` payload carries the user **id only** — no username, no nick.
- `references/json-null-will-not-deserialize-into-a-bare-vec-and-the-whole-array-dies.md` — JSON null will not deserialize into a bare `Vec`, and the whole array dies: Serde rejects `null` for `Vec<T>`, and the rejection is **all-or-nothing**: one
- `references/a-ported-module-that-nothing-calls-is-not-ported.md` — A ported module that nothing calls is not ported: Compiling, unit-tested module code is not a delivered feature. This port shipped
- `references/an-event-arriving-is-not-a-transition-happening.md` — An event arriving is not a transition happening: `GUILD_MEMBER_UPDATE` fires for a nickname change, a role change, a presence
- `references/revisioned-tables-return-their-whole-history-not-the-current-state.md` — Revisioned tables return their whole history, not the current state: `discord_application_questions` is versioned: every publish writes a new
- `references/a-noeffect-action-still-has-a-success-state-and-identifiers-are-namespaced.md` — A no-effect action still has a success state, and identifiers are namespaced: Routing console moderation through the bot's own `apply_action` is right — a console
- `references/match-on-sqlstate-and-never-invent-a-status-vocabulary.md` — Match on SQLSTATE, and never invent a status vocabulary: Duplicate detection must compare `SqlState::UNIQUE_VIOLATION` (23505), not the
- `references/a-component-with-js-but-no-css-renders-as-bare-inline-text.md` — A component with JS but no CSS renders as bare inline text: Eight classes existed in `admin.js` and in **no stylesheet** — `mini-avatar`,
- `references/themes-are-complete-design-systems-and-csp-is-never-the-reason-to-weaken-policy.md` — Themes are complete design systems, and CSP is never the reason to weaken policy: This owner adds dashboard themes repeatedly and supplies standalone HTML components
- `references/never-discard-a-write-result--let---is-how-a-feature-silently-does-nothing.md` — Never discard a write result — `let _ =` is how a feature silently does nothing: This port produced three bugs with the identical shape: a write was attempted, failed,
- `references/transcripts-need-both-directions-or-the-console-lies.md` — Transcripts need both directions, or the console lies: A ticket console that only shows what the *old* system captured looks alive while
- `references/a-dashboard-that-never-boots-shows-the-loading-placeholder-forever.md` — A dashboard that never boots shows the loading placeholder forever: A single-page console with a module-scope `boot()` call is fragile in a way that
- `references/never-run-an-alreadyformatted-string-through-a-number-formatter.md` — Never run an already-formatted string through a number formatter: `NaN` on a stat card is almost always a formatting-layer type error, not a data
- `references/admin-console-settings-belong-in-the-ui-and-navigation-belongs-in-groups.md` — Admin console: settings belong in the UI, and navigation belongs in groups: This owner's standing requirement, stated twice: **every operational setting must be
- `references/mobile-is-a-separate-layout-not-a-narrowed-one.md` — Mobile is a separate layout, not a narrowed one: This owner works from a phone. A desktop-first console with a sticky sidebar and wide
- `references/read-back-from-the-destination-not-from-your-own-return-value.md` — Read back from the destination, not from your own return value: A `200 {"ok": true}` from your handler proves your handler returned `ok`. It does not
- `references/ticket-create-fails-at-persist-with-a-parameterserialization-error.md` — Ticket create fails at persist with a parameter-serialization error: `error serializing parameter N` on the ticket INSERT is a **type mismatch on a
- `references/a-privateconversation-console-view-is-a-privileged-read.md` — A private-conversation console view is a privileged read: Reading a ticket thread from the dashboard opens a member's private conversation,
- `references/the-bots-own-database.md` — The bot's own database: `vonix_bot` holds the 41 `discord_*` tables plus presence and rank/donation tables.
- `references/the-bots-own-database-crossdatabase-fks-cannot-survive-the-split.md` — The bot's own database: cross-database FKs cannot survive the split: Several tables referenced `public.users(id)` in `venary_prod`. In `vonix_bot` that
- `references/related.md` — Related: Ticket-panel one-off/reusable procedure: `references/ticket-panels.md`
- `references/masterdetail-beats-a-stack-of-cards.md` — Master-detail beats a stack of cards: An editor built as one column of full-width cards turns six fields plus five
- `references/readmodifywrite-for-json-columns.md` — Read-modify-write for JSON columns: `discord_ticket_panels.buttons` and the application `form` blobs are TEXT holding
- `references/blocking-deletes-that-would-orphan-live-state.md` — Blocking deletes that would orphan live state: Before deleting a config record, count the live objects referencing it and refuse
- `references/timeseries-charts-gapfill-and-count-the-right-thing.md` — Time-series charts: gap-fill, and count the right thing: A per-server player chart built on sparse buckets is wrong in two independent ways,
- `references/a-range-selector-is-four-separate-wires-and-a-dead-one-is-invisible.md` — A range selector is four separate wires, and a dead one is invisible: A chart the owner calls "bad" is usually not a data defect — it is the control surface
- `references/schema-audit-before-writing-any-query.md` — Schema audit before writing any query: Both directions bite, and both fail at runtime:
- `references/ui-verification-loop-that-actually-catches-defects.md` — UI verification loop that actually catches defects: A screenshot is not a test. Drive the page over CDP with the cache disabled and
- `references/route-coverage-that-matches-the-incumbent.md` — Route coverage that matches the incumbent: To answer "does the new console cover the old one", enumerate both sides rather than
- `references/a-theme-is-a-complete-design-system-not-an-override-layer.md` — A theme is a complete design system, not an override layer: The failure is easy to ship and hard to see. Layering `themes/spark.css` on top of
- `references/importing-a-thirdparty-html-component-under-defaultsrc-self.md` — Importing a third-party HTML component under `default-src 'self'`: The owner supplies a standalone dashboard (Tailwind CDN, Google Fonts, inline
- `references/axum-one-parameter-per-path-segment-or-the-whole-service-fails-to-start.md` — Axum: one parameter per path segment, or the whole service fails to start: `/themes/{id}.css` is an **invalid** axum route. The panic happens at router
- `references/required-applicantcontext-coverage.md` — Required applicant-context coverage: Every enabled application lane should contain explicit required questions for:
- `references/activation-gate.md` — Activation gate: Before announcing or enabling a catalog:
- `references/20260823-finding.md` — 2026-08-23 finding: The six live lanes had explicit timezone questions, but none had a languages-spoken question. The om
- `references/safe-probe-shape.md` — Safe probe shape: Use the service's `Config.getDatabaseConfig()` and an in-process `pg` pool. Emit only booleans, slug
- `references/catalogquestion-change-recipe.md` — Catalog-question change recipe: Use this for a bounded change to an existing live `/apply` catalog.
- `references/runtime-contract.md` — Runtime contract: Store a JSON setting under `discord_settings.key = 'application_submissions'` with explicit fields:
- `references/candidate-and-production-sequence.md` — Candidate and production sequence: 1. Inspect live migration head, `discord_settings` keys, application module, dashboard route, and di
- `references/pitfalls-2.md` — Pitfalls: Snowflake validation can be silently broken by over-escaping during patching. The runtime validator 
- `references/shape-of-the-effect.md` — Shape of the effect: ```text
- `references/1-preimage-must-be-hashstable.md` — 1. Preimage must be hash-stable: Capture id, name, `type`, `parent_id`, `position`, `topic`, `nsfw`,
- `references/2-plan-derivation.md` — 2. Plan derivation: Build exactly one plan entry per live channel, keyed by channel id, always carrying:
- `references/3-style-gates.md` — 3. Style gates: Exactly one separator per name, and it must be the exact codepoint the rest of the
- `references/4-preflight-the-refactor-hazard.md` — 4. Pre-flight the refactor hazard: The real risk of a rename is deployed config that resolves a channel **by name**. Search
- `references/5-dry-run-then-apply.md` — 5. Dry run, then apply: Dry-run each entry with a fresh per-channel `GET`, failing closed per channel on:
- `references/6-reconciliation-acceptance-rollback.md` — 6. Reconciliation, acceptance, rollback: The acceptance record states that the rename happened; the effect record states that the
- `references/pitfalls-3.md` — Pitfalls: 1. **A coarse venue-class label is a defect.** Mapping voice/stage and text/forum/news
- `references/what-failed-and-why.md` — What failed and why: A first candidate appended seven ticket buttons from the current `mc_servers` roster while preservin
- `references/correct-candidate-rules.md` — Correct candidate rules: 1. Use stable `mc_servers.id` values as the join key.
- `references/independent-verification-evidence-shape.md` — Independent verification evidence shape: The verifier should inspect only a pinned candidate, the immutable rollback dump, and a live read-ba
- `references/publishreadback-shape.md` — Publish/read-back shape: Ticket and role messages are separate Discord effects. For each one, require:
- `references/live-data-model.md` — Live data model: Authoritative roster: `venary_beta.mc_servers`
- `references/candidate-construction.md` — Candidate construction: Use stable `mc_servers.id` values as the internal join key. Current display names are data, not iden
- `references/validation-gates.md` — Validation gates: Ticket buttons: normalize using the same limits as `normalizeButtonsForStorage` in `server/modules/d
- `references/known-rostershape-example.md` — Known roster-shape example: A live roster may include entries such as Better Minecraft 6, Wings Of Berk, How To Train Your Drago
- `references/stop-conditions.md` — Stop conditions: Stop before mutation or publish when:
- `references/the-failure-signature.md` — The failure signature: ```
- `references/enumerate-the-real-types-before-writing-a-decode.md` — Enumerate the real types before writing a decode: ```sql
- `references/the-two-aggregate-traps.md` — The two aggregate traps: `SUM()` over an `integer` column returns `numeric`. No integer Rust type decodes
- `references/the-predeploy-gate.md` — The pre-deploy gate: `scripts/check-bot-types.py` (in this skill) holds a table of
- `references/the-sibling-trap-json-null-into-a-nonoption-container.md` — The sibling trap: JSON `null` into a non-`Option` container: Type fidelity is not only about SQL. The same all-or-nothing decode failure happens
- `references/proving-a-fix-against-real-data-not-a-fixture.md` — Proving a fix against real data, not a fixture: The gate that matters is not "a test exists" but "the test uses the bytes the
- `references/the-containment-layer.md` — The containment layer: A type mismatch is unavoidable to find; a process death is not acceptable. Wrap
- `references/candidate-plan.md` — Candidate plan: Use the live `discord_tickets` table as the authoritative ticket identity source. Store only metadat
- `references/effect-and-verification.md` — Effect and verification: For each pinned eligible row:
- `references/safe-secret-handling.md` — Safe secret handling: Use `Config.get('discord.botToken')` only in process memory. Do not put the token in argv, temporary
- `references/validated-outcome-pattern.md` — Validated outcome pattern: A successful run should retain four artifacts beside the deployment record:
- `references/contract.md` — Contract: Treat synchronization as four separate contracts:
- `references/safe-implementation-pattern.md` — Safe implementation pattern: On bot readiness, run a full backfill for active/non-closed tickets. Record per-ticket scanned and i
- `references/verification-matrix.md` — Verification matrix: Before deployment, run focused helper/contract tests, the full relevant suite, syntax/build/lint/dif
- `references/common-falsecompletion-cases.md` — Common false-completion cases: `messageCreate` exists, but only future messages are captured; pre-existing channel history remains 
- `references/related-production-evidence.md` — Related production evidence: Pair this reference with `candidate-acceptance-verification` for exact candidate pins and independen
- `references/live-identities-guild-1206196176337240104.md` — Live identities (guild `1206196176337240104`): | Object | ID | Note |
- `references/what-is-not-automatic.md` — What is not automatic: Stored `category_id` affects **new** ticket channel create only (`parent: categoryId` in `_createTic
- `references/mergesafe-put-required.md` — Merge-safe PUT (required): `PUT /api/admin/discord/ticket-panels/:id` in `server/modules/discord/index.js` MUST load the existi
- `references/admin-ui-deploy.md` — Admin UI deploy: Source: `/var/www/VenaryService/admin-mui/src/pages/discord/DiscordTickets.tsx`
- `references/channel-move-recipe.md` — Channel move recipe: 1. Backup panel row + `buttons` + open-ticket channel IDs under `/root/DEV/backups/venary-ticket-pan
- `references/query-trap.md` — Query trap: `discord_ticket_panels.buttons` is TEXT, not jsonb. `jsonb_typeof(buttons)` fails. Export to a file,
- `references/evidencegated-sequence.md` — Evidence-gated sequence: 1. **Classify as R3.** A live database mutation is production state; republishing the panel is an ex
- `references/required-report.md` — Required report: Disposition: accepted/blocked/rejected.
- `references/category-change-is-not-a-channel-move.md` — Category change is not a channel move: `category_id` (panel default or per-button override) is applied only when a ticket channel is create
- `references/common-pitfalls.md` — Common pitfalls: Database mutation without republishing leaves the visible Discord panel stale.
- `references/validated-deployment-sequence.md` — Validated deployment sequence: 1. Bind the exact accepted candidate pin and independent verdict immediately before mutation. Recomp
- `references/complete-ticketfeature-review-before-sol.md` — Complete ticket-feature review before SOL: After the owner-authorized deployment and parent verification, inventory the complete existing surfa
- `references/lessons-from-the-validated-review.md` — Lessons from the validated review: A service being active, source being present, a public HTTP 200, or a static test passing is not pro
- `references/contract-2.md` — Contract: The Discord bot owns one webhook per numbered ticket channel. Admin replies must use `WebhookClient`
- `references/backend-shape.md` — Backend shape: 1. Add a migration for `discord_ticket_webhooks` keyed by `ticket_id`, with unique `channel_id`/`web
- `references/verification-gates.md` — Verification gates: Unit-test identity sanitization, avatar fallback, no-mention payloads, AES-GCM round trip/tamper rej
- `references/pitfalls-learned.md` — Pitfalls learned: Process-local in-flight maps do not protect a second service process or a restart. Use a database le
- `references/step-0--is-there-a-real-log-at-all.md` — Step 0 — is there a real log at all?: `server/modules/discord/logging.js` advertises five categories
- `references/step-1--what-discord-itself-will-and-will-not-tell-you.md` — Step 1 — what Discord itself will and will not tell you: Audit log action types that touch voice:
- `references/step-2--current-occupancy-live-readonly.md` — Step 2 — current occupancy (live, read-only): Run `scripts/voice_occupancy_probe.py <guild_id>`. It opens a short-lived gateway
- `references/step-3--reconstruct-historical-sessions-from-discordlevels.md` — Step 3 — reconstruct historical sessions from `discord_levels`: `leveling.js` `onVoiceState`:
- `references/step-4--the-exclusion-rule-that-makes-the-answer-honest.md` — Step 4 — the exclusion rule that makes the answer honest: Message XP writes the same `discord_levels` row (`last_message_at` and `updated_at`),
- `references/step-5--pinning-sessions-to-a-specific-room-tempvoice-only.md` — Step 5 — pinning sessions to a specific room (TempVoice only): For a join-to-create room, `discord_tempvoice_channels` holds one row per live room
- `references/reporting-shape.md` — Reporting shape: Lead with the direct answer (names + local-time join/leave), then the one-paragraph
- `references/pitfalls-4.md` — Pitfalls: 1. Snowflake columns in this schema are `TEXT`: `WHERE channel_id = '1571…'`. A bare
