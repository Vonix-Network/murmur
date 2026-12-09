---
name: production-deployment-operations
description: Audit production deployments for systemd/container hardening, secrets, health/readiness, reverse proxies, Postgres roles/RLS, backups/restore, observability, rate limiting, non-root ownership, rollback, migration safety. Use for repository ops without a live destructive deploy.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/production-deployment-operations sha256:af2ca23d6c337186; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Production Deployment Operations

Use this skill for repository-level production-readiness passes spanning service managers, containers, proxies, databases, recovery, and observability. The deliverable is concrete additive artifacts plus a severity-ranked gap report, not generic advice and not a live deployment.

## Operating contract

1. Inspect existing deployment artifacts and application contracts before editing. Health routes, bind addresses, database pools, migration runners, and rate limiters determine what infra can safely assert.
2. Preserve unrelated worktree changes. Restrict edits to operator-approved paths.
3. Add safe repository artifacts and runbooks. Do not start, stop, reload, migrate, restore, or otherwise mutate live services unless explicitly authorized.
4. Separate fixed artifact defects from residual application or environment launch gates. Do not claim that adding Redis, Prometheus rules, or a restore script closes integration work that was not executed.
5. Produce a standalone gap report with P0/P1 findings, material improvements, validation evidence, and explicit actions not performed.

## Cost-aware procedure loading and pre-cutover identity

- After a context boundary, reload only the smallest procedure needed for the next active step. Do not broadly reload every previously consulted skill when its content is already available and the task branch has not changed.
- A pruned or unresolved skill still requires exact-name resolution and a fresh load before work that depends on it; this exception does not justify reloading unrelated procedures.
- Determine the active database from the running service's configuration/environment and process identity before using any on-disk database file as migration or rollback evidence. A repository's SQLite file can be present while production is using PostgreSQL or another configured backend.
- Before any active source/static swap, verify that the named service supervisor has a working control path. If PID 1 or a unit appears present but the systemd private socket/D-Bus control path is unavailable, stop at the verified backup/stage boundary. Do not signal the live process, manually spawn a replacement, or partially activate files outside the supervisor; record the exact blocker and retain the rollback handles.

## Explicitly authorized scoped deployment

The default posture is audit-only, but a direct named-owner deployment command is a separate effect authorization. When that authority is present, do not treat a passing candidate review as deployment authority by itself; bind the effect to the exact accepted candidate and keep database, DNS, migration, billing, and control-plane effects separately scoped.

When the owner directly says “deploy,” “ship,” or “fix and deploy” for a named accepted candidate, treat that instruction as the required effect authority and continue through preflight, rollback preparation, activation, and read-back; do not return a routine owner-action blocker. Resolve relevant metadata, wrapper, staging, or route defects autonomously when the candidate, scope, rollback, and safety contract remain unchanged. If candidate identity or evidence is defective, issue a successor and rerun the affected gates rather than repairing the reviewed record in place. Stop only for unresolved ambiguity, unsafe scope, an unavailable required effector, a failed safety gate, or failed post-effect verification; do not substitute a plan or candidate-only result while the requested deployment remains in scope.

When an owner says “Fix it” or “get it back up” immediately after a specific live-incident or source-versus-live gap report, treat it as the same narrow effect authority only when the exact fault, target paths, activation path, and rollback boundary are unambiguous. Bind the effect to the proven repair; do not broaden it to inactive integrations, migrations, credentials, or unrelated dirty work. Once that authority is explicit, do not return a routine owner-action blocker merely because the work still needs the ordinary recovery/read-back sequence; stop only for unresolved ambiguity, unsafe scope, an unavailable required effector, a failed safety gate, or failed post-effect verification.

### Resolve readiness against the service's actual environment before activation

Run readiness exactly as the supervisor will run it. If the service uses an environment file, invoke the probe with a child shell that loads the file (`set -a; . /etc/<service>.env; set +a`) without printing values; an interactive shell check that omits inherited variables can falsely report missing corpus/MCP lanes. Verify non-secret paths and local dependency listeners separately, then require the loaded-environment readiness result before restart. Keep any environment-file edit narrowly scoped to non-secret wiring, make a root-only rollback copy, and read back only variable names and readiness status.

**Sourcing an env file can silently truncate a value that systemd reads correctly.** A
`KEY=host=… port=… password=…` line has no quotes in many hand-written files; systemd's
`EnvironmentFile=` takes the whole line, while `. file` word-splits at the first space.
The service works and every hand-run probe reports the feature unconfigured — which sends
you hunting in application code. Single-quote any value containing spaces
(`KEY='host=… port=…'`, safe for both readers), and when sourcing, assert the value's
**length** against the file's raw length rather than merely asserting it is non-empty.
"Is it set?" passes on a truncated value; "is it 117 chars?" does not.

Do not treat a passing readiness check as acceptance when the candidate's deterministic or security gates are failing. A host preflight can be repaired independently, but activation still requires exact-candidate acceptance and every required gate.

### Client-side eligibility is not effect authorization

Before activating a candidate that adds a client-side guard around a consequential effect (delivery, purchase, transfer, permission, or state transition), inspect the authoritative server/control-plane handler and trace the request path end to end. Reproduce the invalid boundary from outside the UI—wrong location, identity, replay, missing state, or equivalent—and require the server to reject it without changing state, balances, or audit rows. A disabled button, client helper, browser check, or successful happy-path test proves presentation behavior only; it does not prove the effect boundary. Keep the adversarial probe outside the candidate tree and retain its result as parent-owned evidence.

### Read the live control-plane rows before believing a mapping fix works

Hash equality through the public edge proves the accepted candidate is **served**. It does
not prove the feature it adds produces a correct value, because the defect can be in the
join or the write target rather than in the shipped bytes. A mapping editor that displays a
blank field, or a lookup that resolves the wrong row, is fully deployed and still wrong.

So after activating anything that reads or writes a control-plane mapping (panel ID per
server, tenant routing row, external-system link), do all three:

1. **Read the authoritative rows and the presentation rows side by side**, printing the join
   key with each value. A blank in the editor is then attributable to the row, the join, or
   the render — instead of a guess.
2. **Fetch the endpoint the UI consumes** and compare field-by-field against those rows.
3. **Reconcile the identifiers you are about to have the owner set.** If the live mapping
   already holds values (`a0b7f085`, `9d78d4e1`) that differ from the ID the bug report
   named, the report's identifier is a hypothesis. Say which IDs are live, which are
   missing, and let the owner confirm — do not present the reported ID as the fix.

Reading those rows read-only over SSH has two traps worth pre-empting:

- **Do not nest a sourced env file inside an already-quoted `ssh "…"` command.** The local
  shell eats the inner quotes, the `psql -c "…"` argument splits, and you get
  `unexpected EOF while looking for matching '`. Use a quoted heredoc instead so every
  `$VAR` expands on the target:

  ```bash
  ssh "$HOST" 'bash -s' <<'EOS'
  set -a; . /etc/<service>.env; set +a
  export PGPASSWORD="$DB_PASSWORD"
  psql -h "${DB_HOST:-127.0.0.1}" -p "${DB_PORT:-5432}" -U "$DB_USER" -d "$DB_NAME" \
       -X -q -A -F'|' -t -c "SELECT ..."
  EOS
  ```

