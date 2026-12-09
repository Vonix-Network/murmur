---
name: production-change-verification
description: Use when verifying production-bound candidates. Pin, gate, independently review, and activate only with fresh evidence.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/production-change-verification sha256:5cf231cfb6f32328; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Production Change Verification

## When to Use

Use this skill for production-bound changes where correctness depends on source code, configuration, service activation, and live behavior. Keep every candidate unaccepted until an independent verifier accepts the exact candidate digest.

## Operating contract

1. **Classify before protected inspection.** Unknown risk is at least R3. Record the owner/effect pin, allowed and denied scope, rollback path, verifier class, and stop conditions. Keep credential values out of context; reference environment-variable names and protected paths only.
   - When an exposure names an environment variable, do not infer that it identifies the current application credential. Resolve service-managed environment, Hermes profile/default `.env` sources, inherited child-process environments, and protected/encrypted application settings as separate credential domains. Same variable name does not prove same physical token.
   - Search hidden/gitignored environment files and retained backups structurally when scoping local copies, but return only paths, assignment counts, ownership, and mode. Never print, compare, hash, decrypt, or log secret values. A missing assignment in one source is not proof that every source or running child is clean.
2. **Inspect live state before changing it.** Read service unit paths, active release links, migration ledger, live schema/privileges, provider registry rows, readiness endpoints, and artifact-copy scripts. Source presence is not deployment proof.
   - Inspect both the launcher PID and its credential-consuming child PIDs. A gateway can be clean while an MCP child inherited a profile credential. Removing a source file does not clear an already-running process; after separately authorized restarts, verify fresh PIDs and zero count-only matches.
   - Keep local cleanup, process restart, protected-store rotation, and upstream provider revocation as separate effect/evidence records. File deletion or a failed local request is not provider-side revocation.
   - See `references/profile-env-vs-service-env.md` for the reusable safe probe procedure and source-attribution matrix.
   - Before changing a shared/global routing or identity setting for one feature, enumerate its consumers and explicitly bind the broader scope; do not silently repoint unrelated guilds, tenants, commands, or services to satisfy a single destination.
   - Keep source acceptance, persisted configuration, runtime activation, and downstream effects as separate states. Read back the active process/artifact/config after activation; if activation is blocked, report the source/config as staged or changed but do not claim the feature is live. A separately authorized one-off effect may be completed and verified without implying persistent automation is active.
   - If the service runs directly from a dirty editable tree, enumerate every tracked and untracked change before activation. Do not describe a scoped candidate as deployable when restart would activate unrelated changes in the same runtime tree; require an explicit whole-tree authority or stage an isolated immutable release.
   - If the owner disputes having initiated an effect, do not infer authorization from a worker's success report. Treat agent-created scripts, transient systemd units, detached helpers, and one-shot activation artifacts as untrusted effects until attribution is proven. Correlate the exact journal timestamp with durable session/tool history, transient-unit invocation metadata, shell/audit records, and the exact script or command that ran. Attribute only when evidence binds the session/agent to both the producer and the effect command; otherwise report `ATTRIBUTION_UNPROVEN` and preserve the effect boundary.
   - Keep identity domains separate: map every process to its unit, profile/home, command line, and messaging identity before naming a culprit. `/root/.hermes` + `hermes-gateway.service` is distinct from another profile/home and service; a `--replace` flag in one domain is not evidence against another.
   - After an agent-created one-shot completes, verify it is no longer active across cron, timers, transient units, enabled unit files, process trees, and persisted helper paths. Preserve forensic artifacts until owner review; removing the unit does not erase attribution evidence.
3. **Build a candidate packet.** Record changed paths, exact commands, exit codes, artifact hashes, route identities, schema assumptions, and unresolved blockers. Separate acceptance from effect authority.
4. **Run deterministic gates locally.** Include unit tests, static/AST checks, migration/schema checks, negative tests, service-unit verification, whitespace checks, and artifact checksum verification. Run `sha256sum -c` from the manifest's release root (or use an equivalent explicit directory binding), because relative manifest paths are resolved against the caller's current directory and a wrong working directory creates a false failure or validates the wrong files. Keep logs compact but retain durable evidence paths.
5. **Use an independent read-only verifier.** The verifier starts from the pinned candidate, reruns gates independently, tests negative behavior and runtime path selection, and returns `accept`, `reject`, `escalate`, or `operator_action_required`. A worker's confidence or test summary is not evidence.
6. **Reverify every changed candidate.** Any patch after a verifier rejection invalidates affected evidence. Never carry forward a prior green verdict across route, schema, queue, service, or test changes.
7. **Activate only after acceptance.** Apply migrations only after a verified backup and schema-compatible migration plan. Verify the live service serves the new artifact and that readiness, not merely process-active state, remains healthy.

### Ordered player-impacting control-plane effects

When a production scheduler coordinates a player-impacting command with a separate power or lifecycle request, model the operations as an explicit awaited sequence. A successful console-command HTTP response proves request delivery, not in-game execution or player disconnection. Send the player-facing command first, await its transport completion, apply a bounded settle interval, and only then dispatch stop/restart. Never use fire-and-forget calls or `Promise.all` for these ordered effects. After any wait, re-check that the operation is still executing before crossing the irreversible power boundary; cancellation and terminal states must not be resurrected by the timer. Test request order and elapsed time with an injected clock, then keep live player-impact verification separate from source acceptance and service activation.

See `references/ordered-player-impact-control.md` for the reusable Pterodactyl kick/stop sequence, exact-order test pattern, activation read-back, and dirty-tree boundary.

### Profile-scoped gateway and durable delegation readiness

For Hermes/Kanban profile changes, treat readiness as a runtime cutover candidate rather than a static YAML edit:

- Pin the exact root config, every affected profile config/metadata path, dispatcher settings, current gateway PID/start time, dispatcher-lock holder, and the explicit no-restart boundary. Never report “ready” from file writes alone.
- Preserve each profile's existing provider, MCP, plugin, Discord, skill, and gateway sections. Stage only the routing/toolset keys in scope. A narrow `no_mcp` worker surface must not be created by accidentally deleting protected MCP definitions from an operational profile.
- Write list-valued toolsets as structured YAML or through a structured configuration API. Do not pass textual list syntax to scalar-only setters; read back the parsed type and effective platform toolset.
- Keep the owner-facing profile separate from the Kanban orchestrator. Use an empty default assignee so unassigned work is skipped rather than silently executed by the owner-facing fallback. Keep automatic decomposition off until explicit assignment semantics are verified.
- Use one dispatcher only: `dispatch_in_gateway: true` belongs to the intended dispatcher profile; all other profiles must be false. Verify the actual lock holder and gateway identity before cutover. Do not start orchestrator or verifier profiles as gateways when the dispatcher is designed to launch them as profile-scoped workers.
- Keep the verifier on a separate provider family and restrict it to read-only Kanban/evidence tools. Profile isolation is not an OS security boundary; same-user terminal access remains broad authority.
- A manual restart is a separate owner-authorized effect. Before handing off, run YAML parse/read-back, profile roster, assignee discovery, dry-run dispatch, lock-holder/service observations, and a fresh check that no worker spawned or auto-assigned. Report the current running process as stale pre-cutover state until the owner restarts it; do not claim runtime activation.
- If a repair accidentally drops protected sections, restore from a known-good backup before reapplying scoped routing changes. Never reconstruct secret-bearing provider blocks from memory or print their values; preserve them opaquely.

### No-dedicated-test-server production-test workflow

When a customer has no disposable test server and asks to test an existing production server, treat the request as a bounded production mutation, not as ordinary panel automation. Require an explicit human/user-session confirmation bound to the exact tenant, panel target, run id, requested scope, and short expiry; an agent-generated phrase or generic trust=`act` state is insufficient. Before any backup or power effect, run a read-only storage/headroom preflight using authoritative disk limit/usage and conservative expected backup/test growth. If required values or capabilities are absent, return `BLOCKED` and do not guess.

The mandatory order is:

```text
DRAFT -> PREFLIGHTED -> CONFIRMATION_REQUIRED -> CONFIRMED
-> BACKUP_CREATING -> BACKUP_VERIFYING -> BACKUP_RETAINED
-> BOOT_REQUESTED -> BOOTING -> MOD_TESTING -> TERMINAL
```

Require a verified, retained world backup with a durable run note before booting. A backup-list read, accepted backup request, or power request is not proof of backup completion or readiness. The test must have a hard deadline, bounded console/file evidence, and truthful terminal outcomes (`PASS`, `FAIL`, `TIMEOUT`, `AMBIGUOUS_UPSTREAM`, or `BLOCKED_MISSING_CAPABILITY`). Never report success from process-active/running state, an accepted power signal, or a worker's self-report alone. If file read/upload, backup-create/verify, readiness/log, or deployment effectors are missing, keep the corresponding phase blocked; do not substitute guessed Pterodactyl endpoints, console commands, or local copies.

See `references/production-test-without-dedicated-server.md` for the reusable state machine, capability matrix, confirmation binding, headroom formula, and negative-test matrix.

### A deploy script that stages is not a deploy that runs

Read the script's own final line before believing a deploy is done. Several installers in
this fleet are deliberately split: they copy the release, atomically repoint `current`,
install the unit, and then print **`STAGED … NOT STARTED`** with a note about a cutover
step. Running that script changes nothing at runtime, and reporting it as deployed is
wrong even though every command returned zero.

- **Do not start the service merely because the script stopped short.** The staging/start
split usually exists because starting has its own hazard — a competing session holder, a
required cutover order, or a rollback the script cannot take. Establish why the boundary
is there before crossing it.
- **Confirm the actual session/credential holder before restarting.** A note saying
  "another process still holds the token" can be stale: check the live holder rather than
  the comment (e.g. whether the competing service is already disabled). Restart the
  process that genuinely owns the resource; do not start a second one that would
  invalidate the first.
- **Re-check the unit's environment wiring after any deploy that reinstalls the unit.** A
  script that writes `EnvironmentFile=` lines from a template can silently drop a file an
  earlier hand-edit added. Read `systemctl show <unit> -p EnvironmentFiles` immediately
  after the install and before the restart, and diff it against what the running service
  needs.
- **A restart activates the whole staged tree, not the file you edited.** Enumerate what
  the release contains beyond your change before crossing the boundary, and say so in the
  report.

Verify activation by artifact identity, not by service state: hash the served binary from
its `current` path, compare it to the candidate you built, and read a fresh PID and start
time. `active` after a restart proves only that something started.

### A server-side probe is not the user's path

Artifact identity proves legs 1 to 4. A user-facing fix needs legs 5 and 6 too, and those
are the ones that come back as "still broken": cookie scope the browser will actually send,
the redirect the receiving page actually accepts, the bundle the page actually references.

Before saying a login, redirect, or UI fix is verified live, enumerate the legs, mark each
`walked` / `by-hand` / `unwalked`, and state the by-hand ones. A cookie you hand to `curl`
proves the server accepts it; it does not prove the browser stores it for that host or that
sign-in returns the visitor where you intended. Judge the destination with the receiving
page's own allowlist function, including its hostile inputs, rather than assuming it shares
yours. See `references/user-path-evidence-legs.md`.

#### Build the artifact from the pin, in a worktree of its own

A deploy asked for as "ship commit `abc1234`" is a claim about *that commit*, so the
binary must be compiled from a checkout at exactly that ref — not from whichever tree is
easiest to reach.

- **Create a throwaway worktree at the pin** rather than building in the main checkout.
  The main checkout is usually dirty with unrelated work, and `cargo build`/`npm run
  build` there silently bakes those edits into the artifact you then ship.

  ```bash
  git fetch -q origin && git worktree add -q /tmp/pin -b tmp/deploy <sha>
  cd /tmp/pin && git log -1 --format='%H %s'        # confirm the ref actually landed
  ```