- **Bare `psql` is not the app's connection.** It defaults to the unix socket as the local
  role, which fails with `role "root" does not exist`; a `libpq` DSN in another env file
  can fail with `fe_sendauth: no password supplied` if the driver path was never present.
  Use the split `DB_*` variables the service itself uses and export the password, or
  `psql "$DSN"` — never infer the connection from the shell user.

And at the close of the deploy: **the release binary must be newer than every changed
source file.** Compare `stat -c '%y'` on the artifact against each edited file before
shipping; a build that ran before a later edit produces a release that is missing the fix
while every test and hash gate passes on the newer tree.

### Effect-wrapper and read-back discipline

- **A deploy script must not carry its own copy of a file that also lives in the repo.**
  An inline `cat > /etc/systemd/system/<unit>` heredoc duplicates a tracked unit, and the
  two drift. The failure mode is silent and looks like anything but the deploy: a unit
  fix is applied to the installed file, the next deploy rewrites the unit from the script
  and drops it, the feature regresses, and the installed unit *still looks correct*
  because the script just wrote it. Ship the tracked file
  (`scp deploy/<unit>.service`) and rewrite only the values that legitimately vary per
  environment (`APP_DIR`, `PORT`) with a targeted `sed`. One source of truth, reviewable
  in a diff. When a fix must land in a unit file, check whether the deploy script owns
  that file before believing the fix will survive.
- **A probe that runs before the service finishes booting reports a false failure, not a
  real one.** A process-heavy startup (history backfill, index warm) can take several
  seconds after the unit reports `active`, so an immediate `curl` returns `000` against a
  service that is healthy moments later. Distinguish the two by re-reading after a short
  settle **and** by reading the journal: a genuine boot failure shows a panic or an exit
  before the bind, while a slow start shows a reaching-the-listen-line log and then
  serves. Do not redeploy or roll back on the first `000`; confirm with
  `systemctl is-active` plus the journal's last lines before treating it as an outage.
  **`000` is also what a probe of a route that does not exist returns**, so a deploy
  script's built-in health check can report failure on a perfect deploy if it curls a
  path the app never serves (`/healthz` against an app with no such route). Read the
  script before trusting its verdict, and confirm with routes you have seen answer:
  two or three real application paths, loopback first, then the public edge. The
  journal reaching its listen line plus a real route answering `200` outranks the
  wrapper's own summary line.
- **A nonzero deploy-wrapper exit does not identify the effect state.** A wrapper can
  activate the release and then fail an early or transient health/readiness probe, so
  treat the result as `EFFECT_UNKNOWN` until you read back the target release symlink,
  active binary hash, unit state/PID/start time, settled health, and the intended public
  route. Report the wrapper exit separately from the verified effect outcome; never
  rerun an ambiguous deployment blindly, because the first invocation may already have
  replaced the live artifact.
- **A healthy service does not prove an asynchronous external reconciliation succeeded.**
  When startup or an admin save calls a remote control-plane API (Discord message,
  webhook, registry, etc.), read the journal for the reconciliation result and read back
  the exact remote object by ID. Verify target scope, owner/author, cardinality,
  rendered fields/embeds, and duplicate/deletion policy; a `200` health probe, source
  hook, or process-active state proves none of these. If the call is intentionally
  non-blocking, wait one bounded settle interval before declaring the effect unknown,
  then report service health and remote-feature health as separate dispositions. Do not
  force a live data edit merely to test a trigger when startup reconciliation already
  exercises the same publisher; label the edit-trigger path as source-verified but
  runtime-unexercised.
- **Re-read exact artifact identity and critical socket ownership after settling.** After
  activation and every follow-up restart, hash the live executable and runtime docs,
  read the active PID/start time/restart count, query both `is-active` and `is-enabled`
  for primary and alternate units, and map the critical listener with `ss`. Readiness or
  `401` health only proves that *some* process answered; if the hash or listener owner
  differs from the pinned candidate, classify the result as external drift and stop
  claiming exact-candidate completion.
- **Treat disabled units as manually startable, not absent.** A unit can report
  `disabled` while active and stealing an in-process listener from the intended service.
  Require the listener PID to match the intended main PID when the topology is
  single-process; otherwise record the sidecar topology explicitly and keep the two
  health dispositions separate.
- **Freeze evidence when a concurrent writer appears.** Capture hashes, mtimes, unit
  state, listener ownership, and journal events, preserve the writer's files and
  rollback handles, and stop repeated stop/overwrite attempts until the owner resolves
  ownership. Chasing a live writer creates a mutation race and destroys attribution.
- **Do not merge a documentation or reconciliation PR after a review check fails.** If
  deterministic gates pass but a review check is `fail` or `ACTION_REQUIRED`, leave the
  PR open, record the exact check and URL, and report it; merge only after an explicit
  owner decision or a fresh passing review.
- **Verify the public route before choosing the deployment probe.** Inspect the live
  reverse-proxy vhost and upstream mapping, then test the direct backend and public edge
  separately. Treat unit names, directory names, preview labels, and deploy-script comments
  as advisory: a service named `dev` may be the upstream serving a production hostname.
  A healthy loopback port proves only the backend; a public asset hash or unique candidate
  marker matching the pinned source proves that the requested hostname is serving the
  candidate rather than an unrelated site or cached predecessor.
- **Audit headless-browser host resolution before calling a public render live-edge evidence.** A Chrome launched with `--host-resolver-rules=MAP <public-host> 127.0.0.1` makes `https://<public-host>` render the local origin/default vhost, not the public edge, even though the URL looks correct. Use a fresh browser profile/port without the mapping for public verification, or label mapped-browser captures as local-proxy evidence only; confirm the public edge separately with curl and an unmapped CDP run.
- **A deploy script must survive being re-run, and its preconditions must distinguish "mine" from "someone else's".** A port-in-use guard written as `if port is bound: refuse` correctly blocks a first-run collision but also blocks every upgrade, because an upgrade re-binds the same port. Compare identity instead of mere occupancy:

  ```bash
  HELD_BY=$(ssh "$HOST" "ss -ltnp 2>/dev/null | grep ':${PORT} ' | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2")
  OURS=$(ssh "$HOST" "systemctl show $UNIT -p MainPID --value")
  [ -n "$HELD_BY" ] && [ "$HELD_BY" = "$OURS" ] || { echo "REFUSED: :$PORT held by ${HELD_BY:-unknown}" >&2; exit 1; }
  ```

  Both reads must happen **on the target host** so a stale local PID cannot produce a false pass. Do not nest a command substitution inside an already double-quoted ssh string (`grep -c 'pid=$(systemctl ...)'`) — the inner quotes are consumed by the local shell and the comparison silently fails closed on a healthy upgrade. Extract each value into its own `ssh` call and compare in the local shell. When a guard refuses a legitimate re-run, fix the guard rather than bypassing it with a manual restart: the same defect will block the next deploy too. Verify the guard actually admits an upgrade before relying on the deploy script — a guard that has only ever been exercised on first install can still be wrong.