- **Never share a build cache across concurrent checkouts.** A `CARGO_TARGET_DIR` (or
  `node_modules`, or a Gradle build dir) pointed at one directory from several worktrees
  makes the "current" artifact belong to whichever build finished last. A build you
  started for one pin can be silently overwritten by a later build of a different pin,
  and the file's mtime will look correct either way. Give each pin its own target dir, or
  build one thing at a time and copy the artifact out immediately.
- **Identify the artifact by its contents, not its timestamp.** After any doubt, query the
  binary for symbols that only the intended commit carries:

  ```bash
  strings target/release/<bin> | grep -c '<marker added by this commit>'
  strings target/release/<bin> | grep -c '<marker a LATER commit would add>'   # must be 0
  ```

  Asserting both directions is what distinguishes "my pin's build" from "a newer build
  that happens to sit in the same path". Doc-comment text is stripped by the optimizer,
  so pick markers from real code — a function name, a string literal, a log line.
- **Build one commit at a time when the task spans several.** If a session merges and
  deploys more than one pin, finish and ship the first artifact before starting the second
  build, or they will contend for the same output path.

## Capability-gated external effects

Before a production file/artifact deployment, enumerate the live tool contract and require a distinct gate for each needed capability: target identity, current state/player impact, backup or rollback point, upload/write, remote read-back, power control, and readable post-change logs/console. Directory listing is not file read or upload. If a required effector is absent, stop with `BLOCKED:effector`; do not substitute guessed endpoints, local filesystem copies, console commands, or a process-state claim. If a candidate is repaired or rebuilt, recompute its final hash and invalidate all earlier candidate-specific evidence before deployment.

For provider/model work, route identity is a tuple, not a convenient alias:

```text
provider alias + catalog model + runtime model + base URL
+ catalog protocol + client endpoint + reasoning/effort
```

- Bind the exact catalog identity. Do not manufacture a friendly alias such as `luna` when the catalog identity is `gpt-5.6-luna`.
- If a compatibility protocol label differs from the client transport implementation, represent both explicitly and test the mapping. Do not accept a generic provider row merely because its model name matches.
- Require a distinct provider registration when the effect is intended for a distinct route. A migration that mutates generic `openai` can silently reroute unrelated models.
- Assert the route tuple at runtime before queue work begins, including an empty-queue startup. A successful empty cycle is not valid evidence if route or credential validation was skipped.

### Service-backed model/provider configuration changes

For a live service model switch, preserve the route tuple as an auditable candidate rather than editing only a friendly model label. Resolve the exact model ID, provider identity, wire protocol, endpoint host, and credential-presence state from approved configuration without exposing secret values. For OpenAI-compatible AWS Bedrock Mantle endpoints, represent the route as a named/custom endpoint with `provider: custom`, `base_url`, and explicit `api_mode: chat_completions`; do not convert it to native `bedrock` unless native IAM/Converse behavior was explicitly requested.

Before mutation, make a mode-0600 backup and use an atomic write. Atomic replacement may change ownership to the invoking operator, so explicitly restore and verify the service account ownership and restrictive mode before restart. Read back YAML and assert the exact target route plus preservation of unrelated service configuration. Then restart only under the separate effect authority and verify configuration parse, service active/running, readiness or MCP health, fresh runtime PID, and service-specific verification. A successful restart, process-active state, or config presence alone is not proof of model selection.

See `references/service-model-route-switches.md` for the secret-safe route tuple, ownership pitfall, and verification packet. For custom Bedrock/Mantle Responses-vs-Chat transport failures, fallback classification, and service-user config ownership, see `references/responses-transport-diagnosis.md`.

### Config-write validation (admin API, console, any editor for a live service)

A configuration editor is part of the service's safety surface, not a convenience wrapper. Whatever writes that file — an admin HTTP route, an interactive console, a CLI — must validate at the RUNTIME's standard, and must be reviewed as production code.

- **Parseability is necessary, not sufficient.** `serde_yaml::from_str` / `yaml.safe_load` / `json.load` succeeding proves only that the file is well-formed. A config can parse perfectly and still be refused by the service's own readiness gate, which then fails at `ExecStartPre` and leaves a dead service with no obvious cause. After every write, run the runtime's OWN readiness/blocker function against the result and roll back if it does not clear.
- **Compare blockers by stable CODE, never by human sentence.** Readiness messages embed the value they describe ("model X is not in the allowlist"), so a before/after comparison of message TEXT reports a brand-new blocker whenever a legitimate value changes — and a correct edit gets refused. Expose a parallel code set (`agent.model.not_allowed`, `provider.allowed_model_ids.empty`, …) and diff the codes. Add the code set beside the sentence set rather than replacing it: the sentences are the operator-facing copy, the codes are for decisions.
- **Do not make it worse, rather than "only accept a perfect config".** Requiring zero blockers on write makes an already-unready file unrepairable through the very interface meant to fix it. Permit an edit that removes or leaves blockers unchanged; refuse only one that INTRODUCES a new code. Assert all three cases (rename stays legal, new blocker refused and file restored verbatim, repair of a broken file allowed).
- **Reuse the audited write path; do not build a second editor.** Backup → validate → atomic replace → re-parse → rollback-on-failure → audit is one implementation, shared by every front end. A GUI/TUI/CLI that writes YAML itself is a second, untested editor for the file that decides whether the service starts. When a console needs a write, call the same function the HTTP admin route calls.
- **No credential VALUE may be reachable from an editor's state.** Display variable NAMES plus set/missing only. Enforce it structurally (there is no field that can hold a value) and pin it with a test, so a screenshot of the UI cannot leak a secret.
- **Stage, then confirm, then write.** A single Enter must not be able to change a live model. Require an explicit commit step and show the pending delta, the backup promise, and the rollback behaviour before it happens.


## Queue and JSON boundary gates

For authenticated candidate queues and promotion workers:

- Commit a visible lease before model calls or global-table writes; reclaim stale leases; use bounded retry/backoff and durable status transitions.
- Reject raw tenant residue before any global write. Scrubbing after insertion is not equivalent to a pre-write gate.
- Normalize database JSON at the boundary. Production drivers may return JSON/JSONB as a decoded object, a JSON string, or (for valid payload shapes) a list/scalar. Decode strings with `json.loads`, then validate the expected object schema; reject malformed or wrong-shape values without writing globally. Tests must cover both decoded-object and string-form JSONB.
- Serialize JSON explicitly when writing through drivers that do not install a JSON codec; do not rely on a fake connection accepting Python dictionaries.
- Make promotion idempotent across crash points: a retry after a global insert but before queue completion must deduplicate safely.
- Test failure paths with a connection that fails at the global write and assert the queue returns to retryable/rejected state, never falsely promoted.

## Worker and oneshot success semantics

A background worker's process exit status is an operational claim. It must be truthful:

- `ok=true` requires zero failed rows, no unresolved route/credential errors, and all required terminal transitions committed.
- If any row fails, return a nonzero exit status or an explicit failure verdict that the service manager records as failed. Include counts, not sensitive payloads.
- A missing executor, missing effector, or unavailable downstream path must be `allowed=false`/blocked, never a successful result with a reassuring message.
- Test empty queue, one successful row, one rejected row, one retryable row, and mixed success/failure. The mixed case is the critical guard against top-level false positives.

## Migration and service gates

### Test-side-effect and service-account ownership gate

A test or verifier is not read-only merely because it makes no intended application change. Importing production runtime modules can initialize log rotation, databases, timers, or other writers. Before running broad tests against a service checkout, identify every runtime write path and isolate it; never run the application test suite as `root` against a live service tree when the service uses a dedicated account. After the run, re-check ownership, modes, mtimes, and unexpected files under live data paths before trusting service health. A service-active result immediately after testing does not prove safety because a daily-rotation writer may fail only on the next log event. See `references/test-runtime-log-ownership.md` for the verified Venary failure chain, probes, and recovery boundary.

For Node-based Venary tests, make the boundary explicit in both the runner and logger: set `NODE_ENV=test` (or a dedicated test flag) in the package test command, and make the logger suppress file transports when `NODE_ENV=test`, the explicit flag is set, or `String(process.env.NODE_TEST_CONTEXT || '').startsWith('child')`. Node 22 may report `NODE_TEST_CONTEXT=child-v8`, so an equality check for `child` is insufficient. Add a regression test that imports the logger under direct `node --test` with `NODE_ENV` unset and asserts that neither the combined/error nor security logger installs a rotating file transport. Run the full suite, then re-check live log ownership and mtimes; a redirected test stdout does not isolate application-created log files. See `references/venary-test-isolation-repair.md` for the reusable implementation and verification recipe.

Before live application:

1. Confirm the migration ledger and current schema version.
2. Confirm target tables, columns, constraints, roles, RLS, grants, and provider registry schema match the SQL.
3. Create and verify a rollback-capable database backup.
4. Apply through the canonical migration runner where possible; do not bypass the migration ledger with ad-hoc SQL.
5. Stage an immutable release containing the exact binary, migrations, and runtime files the unit references.
6. Read the unit's `ExecStart`, `WorkingDirectory`, credential paths, `Environment`, user/group, and sandbox restrictions. Verify the runtime path exists in the staged tree; a source path in the repository is irrelevant if the service points elsewhere.
7. Run `systemd-analyze verify`, then start/restart only within pinned authority. Confirm the new release link, service readiness, live route metadata, and post-action health.
8. If a required credential file is absent or placeholder, stop. Installing a unit skeleton is not proof that the worker is running.

### Owner-requested dashboard preview deployment

When the owner explicitly asks to put visible UI updates live for inspection, treat this as a narrowly scoped, reversible **dashboard preview effect**, not as acceptance of the full product or authorization for control-plane, migration, fleet, billing, tenant-runtime, DNS, or publication effects.

For a ground-up public-site or Mobile Edition preview, keep the preview candidate separate from the production source and use a dedicated wildcard-covered subdomain when available. Stage the built `dist/` into an immutable unique release directory, record a candidate digest, atomically update a `current` symlink, and install a dedicated nginx vhost with explicit `noindex`/preview headers. Reuse the existing wildcard certificate only after verifying its live path and `nginx -t`; do not invent a second certificate or DNS operation. A preview URL is an owner-authorized external effect, but it remains distinct from production acceptance and cutover.

Preview acceptance checks must include: HTTPS and `/healthz` if provided; representative public route matrix; static assets; login/register/account-link/legal route availability; browser DOM/visual inspection at desktop and 390x844/430x932; mobile dock scroll clearance; external live-product hrefs; API resource requests and CORS behavior from the preview origin; noindex headers; active-release read-back; and a fresh production URL/body hash comparison showing production isolation. Record any preview-origin CORS limitation as an environment residual rather than weakening live-data honesty or changing production CORS as part of the preview. For the bounded CORS-repair branch, see `references/preview-origin-cors-repair.md` and `references/preview-static-release-and-origin-matrix.md`.

Use a route-by-route origin matrix, not one successful public API request: for every API path the candidate actually calls, probe the exact preview-origin `GET` and, when the browser will send credentials, JSON, or other non-simple headers, the exact `OPTIONS` preflight. Keep public-read and auth/session paths separate. A public Minecraft endpoint returning `200` with `Access-Control-Allow-Origin` does not prove `/auth/me` or login works; an auth preflight that returns HTML or an `Allow: GET,HEAD` response without CORS headers is a browser-path residual. Verify `Access-Control-Allow-Credentials` whenever cookies are intentionally used, retain a denied-origin negative probe, and do not broaden credentialed auth CORS merely to make a static preview pass.

Verify preview containment at the public edge, not only in the vhost source. A server-level `add_header X-Robots-Tag noindex` can disappear when a more specific `location` adds its own headers because nginx inheritance is replacement, not merge. Check `curl -I` for `/`, representative routes, and `/login/`; if `noindex` is absent, report the containment warning and repair the vhost as a separately scoped configuration change before claiming formal preview review readiness. Do not infer the header from source configuration alone.

For fixed mobile docks, measure the actual visible scrollport state: inspect the dock rectangle and the bottom-most visible substantive content or interactive control at the maximum scroll position, including safe-area/scroll-padding clearance. Do not compare the dock against the full `main` or document bounding rectangle; a long page's full rectangle spans the dock by definition and creates a false overlap finding. If a verifier uses that geometry, correct the verifier and rerun it before treating the result as a product defect. Browser screenshots or vision reports that disagree with the live DOM are hypotheses; confirm the current public DOM, computed visibility, rectangles, and API responses before rollback or further mutation.

Rollback is the reverse symlink to the prior release plus read-back and public verification. Preserve the prior release until the owner requests cleanup. Never report preview deployment as production release or accept a candidate merely because its preview route returns HTTP 200.

1. Inspect the live dashboard release, service unit, current symlink, PID/start time, and rollback releases before staging.
2. Pin the exact source HEAD, dirty-tree scope, dashboard changed-path hashes, build output, and excluded effect domains. A dirty repository may only be used for a dashboard-only preview when the scope is explicitly bound; never package the whole tree or activate unrelated changes.
3. Run dashboard typecheck, production build with mocks disabled, lint, and `git diff --check`. Require build provenance (lockfile-resolved framework version equals the standalone artifact version).
4. Stage an immutable release under a unique preview ID, preserve the previous release, generate checksums **excluding the checksum file itself**, atomically repoint `current`, and restart only the dashboard service. If a checksum manifest includes itself, its first verification will fail; regenerate it with `find ... ! -name SHA256SUMS` before any restart/read-back.
5. Verify a new service PID/start time, active release path, full checksum read-back, local/public readiness, representative public route matrix, security headers, and at least one visual browser inspection. A route HTTP 200 is not proof of authenticated or backend-connected user paths.
6. Report the exact preview URL(s), release path, artifact hash, service lineage, rollback target, and scope limitations. Keep full-product acceptance and paying-customer readiness separate; a successful visual preview does not clear Sol, database/RLS, fleet, billing, restore, monitoring, support, or legal blockers.
7. Treat screenshot interpretation as a hypothesis, not a missing-content verdict. After cutover, inspect the live DOM at the exact public URL for expected headings/cards, computed opacity/visibility, bounding rectangles, document height, page-level overflow, and public API resource requests. Scroll through the page and capture follow-up screenshots before deciding that an animated, below-fold, or data-populated section is blank. Reconcile visual reports against DOM presence and live API responses before rollback or further mutation.
8. Use certificate-verified HTTPS for public verification. Never disable TLS verification to make a probe pass; pair route status with active-release read-back, candidate markers, and checksum verification.

For this reusable release/rollback, checksum, and post-cutover visual/DOM verification pattern, see `references/dashboard-preview-deployment.md`.

## Public static-site live-registry releases

For an enterprise public listing backed by an admin-controlled registry, make the live API the only source of server records and membership. A build-time artifact may contain enrichment keyed by stable live IDs (media, editorial metadata, thumbnails), but it must never emit a `servers` registry, create rows, retain deleted rows, or serve as a membership fallback. On a successful live response—including `[]`—clear prior rows, timers, polling-ID sets, and status state, then render only that response. On API failure, fail closed with an explicit unavailable state; do not display stale registry data unless a separate, explicit availability/SLO policy has been pinned and labeled as fallback behavior. Fetch optional enrichment only after live membership succeeds and merge it by live ID. Compare generated artifacts against the live registry after the build; source presence alone is not deployment evidence. For the Vonix recipe and the rejected snapshot-fallback pattern, see `references/static-live-membership-release.md`.

- If an independent verifier times out, is orphaned, or returns no final verdict, the candidate remains unaccepted. Retry once with a compact read-only brief and a bounded timeout; if it still cannot finish, stop with `E-SOL-PREFLIGHT`/`E-EVIDENCE` rather than substituting parent-owned checks or the implementation worker's self-report. A parent can perform additional checks, but those do not become independent acceptance evidence.
- If a pin digest check reports a mismatch, independently recompute the prescribed canonical digest before escalating; do not trust a copied expected digest or a worker's claim that the pin is invalid. If the recomputation matches the embedded pin digest, continue with the verifier's normal disposition.

## Independent verification checklist

The verifier must independently check:

- candidate/pin digest and dirty-tree scope;
- exact route tuple without synthetic aliases;
- decoded and string-form JSON fixtures;
- raw-residue rejection before global writes;
- durable lease/backoff/retry and idempotent crash recovery;
- truthful mixed-result exit status;
- missing-executor/effectors fail-closed behavior;
- migration schema and privilege effects;
- systemd path/artifact alignment and readiness;
- absence of credential values in logs, diffs, reports, and artifacts.

A verifier rejection remains binding until the candidate changes and the named gates are rerun. Do not verifier-shop.

## Cross-session source/live drift audits

When the owner asks whether features or updates disappeared after an old snapshot may have been activated, run a read-only **feature inventory audit** rather than checking one suspected file. Reopen the authoritative project registry, handoff, status, and acceptance index; enumerate every accepted, deployed, source-only, superseded, blocked, and not-performed record for the target service; then reconcile each feature against four independent layers: candidate/manifest hashes, canonical source, live database schema/data shape, and the running service/static artifact. Report each item with one explicit state such as `PRESENT_LIVE`, `SOURCE_PRESENT_NOT_PROVEN_LIVE`, `DB_PRESENT_NO_SOURCE`, `DISABLED_NOT_REMOVED`, `MISSING_OR_REVERTED`, or `NOT_DEPLOYED_BY_RECORD`.

Use the migration SQL to discover the real table and column names before querying live PostgreSQL; never infer table names from feature labels or treat a failed guessed query as evidence of removal. Compare exact candidate paths with `sha256sum`, but do not call a changed hash a regression until you inspect successor records, diffs, and supersession. A source-only candidate, an applied migration, a loaded process, and an enabled user-facing feature are separate claims; prove each at its own layer. For dirty editable trees, record the complete `git status --short`, unit `WorkingDirectory`/`ExecStart`, fresh PID/start time, health response, protected-route negative checks, static bundle hash, and feature-specific journal markers. Do not read applicant answers or print credentials while proving catalog counts, revision IDs, or delivery/status rows.