- **Strip the port match to the listener line before extracting the pid.** `ss -ltnp | grep ':$PORT '` with the trailing space avoids also matching `:${PORT}0`, and `grep -oE 'pid=[0-9]+' | head -1` picks the first socket rather than the whole line. A pattern that captures nothing yields an empty `HELD_BY`, so treat empty as REFUSED rather than as "mine".
- Write complex guarded cutovers as a script file, run `bash -n`/equivalent syntax validation, and keep SQL read-back in a separate file passed with `psql -f` or another non-nested mechanism. Avoid nested `bash -c`, `eval`, and deeply escaped inline SQL in an effect wrapper: a parse error can prevent every mutation while leaving an operator with a misleading partial log.
- Record the pre-effect service PID and start timestamp, then require a changed PID/start timestamp after restart in addition to `active/running`, exit status, restart count, logs, and user-path probes. If the wrapper fails before the effect boundary, prove whether the effect happened from live hashes and supervisor identity; never infer mutation or success from the wrapper's intent.
- Before writing a migration read-back query, inspect the actual ledger table columns and key names from the live database. Query by the declared schema (`id` versus `version`, for example), and treat an assumed column or empty read-back as a harness defect, not deployment evidence.
- Resolve readiness through the actual proxy mapping before choosing the probe URL. Inspect nginx rewrites, route mounts, and direct backend paths; test the backend route and the public edge route separately. Do not assume `/api/health` reaches an application `/health` handler when the proxy preserves `/api` on compatibility paths.

### File-backed corpus and cache cutovers

For a service that loads a Markdown/content corpus and a local asset cache at startup, stage the complete successor tree in a sibling directory, not in the active directory. Verify the staged Markdown count, cache manifest hash, supported-file count, ownership/modes, and any required generated-output scan before the cutover. Then rename the active directory to a timestamped rollback path and rename the fully verified sibling into the configured content path; this prevents a restarting process from observing a half-synced corpus or cache. Keep the rollback directory until post-cutover acceptance and record its exact path.

Treat content and binary identity as separate gates: a new corpus on disk is not loaded until the service restarts, and a new binary is not proven to use it until the startup journal reports the configured corpus path, loaded/visible counts, and zero problems. After activation, read back the release symlink, executable hash, fresh PID/start time, journal load line, loopback routes, public routes, asset URLs, and rendered-output invariants. Do not claim a content deployment from file counts or HTTP 200 alone.

For a repository with a dirty or diverged primary checkout, fetch the remote first and create a clean integration worktree from the intended remote tip. Preserve the dirty checkout; do not stash/commit unrelated owner changes merely to make a merge possible. Merge the accepted candidate there, resolve only named conflicts while preserving both sides' scoped changes, run exact-tree tests/render scans, and obtain a fresh independent review for the resulting merge SHA before pushing. A review of a pre-merge candidate does not accept the post-merge tree, even when the merge appears conflict-free.

### Deploying the result of a multi-branch merge

When several branches merged at once, the deploy has three extra hazards that a
single-branch deploy does not.

**Build from the post-merge sha in a throwaway worktree, never from a working tree.**
After a merge storm, the main checkout sits on a stale commit with unrelated dirty
files. Check the default branch's new tip out into its own worktree at the full sha and
build there:

```bash
git worktree add -q /tmp/deploy-pin -b tmp/deploy-<short> <full-merge-sha>
```

Record `sha256` per artifact. **Then prove each merged fix is inside those exact bytes**
before shipping — a successful build is not a build that contains the fix:

```bash
strings "$ARTIFACT" | grep -c '<log line, error code, or constant only the new code emits>'
```

A count of `0` on the artifact that is supposed to carry the fix means the build was
taken from the wrong tree or the wrong commit, and every test result collected earlier
belongs to a different tree. This single check catches the whole class.

**An installer that stages without starting is not a deploy.** A cutover script may
deliberately stop at "STAGED" because the incumbent process holds an exclusive external
session (a bot gateway, a singleton lock). Read its last line literally and perform the
activation as its own, separately-verified step. Before starting, re-read the installed
unit's `EnvironmentFiles` and body — an installer that rewrites the unit can regress an
environment line added by an earlier hand fix.

**When two processes contend for one external session, restart the incumbent; do not
start a second instance.** A second Discord gateway connection invalidates the first,
which reads to users as a random disconnect, and it makes the deploy unauditable. Check
whether the rival is already disabled (`grep VENARY_DISCORD_MODE=disabled`, or the
equivalent tenant/worker switch) and confirm the incumbent is the sole holder before
restarting it.

**A host that reports `degraded` is not necessarily a failed deploy.**
`systemctl is-system-running` reports the whole system, not your units. Enumerate the
actual failures and timestamp them against your effect boundary:

```bash
systemctl list-units --state=failed --no-pager
journalctl -u <failing-unit> --no-pager -n 6   # compare the failure time to the deploy time
```

A unit that failed hours before the deploy is a pre-existing condition: report it
separately as its own finding (it is still worth flagging — an expired-certificate
renewal is a future outage) and do not attribute it to the change, nor silently omit
it and let `degraded` stand unexplained.

### Hosted MCP and compatibility-adapter deployment gates

For a deployment that changes both a web API and a loopback MCP service, stage each binary in a fresh timestamped release directory and keep the prior API binary plus MCP binary as separate rollback handles. Hash the local artifacts before transfer, hash the remote staged files after transfer, activate only after both hashes match, then restart both units together and read back each unit's `active/running` state, `NRestarts`, PID/start time, journal readiness line, listener ownership, and public route behavior. A public `401` from an authenticated MCP endpoint is a useful negative-path proof; it is not equivalent to authenticated tools/list success.

**Restart only the units whose binary changed, and prove the other is unchanged.** When two services share a release stamp but only one artifact differs, restarting both is an unnecessary outage window and it destroys the evidence that the untouched service was already correct. Hash the deployed binary of the unaffected unit against its pinned value and report "unchanged, not restarted" as a positive finding:

```bash
# only api changed this round
test "$(sha256sum /opt/<app>/bin/<mcpd> | cut -d' ' -f1)" = "$MCP_PINNED_SHA" \
  && echo "mcpd UNCHANGED ($MCP_PINNED_SHA) — not restarted"
```

Conversely, do not assume a unit *needs* restarting because its sibling moved; a shared env file or a shared release directory may still require it, so read what the unit actually loads (its `EnvironmentFile`, `WorkingDirectory`, and `ExecStart`) before deciding. State the decision and its basis.

Use the target framework's actual route syntax in every newly added path and construct the router in a boot smoke before deployment. Route-pattern mistakes can panic during router construction rather than compilation, leaving systemd in an `activating` restart loop and taking down unrelated routes. After any failed activation, inspect the journal and restore the prior release before retrying; never assume the failed wrapper left production unchanged.

When replacing duplicated admin Discord execution with a loopback MCP adapter, preserve the admin-facing tool names, schemas, scopes, response envelopes, and audit identity at the adapter boundary. Authenticate and authorize the admin request before forwarding; use a dedicated server-side admin tenant/key; never expose the key to the browser or resolve it through a regular user's tenant. Verify both the compatibility surface and the optimized target path separately.

#### A settings write must land in every row the request path reads