Use one compact matrix per feature: `record -> expected paths/hashes -> current paths/hashes -> schema/read-back -> runtime/static read-back -> classification -> blocker`. Treat superseded and blocked records as provenance, not live regressions; treat an accepted source-only record as not deployed by that record even if later source/runtime evidence suggests an unrecorded activation. If the final claim is that no accepted feature was removed, obtain a separate read-only cross-check against the same matrix and preserve the exact evidence paths.

See `references/source-live-drift-audit.md` for the reusable inventory matrix, safe probes, status vocabulary, and a compact command recipe.

## Feature-flag activation and background-telemetry gates

For a production feature controlled by a server-side opt-in flag, distinguish **initializer activation** from **functional background work**. A global flag can start a worker while no eligible rows, policies, credentials, or downstream targets exist; a startup marker is not proof that polling or effects occurred.

When the flag lives in a protected systemd `EnvironmentFile`:

1. Inspect the unit's exact `EnvironmentFile`, service user, current PID/start time, and source-level feature gate. Record the pre-state without printing unrelated values.
2. Create a mode/owner-preserving rollback copy before editing. Treat a multi-secret environment file as opaque except for the named key and structural metadata.
3. Apply only the named key atomically. Preserve one physical `KEY=value` assignment per line, existing line endings, ownership, restrictive mode, and all non-target bytes. Do not generate the file through a shell/JSON-escaped string that can insert a literal `\\n`, collapse assignments, or silently remove required database settings.
4. Before restart, parse the edited file structurally: assert the target is exactly the intended boolean, required dependency keys remain present, no duplicate target assignments exist, and every non-target line matches the rollback copy. If parsing cannot prove this, restore the backup and stop.
5. Restart only under explicit effect authority. Verify the fresh PID, `active/running`, exit status, restart count, required listener/readiness, inherited process flag, and absence of startup/configuration errors. Search the application log for the feature initializer's success/failure marker.
6. For background telemetry, separately verify usable downstream credentials for every configured panel, at least one eligible enabled policy/target if the implementation polls only policy rows, fresh sample timestamps/data, and no action history or effect unless explicitly authorized. If the global flag is enabled but the eligible set is empty, report `INITIALIZED_BUT_NO_TELEMETRY_ELIGIBLE`, not `telemetry healthy`.
7. Never enable a policy or use a live server restart as a telemetry test without separately binding the exact server scope, policy, effect authority, rollback/abort path, and owner intent. Prefer a read-only connection/resource probe or an explicit telemetry-only mode.

See `references/feature-flag-activation-and-telemetry.md` for the reusable secret-safe procedure, structural diff checks, and evidence vocabulary.

## Split-source telemetry and automated protection gates

When a production monitor receives current usage from one endpoint and configured capacity/limits from another, treat them as one explicit sample-construction contract. Do not coerce a missing limit to zero, label valid data unavailable because the freshness clock was captured before the request completed, or verify a post-action state using an endpoint that omits the capacity field. Build one validated combined sample helper and reuse it for normal polling, boot verification, and acceptance evidence.

For threshold-triggered remediation, separate initializer activation, valid telemetry, breach debounce, countdown state, action execution, and terminal history. A monitor is not functionally proven by `enabled`, `started`, service-active, HTTP 200, or a worker report. Require fresh sample timestamps, exact configured limits, remaining-value calculations, durable action state, and a terminal success/failure record. On a failed stop/offline gate, fail closed and do not issue the subsequent start; repair the bounded wait or state contract as a successor candidate and re-review it.

Treat the monitor/controller lifecycle as a separate failure domain from the protected service. If durable history records `process_restart` while the action's `started_at` is empty, classify the remediation as interrupted before effect execution; correlate the controller's exact systemd journal window and startup prerequisites before naming a downstream stop, boot, or world-save failure. A clean service stop, a repeated startup failure, and an unknown initiating actor are separate findings. Never convert a service-active/running state or a pre-trigger uptime into proof that the protected Pterodactyl action executed.

Use a bounded, measured shutdown window for slow modded or stateful runtimes, tolerate documented transient states such as `stopping`, and still require authoritative `offline` before starting. Verify boot with the same combined usage-plus-limit sample path and require numerically valid telemetry, not only `running`. Never manufacture a live breach merely to test automation; use a naturally eligible event when separately authorized, and preserve the event history plus post-action read-back.

### Pterodactyl RAM-protection stop/start recovery

For the owner-pinned automatic RAM-protection path, the action sequence is explicit and awaited:

```text
kick @a Ram Overload
→ save-all flush immediately
→ wait 15 seconds
→ stop
→ wait 20 seconds
→ kill
→ confirm authoritative offline
→ start
→ verify fresh running telemetry
```

Do not insert `save-off` between save and kick, do not move `save-all` ahead of the kick, and do not start immediately after `stop`. The 15-second post-save delay and 20-second post-stop grace are part of the acceptance contract, not tuning suggestions. After `kill`, require an authoritative `offline` read-back before `start`; if kill or offline confirmation fails, fail closed and do not start. Keep the actual live player-impact cycle separate from source acceptance and service deployment; deterministic tests should inject the clock/sleep function and assert command order plus exact `15_000`/`20_000` millisecond waits.

If the policy schema retains a legacy `allow_kill` field, treat it as compatibility metadata only: an old `false` value must not disable the mandatory kill step for this RAM-protection path. Return/read back the normalized policy consistently so the dashboard cannot present kill as optional. Before a live effect, pin the panel lane, human server name, server ID, current state, player-impact evidence, rollback copy, and post-restart readiness probe. A diagnostic response that omits player count is not a zero-player result.