A UI toggle that reports success while the running behaviour does not change is usually a
**split store**, not a restart problem. Measured: the dashboard wrote `dry_run` to the legacy
`mcp_connections` row, while request authentication had moved to a newer `mcp_bots` table — so
the write succeeded, the console echoed the new value back, and every destructive call still
refused with `DRY_RUN_PREVIEW`. The owner correctly suspected "the flag the dashboard writes is
not the flag the request path reads".

Before diagnosing a toggle that "did not apply":

1. **Grep for every reader of the setting**, not just the writer. `grep -rn '<column>'` across
the service, then classify each hit as reader or writer. Two tables carrying the same column
with one service writing A and authenticating from B is a half-finished migration.
2. **Trace the request path to its actual source row** — usually the auth/resolve function —
and confirm the field it reads is the field the console just updated.
3. **Write to both while the migration is in flight**, and pin it with a test that asserts the
*request-path* view changes, not the console view:

   ```rust
   store.set_controls(user, Some("allow"), Some(false), None)?;
   let tenant = store.authenticate(&secret)?;      // the path the request actually takes
   assert!(!tenant.dry_run);
   assert!(matches!(tenant.write_mode, WriteMode::Allow));
   ```

A test that only re-reads the connection row proves the console round-tripped, which was never
the broken half. Treat "the toggle shows as saved but nothing changed" as a store-divergence
investigation before considering a restart, and never fix it by restarting — a restart cannot
reconcile two rows.

### `activating` is a crash loop, and invalid startup config takes the whole service down

`Restart=always` hides a boot-time defect: the process panics before binding,
systemd re-tries, and `systemctl is-active` reports **`activating`** rather than
`failed`. A deploy that ends in `activating` is a crash loop, not a slow start, and
the user-facing symptom is a **502 on every route** — not a 404 on the one path you
changed.

Measured twice on the same surface: a route pattern with two parameters in one path
segment (invalid in axum) panics at **router construction**, so the binary never
binds. The panic is a build-time-invalidity class: the compiler cannot catch it and
the unit still installs cleanly.

- After any deploy that touches routing, config parsing, or schema bootstrap, gate on
  three reads: `systemctl is-active` must be exactly `active` (treat `activating` as
  failure), `NRestarts` must be 0, and `journalctl -u <unit> -n 50 | grep -i panic`
  must be empty.
- Exercise the new route table **before** deploying: a one-line unit/integration test
  that constructs the router catches the whole class, and a boot smoke run on the
  target host catches target-only failures.
- Prefer a deploy script that refuses to report success on `activating` instead of
  printing a stamp and moving on. A deploy stamp proves bytes moved, never that the
  process is serving.
- When a startup panic is found, recover by redeploying the previous release first,
  then fix — the outage window is the priority, not the diagnosis.

### A loaded asset can be stale even when the origin is correct

A deploy whose only change is CSS/JS can appear to do nothing: the origin serves
the new bytes, the browser runs the old bundle, and the fix is judged a failure.
That is an edge/browser **cache** holding an unversioned asset URL, not a bad
deploy, and it will happen again on every later fix.

- **Version the asset URL by content hash** (`/admin.js?v=<hash>`) and generate
  that table *at build time*. A hand-copied version constant means editing the
  asset ships the previous `?v=` and the client keeps the old file — the exact
  failure the versioning was meant to prevent.
- **Assert the URL the served HTML actually references**, and assert its bytes:

  ```bash
  URL=$(curl -s -H "Cookie: $SESS" https://<host>/<page> \
        | grep -oE '<asset>\.(css|js)\?v=[a-z0-9]+' | head -1)
  curl -s "https://<host>/$URL" | grep -c '<token unique to the new file>'
  ```

  A `200` is not proof; a marker from the new content is.
- **Distinguish edge from origin before diagnosing.** `curl -sD-` the public URL
  and read `cf-cache-status` / `age`; then repeat with
  `--resolve <host>:443:127.0.0.1` to hit the origin directly. Origin-new /
  edge-old is a cache verdict, not a code defect.
- **Never bypass the cache by patching the symptom.** Do not hand-edit the served
  HTML or drop the `?v=` query; fix the generation so the URL changes with the
  content, and let the stale object expire. Without a purge credential, a
  query-string probe is the diagnostic and a stated TTL is the honest report.
- **A generated file committed to git still needs its generator re-run before you
  trust the committed copy.** A build-time generator (`build.rs` calling a script that
  rewrites `asset-versions.json` + a `.rs` table) makes the *binary* correct while the
  *commit* can be stale, because the generator only runs at build. Check it directly:
  diff the committed table against the actual file hashes at that commit

  ```bash
  git show <commit>:<web>/asset-versions.json   # compare each value to
  git show <commit>:<web>/<name> | sha256sum     # the real content hash
  ```

  Finding stale entries is a real defect in the repo and a **non**-defect in the deploy
  — say which. Do not "fix" it by hand-editing the json; rebuild, which regenerates it,
  and commit the regenerated output separately from the feature change.
- **A build that mutates tracked files is expected here, so verify the tree after it.**
  The generator rewrites two tracked files on every build, which makes a clean worktree
  look dirty immediately. That churn is not a scope violation — but it does mean the
  artifact embeds the *regenerated* values, so confirm the generated output matches the
  assets before shipping rather than assuming the committed copy is what got compiled.

### Candidate freeze and verifier-packet integrity

- Derive a production successor from the actual live baseline when the runtime tree is dirty. Commit or otherwise pin the baseline snapshot, compare the accepted diff against that baseline, and never mirror a whole candidate over live without proving unrelated active changes are preserved.
- Inspect the live migration ledger, its actual columns, every target table's existing columns, and migration filenames before selecting migration numbers. Reject collisions with unapplied or independently introduced files; require pending DDL to be idempotent where an existing install can already contain the target object, add forward migrations at the next free identifier, and record the exact ledger read-back. Never edit a migration already recorded as applied; repair it with a new forward migration or a new candidate that leaves the applied file immutable.
- Run all deterministic gates first, then stage release artifacts as the final build step. Commands such as `clean` can remove a previously staged release directory; before freezing the pin, prove every referenced artifact exists, is a valid archive, and has its final SHA-256 in the manifest.
- Freeze the candidate, manifest, brief, and pin before independent review. Any source or generated-artifact change creates a successor pin and requires fresh gates; never review a moving tree or a stale manifest.
- If the owner corrects the candidate while a review or release build is running, stop both in-flight processes before editing acceptance-relevant files. Preserve their outputs as stale evidence, create a successor pin, rerun deterministic gates, and obtain review against the successor; never let a verifier or compiler continue against a moving tree.
- Make verifier identity bidirectional: the brief must name the exact pin path, while the pin must record the exact brief path and raw hash; preflight both directions. A packet that omits the pin path is defective even when every artifact hash is correct.
- Treat verifier path, worktree, and candidate-identity mismatches as evidence failures. Use root-owned, byte-identical Git review snapshots when the verifier mixes working directories; prove snapshot commit/tree equality and clean status with absolute commands such as `git -C <snapshot> status --porcelain=v1`, and instruct the verifier to use absolute `git -C` paths. Run at most one fresh packet retry for a packet defect; if exact identity still cannot be established, fail closed.
- Deliver unaccepted binaries only as explicitly labeled candidates. Include matching loader/version pairs, `SHA256SUMS.txt`, `sha256sum -c` read-back, and installation instructions; artifact delivery does not authorize website deployment, migrations, payment activation, or live permission testing.