Verify the active controller before editing. Venary's `server/services/pterodactyl-ram-protection.js` is distinct from the generic native safe-restart controller under `/opt/pterodactyl-mcp/restart_jobs.py`; similar console commands do not prove the same runtime path. See `references/pterodactyl-ram-protection-sequence-20260905.md` for the exact state machine, negative cases, scoped deployment gates, and staging pitfalls. The older `references/pterodactyl-ram-restart-resilience.md` remains useful for general telemetry/readiness cases but must not override this owner-pinned sequence.

See `references/background-telemetry-protection.md` for the reusable sample contract, timing rules, bounded remediation sequence, live-cycle evidence matrix, and interrupted-watcher recovery pattern.

## Voice-provider candidate gates

For a Nyx or similar voice-path change, treat provider protocol, protected credentials, service activation, and Discord playback as separate evidence domains. A local framing test or active sidecar never proves the live provider account or user path.

1. Read the actual provider implementation, runtime config, service unit, handoff, and deployment docs before editing. Pin the exact provider, model, voice, endpoint, output format, auth mechanism, and credential-variable names; never expose credential values.
2. Keep the repository template disabled by default. Stage activation only in a protected runtime config after required STT, TTS, control-plane, and shared voice credentials are present; fail closed before binding when any required credential is missing.
3. Implement the provider behind the existing voice abstraction with explicit URL-scheme validation, bounded input/audio/timeout limits, structured error redaction, and a retained rollback provider that has no unnecessary unit dependency.
4. Use a deterministic local protocol peer to assert parsed frame fields, order, required authentication placement, completion/error handling, PCM validation, and forbidden cross-protocol fields. Treat this as framing evidence only.
5. Run repository gates plus `systemd-analyze verify` and offline `systemd-analyze security` for changed units. Verify units against the exact staged filesystem root they reference; a source checkout that lacks an `/opt/...` `ExecStart` path has an unavailable staging gate, not a passing deployment check. Hash the final diff only after all edits, then obtain one independent read-only review against that exact pin; any material edit creates a successor candidate and invalidates the prior verdict.
6. **Reconcile a topology change across implementation, config defaults, tests/fixtures, active documentation, unit paths, and live runtime config before pinning.** Search for the old host, port, transport, provider, and role names; read live listeners (`ss -ltnp` or the service-specific equivalent) and every affected unit/config before reserving a bind port. Propagate one chosen port through implementation, defaults, CLI help, units, tests/fixtures, docs, and live config. A source-only search or free-looking config value is insufficient because a co-located listener can make an otherwise correct worker fail at bind time. Treat active documentation acceptance claims as gates: resolve every cited test name/symbol against the actual test tree and ensure it asserts the stated property; replace generic or stale citations before pinning.
7. **When a hosted STT/TTS provider is moved from a laptop proxy to a co-located worker, bind the worker/gateway handoff to the declared local loopback path and keep the provider call direct.** Test the TUI/keystore boundary separately: managed voice key names must be editable while remaining outside the chat model keypool. Inventory protected env files by variable names, counts, owner, and mode only; a missing provider assignment is a credential-readiness blocker, not proof that the existing assignment is valid. If a required direct-provider credential assignment is missing, stop before staging or activating the provider-selected runtime config; report only the variable name, protected file, owner/mode, and exact owner action. Do not silently switch to rollback audio or call the path live.
8. Keep provider generation, control reachability, voice-channel join, and audible Discord playback as separate gates. Do not activate a service, join a channel, or claim live audio without separate effect authority and fresh read-back.

See `references/voice-provider-integrations.md` for the reusable ElevenLabs Text-to-Dialogue recipe, rollback pattern, and command gate sequence.

## Evidence report format

Report in this order:

1. **Disposition:** pass, rejected, blocked, or local-only.
2. **Evidence:** exact commands/probes and compact real outputs.
3. **Changed paths:** only files actually modified by this candidate.
4. **Live effects:** applied/not applied, with release/migration/service handles where safe.
5. **Blockers:** concrete failed gates and owner-authority actions.
6. **Residual risk:** distinguish code defects from missing credentials, unavailable routes, or external state.

Never describe a candidate as production-ready while any unresolved P0–P2, false-positive success path, route ambiguity, schema mismatch, or unverified service artifact remains.

## References

- Session-specific Tecton worker-agent findings and reproductions: `references/tecton-worker-agent-finish-20260804.md`
- Pair this skill with `evidence-gated-agent-orchestration` for the risk state machine and `read-only-code-review` for review-only source inspection. Those skills may be curator-protected; this skill carries the application-specific gates discovered here.
- For owner-disputed live effects and agent-created transient units, use `references/agent-effect-attribution.md`.
- For SSH timeouts and Fail2ban/UFW remediation, use `references/ssh-fail2ban-timeout-troubleshooting.md`.
- Static live-registry release recipe and deterministic negative cases: `references/static-live-membership-release.md`.
- Evidence-leg inventory for user-facing fixes (cookie scope, post-auth redirect, hashed assets): `references/user-path-evidence-legs.md`.
- Kinetic/Pterodactyl mod deployment gates and the validated missing-effector stop path: `references/kinetic-minecraft-deployment-gates.md`.

## Delegated-build interruption recovery

When a gateway restart or connection drop interrupts delegated implementation, inspect the exact worker/session handle, durable output files, process tree, worktree, candidate pin, and partial artifacts before retrying. Resume the exact lineage first; if unavailable, preserve inspected partial edits and launch a bounded successor with the same task brief and pin, recording `SUCCESSOR_AFTER_SESSION_LOSS`. Never overwrite a non-empty result or report completion from an empty/missing output. Parent-owned diff inspection and fresh gates are mandatory after recovery. See `references/gateway-interruption-recovery.md`.

## Provenance and deployment-script gates

### Preview-origin CORS repair pattern

When a browser reports `Failed to fetch` while a direct API request returns 2xx, pin the exact page origin, API URL, method, and response—not just the error string. Compare actual `GET` headers and `OPTIONS` preflight headers for the preview origin, the production origin, and a denied origin. A 2xx JSON response without `Access-Control-Allow-Origin` is a browser failure, not evidence that the API is healthy for that page. Inspect the live middleware mount and allowlist before changing frontend code.