1. Re-read the immutable candidate pin, independent verdict, accepted changed-path list, and generated-artifact identity immediately before mutation. Reject stale, moving, or scope-mismatched candidates.
2. Inspect the live runtime identity and deployment topology first: unit/container, user/group, working directory, active PID/start time, proxy root, and current source/artifact hashes. If production runs directly from a dirty editable tree, never mirror the whole candidate over it. Compare the active code subtree against the candidate, isolate the accepted file set, and fail closed on unrelated active-code divergence unless whole-tree authority is explicit.

   **Prove the branch relationship before choosing fast-forward.** Checking out a candidate over a dirty live tree is a fast-forward that can silently revert production work, so treat "live is behind" as an assumption to be tested, not a finding. Confirm ancestry with `git merge-base --is-ancestor <live-HEAD> <candidate-HEAD>`, then test each dirty file's content by hash against the candidate's **entire history for that path** (`git log --all --format=%H -- <path>`, then `git show <rev>:<path> | sha256sum`), not only against the candidate tip. Files whose bytes appear nowhere in the candidate lineage are unreconciled work that the deploy would destroy; a per-file diff against the parent commit showing *every* file differing is likewise not evidence of a contained feature delta. Read the live migration ledger by name only (for example `SELECT id FROM schema_migrations ORDER BY id`) to settle whether untracked migration files are already applied — a name-only query answers the blocking question without printing any credential. Back a dirty tree up as a patch plus a tar of untracked paths, and prove the patch is restorable with `git apply --reverse --check` before relying on it: an unverified backup is not a rollback handle.
3. Establish rollback before effect: back up every replaced runtime file and the current static artifact; verify archive contents and pre-deploy hashes. Stage replacements on the same filesystem, preserve ownership/mode, hash the staged files, and do not change active names until staging passes syntax/config checks. Generate archive path lists from actual machine-readable report/JSON content, never from display-formatted line-number output. Record `missing_before` for accepted files that are new at runtime, and on rollback remove only those paths after restoring archived files; verify archive names, bytes, and hashes before effect.
3a. Treat webserver readability as a pre-cutover gate, not an inference from root access: identify the actual non-root worker serving the target, then test directory traversal and opening every regular staged static file as that worker (for nginx, use a bounded `sudo -u <worker>` probe). A root-run `os.access()`/`test -r` is insufficient because it can pass for files that produce a live `403`. After the swap, repeat the worker read probe and the local/public asset GET. If modes need repair, change only metadata (normally directories `0755`, public regular files `0644`), prove the content/tree hash is unchanged, and record the repair separately from candidate content acceptance.
3b. Use one deterministic tree-digest algorithm for candidate, stage, live, and edge comparisons; define relative-path normalization and traversal order explicitly. Do not compare an `os.walk()` digest with a differently ordered recursive-glob digest, because identical bytes can yield different order-sensitive hashes.
4. **Never build in a live static root.** If nginx serves the same `dist/` directory that the build command writes, the build itself is a public effect and can destroy the prior rollback point before the service restart. Capture and verify the prior tree first, build into an isolated staging directory or immutable release, and atomically swap only after the candidate and rollback trees are both identified. A backup made after the build is a candidate archive, not a pre-deploy rollback; label it accordingly. If a candidate was already written in place, stop claiming a clean rollback, preserve the candidate, locate an independently verified prior artifact, and record the static effect and remaining rollback gap.
5. When the backend candidate is already present in a dirty runtime tree, an archive made after the edit preserves the candidate, not the old runtime file. Capture the exact pre-edit file before mutation whenever possible; otherwise record `exact_pre_candidate_source_unavailable` rather than presenting a candidate copy as rollback. Do not reconstruct a prior runtime file from `HEAD` when unrelated dirty runtime changes were already active.
6. Use atomic same-filesystem renames for scoped source files and static directories. Do not modify database rows/schema, DNS, CDN/control-plane settings, or systemd unit policy unless those effects are separately named and authorized. A static-directory swap under an unchanged nginx root does not require an nginx reload; still run `nginx -t` when the installed aggregate config is part of the gate.
7. Restart only after active-path read-back passes. Capture the pre-effect PID/start timestamp; verify `active/running`, a changed PID/start time, exit status, restart count, startup logs, and the intended user-path probes. If repeated failed starts trip systemd's start-rate limiter, fix the underlying cause first, then use `systemctl reset-failed <unit>` followed by one fresh `start`; do not treat the rate-limit state as a new application diagnosis. A same-PID/same-start-time result means the intended restart effect was not proven, even if the unit is currently healthy.
8. Verify public static activation through the real edge, not just local files: fetch a newly hashed candidate asset with `curl --compressed`, compare its SHA-256 to the active file, and use `--resolve` to distinguish CDN/edge behavior from the origin when needed. HTTP 200 alone does not prove the accepted artifact is being served.

### Static release and edge read-back traps

- Distinguish **overlaid paths** from **byte-changed paths** in a staged release. A new fingerprinted JS/CSS filename may be absent from the prior release by design, while an overlaid poster/favicon may remain byte-identical. Record both counts instead of treating either condition as a deployment failure.
- A direct loopback request to an HTTPS-enforcing application can return `301` when the production proxy normally supplies `X-Forwarded-Proto: https`. Re-run the local user-path probe with the real `Host` and trusted forwarded-protocol headers before judging readiness; do not weaken the redirect policy or label the service unhealthy from the header-mismatched probe.
- Cloudflare or another edge may transform fixed HTML while fingerprinted JS/CSS/media remain byte-exact. Compare the direct origin with `curl --resolve <host>:443:<origin>` (or the real origin address), then verify public HTML by status, content type, and required new hashed-asset markers. Challenge/analytics injection is a known transformation; raw public HTML equality is not a valid gate. If the expected marker is missing, distinguish edge/cache/routing from origin before rolling back.
- Treat inherited third-party edge console warnings separately from candidate page errors. A pre-existing CSP-blocked analytics beacon is a residual only when the app's own console/page errors are empty and the required browser behavior passes; never blanket-ignore all console output.
- Preserve intentional negative-path results in the deployment record: dotfiles/secrets should remain denied (for example `403`) and a deliberately missing path should remain `404`. These are containment evidence, not failed asset requests.

For a dirty editable Venary runtime, see `references/dirty-editable-venary-activation.md`: do not mirror the whole tree when the exact accepted paths already match; stage PostgreSQL dumps in a postgres-owned temporary directory before moving them into a root-only evidence directory; preflight runtime-writable log/data files; and validate operation-table queries against their declared schema rather than assuming a generic `status` column.
9. Treat generic `/health` carefully. Route mounts may make it a SPA fallback or an unrelated endpoint; inspect the route contract and verify the actual service/admin health path with its expected authentication status. A 200 HTML response is not JSON readiness evidence.
10. Write a durable deployment record containing owner authority, candidate pin, exact scope/hashes, service activation, public verification, database/control-plane effects withheld, and rollback paths. Retain the pre-deploy static rollback handle until the owner accepts cleanup.

## Owner-workstation tunnel release cutover

For an owner-hosted web game or app exposed through a Cloudflare Tunnel, resolve the real topology before touching the VPS: public hostname → tunnel ingress → loopback port → user-level systemd unit → immutable `current` release. Treat the repository, a VPS service list, and the public edge as separate identities until hashes connect them.

Use this order for an authorized deployment:

1. Freeze the exact clean commit and rerun deterministic gates. Build the production bundle from that tree before staging; do not build in `current`.
2. Create a timestamped sibling release with `git archive <commit>`, copy generated `dist/` from the verified build, link persistent `data/` and shared `node_modules/`, and omit review-only evidence from the runtime tree. Generate a relative-path SHA-256 manifest and require `sha256sum -c` to pass.
3. Run an isolated packaged smoke on an unused loopback port with the supervisor environment loaded without printing values. Use the unit's **exact `ExecStart` interpreter and flags**, not a dev runner: application tests may import TypeScript through `tsx`/Vite and mask startup syntax that the production runtime rejects. A source-only pass is not a boot gate. Node's strip-only loader, for example, rejects TypeScript parameter properties and enums even when `tsc`, `tsx`, and the build all pass. Require the real readiness route to pass before activation; if the exact production command fails, stop at the staged release and create a boot-compatible successor rather than deploying.
4. Read the old `current` target, service PID/start time, listener ownership, and persistent-data hash. Refuse the cutover if the port belongs to another process or if a concurrent writer changes the target.
5. Atomically repoint `current`, restart the named **user** unit through its supervisor, and preserve the prior immutable release as rollback. Do not start a second process beside a unit that owns the listener.
6. If the first post-restart probe returns connection refused or HTTP `000`, classify the wrapper result as `EFFECT_UNKNOWN`; do not blindly rerun. Read back the symlink, `is-active`, `MainPID`, start timestamp, restart count, journal listen line, listener PID, local readiness, and persistent-data hash.
7. Verify the actual public edge separately: fetch the HTML, assert it references the expected content-hashed JS/CSS names, compare decompressed asset SHA-256 values to the active release, and run a fresh unmapped browser/WebSocket smoke through the public hostname. HTTP 200 alone is not deployment proof.
8. Write a durable deployment record with owner authority, candidate commit, release and rollback paths, hashes, supervisor/PID evidence, local/public probes, browser result, and withheld DNS/database/credential effects.

Pitfalls: do not deploy to a VPS merely because the hostname is proxied; the tunnel may terminate on the owner workstation. Do not treat a successful restart as proof that the public edge serves the candidate; Cloudflare can still expose an older hashed asset. Do not call a deployment failed from the first restart-window refusal; the supervisor journal and settled read-back determine the effect state.

## Stateful external-connection and dashboard deployments

Use this lane when a service exposes a dashboard for selecting an active external connection, editing per-connection controls, or persisting an external presence/state across restart.

1. Map each state domain before editing: connection identity, active-dashboard selection, API-key/tenant routing, per-connection safety controls, persisted presence, and live worker generation. Grep every reader and writer, then verify that active-row precedence does not silently change authentication or API-key routing.
2. Keep selection and worker lifecycle failure semantics explicit. Prefer starting and validating the replacement connection before committing the active marker; if the implementation persists first, test and document the partial-failure recovery path. Do not call an activation transactional unless a failure-path test proves the old selection and worker remain recoverable.
3. Treat persistence as a transition matrix, not a single restart test. Exercise startup resume, explicit disconnect/offline, reconnect, token rotation, replacement-worker cleanup, and stale-worker completion. A generation token or equivalent ownership check must prevent an old worker from clearing newer state.
4. Separate public evidence from authenticated external behavior. Health endpoints, dashboard HTML/assets, and unauthenticated route checks prove service availability and presentation only; they do not prove an authenticated Gateway/API session, real external presence, or multi-connection behavior. If protected live interaction is not exercised, record it as `UNVERIFIED` rather than inferring success from source presence or `active/running`.
5. Record accepted residual risk as a structured caveat. If independent review identifies a non-transactional switch, reconnect normalization, or unexercised authenticated path, preserve the finding in the acceptance/deployment record and report `GRANTED_WITH_CAVEATS`; do not silently convert it to a resolved claim. A caveat does not authorize a broader effect.
6. For the final read-back, bind all evidence to the exact artifact: candidate/source diff hash, release/live binary hash, service PID/start time/restarts, health payload, public route/assets, rollback path/hash, and effects explicitly not performed. Update the durable acceptance ledger and handoff only after those values are available, and never preserve credentials, tokens, cookies, or connection strings.
7. If an optimized build exhausts scratch space, remove only disposable stale build targets after proving they are not the source tree, production artifact, rollback artifact, or evidence referenced by the pin. Rebuild from the exact candidate, recompute the artifact hash, and invalidate any earlier artifact-bound review/runtime evidence if bytes changed; never treat a later successful build as the previously reviewed artifact automatically.

## Audit order

### 1. Runtime identity and filesystem

- systemd must set `User=` and `Group=`; omission means root.
- Prefer root-owned immutable release directories and an atomic `current` symlink.
- The service account should not own release binaries or migration files.
- Remove writable application paths unless runtime state truly requires them.
- Empty capabilities, set `NoNewPrivileges`, restrictive `UMask`, private temp/devices, strict filesystem protection, namespace/address-family restrictions, and bounded restart behavior.
- For containers: use an unprivileged image user, `read_only`, `tmpfs` only where needed, `cap_drop: [ALL]`, `no-new-privileges`, init/reaping, and bounded log rotation.

### 2. Environment and secrets

- Require full role-specific DSNs from a protected environment or secret manager; never construct production DSNs from ambiguous placeholders.
- Verify environment file owner/mode without printing values.
- Keep migration/admin and tenant/runtime credentials distinct.
- Ensure SQL bootstrap handles arbitrary password characters safely and does not expose passwords in process argv. One robust psql pattern is environment -> base64 meta-command substitution -> SQL `decode` -> `format('%L', ...)` -> `\gexec`.
- Document rotation and recovery dependencies such as envelope-encryption KEKs.
- Prefer systemd `LoadCredential=` with root-owned `0700/0600` source files and private runtime credential paths (`%d`) over placing DSN values in `EnvironmentFile`.
- Keep legacy environment entries only as a bounded rollback bridge; remove them after a verified binary cutover and rollback drill.
- Before migrating an existing DSN, test the evaluated connection without printing it. Never pass a credential-bearing DSN as a command argument when a child environment or protected file can be used.

### Local PostgreSQL placement and credential cutover

For a single Vonix host with a native PostgreSQL cluster already serving the application, prefer the existing local cluster over introducing a second Docker cluster or placing database files on NFS. Preserve the applied schema and isolate with database ownership plus role separation: a `NOLOGIN` database owner, a `NOSUPERUSER BYPASSRLS` migration/admin role, and a `NOSUPERUSER NOBYPASSRLS` tenant role. Revoke `PUBLIC` database `CONNECT` and schema `CREATE`, then grant only the required roles.