Prefer the smallest exact-origin addition to the existing non-credentialed public-read middleware. Never use wildcard ACAO, broaden global credentialed CORS, or attach preview access to auth, admin, or mutation routes. Preserve the denied-origin negative test and verify that auth routes still lack ACAO. Pin pre-change and candidate hashes, keep a rollback copy, and record the exact one-line/diff scope.

For R3 CORS repairs, the independent verifier must prepare its check plan before reading worker conclusions and must not recursively search logs or result directories. If the verifier sees worker conclusions early, writes despite a read-only contract, or otherwise contaminates ordering, the verdict is `BLOCKED`, not acceptance; rerun with a compact prompt and exact file/probe allowlist. Activation requires syntax, exact-diff, preflight/GET, denied-origin, service restart/readiness, and browser DOM/API read-back gates. The browser must transition from the failure state to real live data with no console errors. Acceptance and the separately authorized service/config effect remain distinct.

### WebSocket disconnect and reverse-proxy incident diagnosis

When a browser reports a generic WebSocket close such as `1006`, treat it as a symptom rather than a root-cause label. A failed HTTP upgrade (`401`, `403`, `302`, TLS failure, timeout, or origin rejection) can surface as `1006` because no close frame was established. Separate the page/Access gate, application session gate, WebSocket-ticket gate, WebSocket upgrade (`101` expected), and post-upgrade application/user-path gate. Unauthenticated origin probes are not evidence of the failing authenticated browser session.

Use the exact authenticated path when available: compare ticket issuance and WebSocket upgrade at the origin and public hostname, inspect required session/Access material without exposing values, and correlate one failure timestamp across tunnel/proxy metrics, access logs, origin logs, and application logs. Treat an active tunnel, HA connection count, or healthy HTML response as transport evidence only—not proof of WebSocket/user-path health. Conversely, historical QUIC warnings do not establish current causality when fresh metrics show active connections and zero origin proxy errors. Report `authenticated WebSocket handshake failure; exact layer unproven` until the failing request is pinned to application auth, Access, proxy/tunnel, or post-upgrade gateway behavior. See `references/websocket-handshake-incident-diagnosis.md`.

For reverse-proxy WebSocket repairs involving Cloudflare Access, tunnel ingress, nginx, and a loopback-bound application, use `references/reverse-proxy-websocket-repair.md`. It captures the validated candidate shape, nginx map case-sensitivity pitfalls, exact endpoint scoping, activation order, reverse-safe rollback, and the boundary between infrastructure verification and authenticated browser acceptance.

For production release hygiene or a source/live drift repair, verify the entire artifact chain before any cutover:

1. Compare the declared manifest, lockfile-resolved dependency, build output dependency, packaged artifact, active release, and running process separately. A matching source manifest is not proof of the live artifact.
2. For frontend standalone builds, assert the packaged framework version equals the lockfile-resolved version before staging. Rebuild from a clean `npm ci` tree when the installed tree is invalid or drifted; do not package a stale `.next` tree.
3. Production staging must require an exact reviewed source identity and a clean checkout. If the release ID is only `HEAD` while the tree is dirty, fail closed rather than labeling uncommitted content immutable.
4. Never let a compatibility/restage helper copy `target/debug` into a release or mutate the active release in place. Retire it or make it an explicit non-mutating failure guard; production uses `target/release`, immutable staging, migrations, and checksums.
5. After local remediation, rerun deterministic gates and read back live health/readiness and the active release link. A passing local build does not authorize deployment or prove production was fixed.

Provider-budget or entitlement failure during a required review is `BLOCKED`/`E-PROVIDER`, not a review verdict. Preserve the candidate and do not silently substitute another model or claim readiness from parent-owned gates.

### Owner-waived independent-review effect

An explicit owner instruction may authorize a bounded production effect even when named verification gates are intentionally waived. Treat the waiver as effect authority only: record `VERIFIER_WAIVED_BY_OWNER` / `UNACCEPTED`, never as acceptance. Name every waived gate (for example independent review, mobile/touch, or concurrent-client runtime evidence) and retain it as an explicit residual. Before mutation, still require the exact candidate pin, fresh parent deterministic gates, scoped changed paths, verified backup/rollback, effect-specific authority, and a post-effect activation/read-back gate. A nonblank public browser render proves delivery/presentation only; if the application remains in `Connecting...` or no authenticated/gameplay state is observed, record the user path as unverified. A later owner manual check is useful live evidence but does not retroactively become an independent verifier verdict; do not reuse the waiver to authorize unrelated effects or broaden scope.

- Treat process-active/running state as an observation only; acceptance requires readable readiness and candidate-specific artifact/load evidence.
- Treat a directory listing as inventory evidence only; it does not prove remote file contents, upload capability, or deployment.
- Rehash repaired/rebuilt artifacts before reuse; never carry an earlier digest or verifier verdict onto a changed candidate.
- Do not publish a public announcement until remote upload/read-back, boot, intended initialization, related-error checks, and stable readiness all pass.
- Returning success because the loop itself ran, despite failed rows.
- Starting a timer/service before its credential path and runtime files exist.
- Trusting an exit-0 restart without verifying the deployed artifact and readiness endpoint.
- Applying a verifier's verdict to a later candidate revision.
- Reporting a backup, migration, or live effect without a verifiable path, ledger row, release link, HTTP status, or service/readiness result.
- Treat a build-time server snapshot as an acceptable registry fallback on a public admin-backed listing without an explicit, pinned availability policy.
- **Do not build the deploy artifact from the main checkout, and do not share one build cache across pins.** A dirty tree bakes unrelated edits into the release, and a shared target dir lets a later build of a different commit silently replace the artifact you already verified.
- Do not accept an artifact's mtime as proof of its provenance; grep it for a marker only the intended commit carries, and for one a later commit would add.
- Treating a copied or stale pin digest as authoritative without recomputing the canonical digest locally.