Stage the cutover in this order: inspect cluster/database/migration metadata → create root-only credential files atomically → verify each DSN’s role flags and database identity → install a systemd credential drop-in → build the file-aware binary → run backup and readiness checks → restart only with explicit deployment authority → verify readiness and rollback path. A healthy liveness/readiness endpoint does not prove the new credential path was exercised.

Use a dry-run-by-default bootstrap helper. If an existing role has no recoverable DSN source, fail closed rather than guessing or rotating silently. Generate new passwords only for newly created roles or under explicit rotation authority; never place generated values in argv, logs, git, or chat.

See `references/local-postgres-systemd-credentials.md` for the compact procedure and verification patterns.

### 3. Health and readiness

- Liveness answers only whether the process is alive.
- Readiness must cover every dependency required to serve traffic, including separate privileged and tenant database pools.
- An operator preflight can supplement readiness but is not a continuous load-balancer signal.
- Active proxy health checks should target readiness, not liveness.

### 4. Reverse proxy

- Preserve intended path-prefix stripping semantics.
- Replace untrusted client forwarding headers; configure trusted proxy CIDRs separately when behind a CDN.
- Set explicit connect/send/read/client-body timeouts.
- Set a body limit appropriate to actual endpoints.
- Keep operational metrics off the public customer origin.
- Validate syntax before reload, but do not reload without authorization.

### 5. Postgres roles and RLS

- Verify the migration role is `NOSUPERUSER BYPASSRLS` only when intentionally required.
- Verify the request role is `NOSUPERUSER NOBYPASSRLS` and cannot create schema objects.
- Every tenant table must enable and force RLS and have both visibility and write policies (`USING` plus `WITH CHECK`).
- Compare exact migration filenames between release and ledger, not counts only.
- Keep existing cross-tenant database and HTTP attack probes in the release gate.
- See `postgres-rls-multitenancy` for the full isolation proof workflow.

### 6. Backups and restore drills

- A backup script should use strict shell mode, restrictive umask, custom format, temporary output, catalog verification, atomic publication, checksum, retention, and a success-age metric.
- Use a least-privilege backup role and encrypted/versioned off-host storage.
- A restore drill must refuse production-like database names, restore only into a disposable target, validate schema/RLS/migration state, record RTO, and clean up only the scratch target.
- `pg_restore --list` proves archive readability, not recoverability. Do not report a restore drill as complete unless it actually ran.

### 7. Logs, metrics, and alerts

- Bound local container/journal retention and ship logs centrally for host-loss durability.
- Avoid secrets, SQL bind values, and tenant labels in logs/metrics.
- Starter alerts should cover target down, readiness failure, pool saturation, and stale backups.
- Rules are not operational until loaded into monitoring, routed to an owner, and delivery-tested.

### 8. Shared rate limiting

- Detect process-local counters. They reset on restart and multiply limits across replicas.
- Until a shared implementation exists, explicitly constrain deployment to one replica.
- Adding Redis infrastructure alone does not close the gap. Application integration must be atomic, authenticated/encrypted, TTL-bound, timeout-bounded, observable, multi-replica tested, and have an explicit fail-closed or degraded-mode policy.

### 9. Migrations and rollback

- Build immutable releases from reviewed commits and record checksums.
- Never edit an applied migration. Add forward migrations.
- Rehearse against a production-sized clone and boot twice to prove apply/restart idempotency.
- Use expand/migrate/contract compatibility across versions.
- Roll back binaries by atomically repointing the release symlink and gating traffic.
- Do not automatically reverse schema changes or restore a backup for ordinary rollback; prefer a forward repair migration. Database restore is an incident-level data-loss decision.

### Cross-host origin cutover (same public name)

When moving production from old IP/host to new while Cloudflare keeps the hostname:

1. Prove **new local edge** (loopback health/ready, TLS vhost, metrics denied, static assets) **before** DNS.
2. Fingerprint who the CDN serves with **body SHA-256**: public URL vs `curl --resolve host:443:OLD` vs `...:NEW`. Dig showing only CF anycast is not origin proof.
3. Prove **DB parity with exact `count(*)`** on both hosts. Never accept `pg_stat_user_tables` / `reltuples` for go/no-go — they can report phantom row counts.
4. Diff env **key names** (and safe values only). Copy missing mail/public URL keys via secure path; do not casually clobber KEK/DB URLs.
5. Cloudflare: token `verify=active` ≠ DNS edit rights (IP allowlist **9109** is common). Owner dashboard flip is valid; do not paste tokens into chat.
6. After flip: re-run body-SHA (must match NEW), public path matrix, static sweep, legacy-host 301, and confirm old origin still answers direct for rollback.
7. Owner “approved cutover” without parity is preparation authority only — flip stays blocked on `E-EVIDENCE`.

Product-specific Tecton cutover detail is available only through the named skill: `skill_view(name='tectonic-agents-dev', file_path='references/domain-cutover.md')`. Do not resolve it as a local reference.

### Capacity, restart, and noisy-neighbor diagnosis

When a production chat or tenant runtime stops before a terminal verdict, diagnose capacity and lifecycle as separate hypotheses. Correlate kernel OOM records, systemd `Restart*` state, service start/exit times, process RSS/HWM, cgroup memory events, swap pressure, provider stalls/timeouts, transcript-recovery warnings, and the intended user-path health probe. `Restart=always` explains why a dead process returns; it does not identify why it died. Distinguish an OOM kill, planned/manual restart, takeover launcher, provider failure, watchdog timeout, and zero-drain shutdown.

Map every Hermes-like process to its unit, profile/home, user, command line, and messaging identity before assigning blame. An isolated profile using `--replace` is not evidence against the default gateway. Do not infer a hidden restart timer from service uptime alone: inspect timers, cron, enabled units, journals, transient units, and launch scripts, while preserving owner-disputed effect attribution.

For capacity, collect host RAM/swap/disk/tmpfs, CPU/load/PSI, top RSS processes, service cgroup `memory.current`, `memory.peak`, `memory.events`, `MemoryHigh`, `MemoryMax`, `TasksMax`, and recent kernel OOM lines. A current low RSS is not a safe capacity estimate when historical OOM HWM is much higher. A per-tenant `MemoryMax` is an isolation boundary, not proof that the host can run that many tenants. Confirm live tenant units and homes; repository templates and readiness documents are design evidence, not deployment evidence.

Size admission from separate budgets: resident platform base, per-tenant runtime cap, MCP/process overhead, database/cache, build or browser scratch, and safety reserve. State an explicit envelope for tenant count, concurrent turns, build slots, memory reserve, and queue/stop behavior. Keep heavy builds and research off the control-plane/runtime node when noisy-neighbor risk is material. Prefer a bounded `MemoryHigh`/`MemoryMax`, finite session/delegation concurrency, and a nonzero bounded drain period before customer rollout; these reduce blast radius but do not replace a host upgrade.

For the reusable probe order, evidence interpretation, and sizing worksheet, see `references/hermes-tecton-capacity-diagnosis.md`.

For Venary/Discord services that fail during Winston daily-rotate initialization because date-stamped log files have the wrong owner, see `references/venary-discord-service-startup-and-log-ownership.md`; it covers multi-transport ownership closure and separate Discord user-path verification.

### First-frame media and poster closure

When an owner reports a visible stale frame, Blender/render flash, wrong poster, or a video that appears to be replaced by an image, treat it as a live rendered-path defect even if a prior source/browser gate passed. Reproduce a cold load at the public edge and record early samples (for example 40 ms, 250 ms, and 1,000 ms) containing the requested poster URL, resolved poster, video `readyState`, `paused`, `currentTime`, `muted`, computed display/opacity/z-index, topmost element at the viewport center, and the browser request list. Distinguish an app-origin exception from inherited CDN/analytics noise.

Do not infer that the first visible image is the intended intro. Inspect the poster asset provenance and compare it with frame 0 of the exact MP4/WebM. If the poster is an old render, generate a uniquely named poster from the actual video frame 0, use a cache-safe URL, and prefer `preload=\"auto\"` when the cold-load gap is part of the defect. Preserve the actual video as the first arrival layer, the existing fallback/sound/Skip/reduced-motion contract, and the old asset for rollback unless removal is explicitly accepted. Add the regression expectation before the fix so the original candidate fails RED; then run the complete deterministic and browser gates.

For a mixed Node/Express release where the process resolves static files from `current/public`, a static-only accepted overlay does not automatically justify a service restart. Inspect startup side effects first: if restart would run an unrelated database mutation (such as presence reset), apply only the accepted generated public files with same-filesystem atomic per-file replacement, assets before the HTML shell, and no pointer/restart change. Revalidate pre-effect hashes immediately before the swap, retain a verified full-release/archive rollback, verify as `www-data`/the real web worker, and record the unchanged release pointer plus withheld restart/database effects. Public verification must prove the new fingerprinted asset hashes, the new poster request, absence of the old poster request, advancing muted video, health/service state, and preservation of every non-overlay file.

Keep evidence fields honest: separate compressed wire bytes from decompressed body bytes; do not let a parser failure or an HTTP harness 403 replace browser/curl read-back; retry with browser-faithful headers and preserve failed attempts as harness evidence rather than candidate verdicts. See `references/first-frame-media-overlay-closure.md` for the reproducible diagnostic and overlay recipe.

### Fresh source-versus-runtime audit

Before calling a production migration or remediation candidate ready, record two independent identities:

1. **Runtime identity:** systemd unit, active/substate, user/group, working directory, executable, main PID/start time, and redacted environment-file path.
2. **Candidate identity:** repository HEAD/branch, tracked modifications, untracked count, exact changed-file hashes, generated artifact hashes, and the revision used for tests.

`systemctl active`, a healthy liveness endpoint, or a successful local build proves only one narrow property. It does not prove source parity, deployment parity, migration completion, readiness, rollback, or remediation acceptance. If a source tree is dirty or untracked-heavy, reject whole-tree deployment scope and verify only an explicitly bounded file set.

When revalidating historical P0-P2 claims, bind each claim to its original commit/hash and mark it stale whenever current source, generated output, service unit, or runtime identity differs. Rerun affected gates against the exact current candidate; do not carry forward an old pass summary. A bounded remote metadata probe can prove reachability and redacted service state only, not candidate parity or migration completion.

If syntax or module-load validation fails, stop the acceptance gate at that blocker. Report the exact file:line/error and separate static tests that passed from runtime tests that could not load. Never average partial passes into a migration or remediation acceptance claim.

### Executable readiness evidence

For broad launch-readiness audits, add a scoped, non-destructive auditor under the repository's approved operations/scripts path when one does not already exist. It should:

- read checked-in artifacts and validate shell/Python syntax;
- classify outcomes as `PASS`, `BLOCKED`, or `FAIL`, with exit `1` for local defects and a distinct nonzero status (for example `2`) when local checks pass but external proof is still absent;
- perform only explicitly requested GET-only health/metrics probes;
- validate Compose interpolation with synthetic values while passing `--env-file /dev/null` so Docker Compose cannot implicitly load a real repository `.env`;
- never source deployment environment files, print secrets, call billing providers, mutate databases, start/stop services, or alter systemd state;
- include an evidence matrix that names the exact external proof needed for Stripe, deployment, restore, monitoring delivery, support ownership, incident paging, and legal approval.

Record exact counts, exit codes, skipped validators, and blockers in a durable lane report. A source-level check, local health response, offline mock, or loaded alert rule is not external launch proof. `systemd-analyze verify` against repository unit templates may legitimately fail on install-only paths; report the exact missing installed path and do not mutate host state to make the check pass.

- `bash -n` for every shell artifact.
- `shellcheck` when available.
- Compose interpolation/render validation with synthetic non-secret values.
- YAML parsing and `promtool check rules` when available.
- `systemd-analyze verify` and `systemd-analyze security --offline=yes`.
- `nginx -t` for an installed aggregate config; otherwise clearly label a snippet as statically reviewed only.
- `git diff --check` and a scoped status/diff review.
- Never turn missing optional validators into a persistent claim that the tool is broken.

## Severity guidance

- **P0:** root runtime, unusable/incorrect production credentials, public secret exposure, RLS bypass role on tenant traffic, destructive restore/rollback defaults, or direct unintended public backend exposure.
- **P1:** incomplete readiness dependency coverage, process-local limiter before scaling, no executed restore drill, unconnected alerts/on-call, missing off-host backups, unrehearsed migrations, or incorrect trusted-proxy client identity.

## Preview edge residual repairs

For Cloudflare-fronted preview `noindex` and exact-origin auth CORS repairs, load `references/vonix-preview-reverse-proxy-repair.md`. It covers nginx `add_header` inheritance, dual `/auth/*` and `/api/auth/*` route verification, preflight-only header scoping, rollback, and Cloudflare anti-bot-aware public verification.

## Support files

- `references/tecton-ops-pass-2026-07.md` captures a concrete Rust/Axum + Postgres + systemd/Compose audit, including defects found, safe artifacts added, and validation lessons.
- `references/mock-to-live-cutover-and-systemd-sandbox-gotchas.md` — executing an actual mock→live frontend cutover (stand up backend first, provision two-role Postgres, wire nginx `/api`, rebuild with `USE_MOCK=0`, verify through the public CDN edge) plus two recurring gotchas: sandboxed services (`ProtectHome`/`ProtectSystem=strict`) can't read migrations from the build tree (fix = env override → migrations staged in the release dir), and trust-gate refuses any command referencing a secret path (fix = launcher-script wrapper + metadata-only `grep -l`/`grep -c` checks). Use when doing a live deploy/cutover, not just an artifact audit.
- `references/atomic-scoped-deploy-and-edge-verification.md` — validated procedure for owner-authorized deployment from dirty editable trees: scoped candidate comparison, verified backups, same-filesystem atomic swaps, service restart/readiness gates, public CDN asset hash verification, health-route traps, and rollback records.
- `references/dirty-tree-static-build-rollback.md` — guardrails for builds that can write directly to an active nginx root, semantic prior/candidate artifact naming, and honest rollback-gap recording.
Product-specific Tecton cutover detail is available only through the named skill: `skill_view(name='tectonic-agents-dev', file_path='references/domain-cutover.md')`. Do not resolve it as a local reference.
