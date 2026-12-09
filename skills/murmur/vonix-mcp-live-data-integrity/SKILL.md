---
name: vonix-mcp-live-data-integrity
description: Debug and harden Vonix MCP handlers when live API responses lose, miscount, or misrepresent production-shaped data; covers source-of-truth tracing, bounded fixes, deterministic probes, and independent verification.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-mcp-live-data-integrity sha256:a8d6ce2082672a04; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix MCP live-data integrity

Use this skill when a Vonix/Venix/Velt MCP response disagrees with the underlying live source: counts do not match lists, records disappear, fields are silently capped, or a support bot reports uncertainty that may have been introduced by an adapter rather than the upstream system.

This is a **response-fidelity** skill, not a general MCP installation guide and not a Discord publishing skill. It applies to read-oriented production paths where the candidate may be local and reversible but correctness is production-sensitive.

## A success flag that is structurally guaranteed is not a success

When a dispatcher wraps `Ok(value)` as `isError: false`, the envelope is a statement
about the *transport*, not the work. Any tool that computes a failure and puts it in a
field (`channel_error`, `warnings`, `partial`) then reports success by construction, and
no amount of reading the handler catches it — the handler is individually correct.

Measured on the Vonix admin MCP: `discord.ticket.close` closed the record, failed the
Discord channel delete, and returned `{"ok": true, "channel_error": "..."}` inside an
`isError: false` envelope. The dashboard flipped to closed. The missing admin-plane
credential meant **every** close took that path for weeks while looking successful.

- **Derive the verdict; never assert it beside the evidence.** `ok: channel_error.is_null()`
  cannot drift. `"ok": true` next to a value you just computed can, and will.
- **Make the dispatcher read the body.** Wrap a body whose own `ok` is `false` as an error
  carrying the completed work, so the caller learns both halves and no client has to
  parse the payload to notice. Report it as `PARTIAL:` naming the summary *and* the
  reason — a reader needs to tell a permission failure from an outage.
- **Keep the completed half.** The row transition is deliberately not rolled back, so a
  body that only said `ok: false` would invite a retry that finds `already_closed`. State
  `closed: true` and the remedy (delete the channel by hand; do not re-close).
- **Sweep the siblings before declaring one bug.** One tool lying about a two-part write
  usually means its neighbours share the shape. Here `close` and `tempvoice.delete` did;
  `reply`/`claim`/`reopen`/`metadata` did not — proven by driving each through the live
  endpoint with a purpose-minted key, not by reading them.
- **A test that pins a wrong constant locks the drift in.** The stale Boogaloo fallback
  (“1.1.4, port 25722”) was asserted by two tests, so the suite reported green while the
  fallback described a server on a dead port. When a test pins deployment facts, make it
  assert *live* values and say so in the comment.

## Extending an MCP catalog: additive tools, and the gates they trip

A request to "add MCP tools for X" is a bounded additive change, but the catalog carries
several count-and-shape assertions that an addition legitimately breaks. Plan for them
rather than discovering them one failing test at a time.

**Inventory every catalog contributor before declaring a tool absent or a count wrong.**
A source file may append generated or contract-driven tools after its hand-written vector;
a regex over that file counts only the static half. Enumerate each contributor, compute the
expected sum, and compare it with the running artifact's inventory. Keep the static tool
list and generated contract count asserted separately so a later contract expansion cannot
hide behind one stale total.

**Prove absence against the running artifact, not the source tree.** "The tool is not in
`mcp.rs`" answers what is committed, not what a client can call — and the two diverge
exactly when a release is pending. When no credential is available to call `tools/list`,
inventory the deployed binary directly: byte-scan it for each tool name and require
`0` for the missing tool while a known-present tool returns a hit, so the scan is proven
sensitive before you trust its negative. Then confirm the count arithmetic
(`hand_written + generated = total`) against the same artifact.

**Derive the deployed artifact path from the unit, never from the app name.**
`systemctl cat <unit>` and read `ExecStart`; a service whose product is called `foo` can
serve `current/api`. Hashing a guessed `current/foo` path fails with "No such file or
directory" and costs a round trip. Take the state tuple from the same source —
`ActiveState`, `SubState`, `MainPID`, `NRestarts`, `ExecMainStartTimestamp` — and quote
the release symlink target, so "live" is a readback rather than an inference.

### Decide the execution lane before writing the tool

Read the existing tool this one sits beside and ask whether it **calls Discord/upstream**
or only touches the local database. A new tool inherits the shape of its neighbours, not
their lane:

- **Database-only tools stay in the local dispatcher.** They must not be added to a
  routed/admin-plane list, because that would require an upstream credential to perform a
  row edit that needs none.
- **Tools that call the external service go through the plane**, and get their own
  narrow argument validation.
- **Keep adjacent server domains separate.** A website-registry CRUD tool uses the
  registry store and a listing-specific scope; it must not route through Pterodactyl
  credentials or expose panel-mapping fields merely because both domains call records
  "servers." A database-only write must not implicitly republish Discord or another
  external surface; keep that effect separately authorized and report it as not performed.

State the split in a comment where the tools are defined. The next reader will otherwise
"fix" a local tool by routing it, which then fails closed for want of a credential.

### Say what was and was not effected

When a tool's edit only persists a row and a separate publish call applies it to the
live surface, return an explicit `"published": false` plus a note naming the call that
applies it. A caller that sees only `ok: true` will assume the external effect happened.
This is the same defect family as a success flag asserted beside a computed failure, in
silent form.

### Guard rails belong at write time, not at publish time

Reject bad input before the row exists. The operator learns immediately instead of after
a publish fails with the row already saved:

- the parent record must exist (an option attached to nothing is invisible and reads as
a silent failure);
- uniqueness constraints that the *consumer* depends on (a duplicate that makes
  "which one did they click" ambiguous) are refused at insert, with a self-match allowed
  on update;
- every identifier is shape-checked (snowflake = 15–25 digits) and every user-visible
  label is checked against the platform's real cap, not a guess;
- a missing sort/order field defaults to *append*, never to `0`, or the new row ties with
  the first existing one and renders in an arbitrary position;
- **a field the feature does not own is refused by name, not silently dropped.** Dropping
  an unsupported key reports success while changing nothing, which the caller reads as
  "the tool worked and the console is wrong" — the expensive direction. Build the accepted
  field list once as a constant shared by the schema, the patcher and the rejection
  message, so a typo'd key names the valid alternatives instead of vanishing. When a key is
  deliberately out of scope (an internal mapping column), the message must say *why* and
  where it is editable, or the next caller tries again with a variant spelling.
- **a delete that removes a row must state what it retained.** History, audit and uptime
  rows are evidence; deleting a listing is not consent to destroy it. Delete only the row,
  and return an explicit `history_retained: true` so a caller cannot report "the server's
  data is gone" — and assert it with a test that writes a history sample, deletes the row,
  and requires the sample to survive.

### Partial update: distinguish "absent" from "clear"

An update tool must leave unsupplied fields alone, and must let a caller deliberately
empty a nullable one. `COALESCE($n, col)` cannot express that: it treats an empty string
as a value but gives you no way to distinguish "not sent" from "sent empty" in the
payload. Carry an explicit presence boolean per nullable field
(`SET col = CASE WHEN $flag::boolean THEN $val ELSE col END`) and reject a call that
supplies nothing at all, naming the accepted fields.

### Tests that assert the catalog will need updating — that is correct, not drift

A tool-count assertion and a scope-prefix slice both encode the catalog's size and
order. Adding tools legitimately changes them. Update them **with an inline comment
saying what joined and why**, so the next person knows the number is a contract and not
a magic constant. Never widen a slice or delete the assertion to make the build green:
those assertions are what catch a tool that exists but is unreachable.

Also assert the new names are reachable: every catalogued tool must be in an execution
path, and every tool in a dispatcher must be in the catalog. A tool missing from either
side is a dead surface that looks configured.

**A negative control is what makes an authorization test evidence.** A test asserting
`!key.has_scope(write_scope)` passes if the scope is unregistered, if the key is malformed,
or if the assertion is vacuous. Prove it bites: temporarily delete the guard (the
`WRITE_SCOPES` entry, the `if` branch), run the single test, confirm it **fails with the
intended message**, then restore and re-read `git status` before hashing the candidate.
Record the failing assertion text in the evidence — "removing the guard fails
test_x with `a legacy read key must not create, edit or delete …`" is a claim a reader can
check, while "tests pass" is not.

## Allowlist metadata is data-boundary enforcement

Filtering visible records is not sufficient isolation. Treat upstream aggregate metadata—`total`, `total_pages`, `current_page`, counts, summaries, and page labels—as part of the protected response. If an explicit server allowlist removes records, upstream totals can disclose denied inventory even when the `data` array is filtered. In explicit allowlist mode, omit upstream aggregates or derive them solely from visible records. Preserve upstream pagination/total behavior only for the documented unset/`*` compatibility path, and add a synthetic regression with misleading upstream totals plus denied records.

## MCP contract repairs: transport, catalog, and admin scopes

For an MCP defect involving attachments, a removed tool, or a scoped admin surface, trace and gate the whole contract rather than patching the handler in isolation:

1. **Attachment transport:** inspect the public HTTP body limit, decoded individual/aggregate limits, schema, dispatcher arm, and upstream REST client together. JSON metadata cannot preserve file bytes; use the upstream multipart contract (`payload_json` plus indexed `files[N]` parts), bound both request and decoded sizes, and add a fixture larger than the former boundary.
2. **Catalog repair:** keep the captured upstream catalog as the baseline, derive local repaired entries explicitly, and remove a dead alias from catalog output, generated wire output, and execution reachability together. Update count/parity tests with the reason; assert that every visible tool has an execution path and every execution arm is catalogued.
3. **Admin surface review:** for every named admin tool, verify the schema, description, dispatcher arm, allowlist, and mintable `KNOWN_SCOPES` entry. Add a regression over the exact reviewed set that rejects duplicates and broad/unknown scopes; a catalog-only check misses an unreachable or over-privileged tool.
4. **Candidate evidence:** commit the exact candidate, record changed paths and deterministic results in the changelog/status document, and label live verification separately. A protected credential or deployment gate is a blocker, not permission to weaken auth or claim production behavior.

**Do not raise only one size limit.** The HTTP parser, decoded attachment validator, and upstream multipart request each impose different ceilings; changing one leaves the next boundary as a silent drop or a misleading 413. **Do not claim an attachment fix from compilation alone.** The candidate must prove the multipart shape locally and, after separately authorized deployment, create and read back an attachment through the real MCP edge.

## Operating contract

1. Trace the complete path before changing it: upstream/live source → native client or fallback → service adapter → MCP schema/serializer → consuming bot response.
2. Separate upstream incompleteness from adapter truncation. A server may return a partial sample; an adapter must not silently introduce a smaller hard cap and then imply the result is complete.
3. Preserve the response contract unless the requirement explicitly changes it. Prefer removing an unjustified filter/cap over adding a new field or refactoring the handler.
4. Keep candidate work separate from activation. A verified source edit does not authorize service restart, deployment, external messaging, database mutation, or credential access.
5. Treat worker/verifier summaries as evidence pointers, not truth. Read back the exact candidate, rerun deterministic checks, and confirm runtime state independently.
6. For an additive Vonix MCP surface, update the changelog, the relevant contract/admin
   documentation, and a status note that labels source-candidate versus deployed state;
   documentation must not claim live availability until the exact artifact is read back.

## Three counts of the same thing: name the lane before reconciling

A stakeholder reports that one count disagrees with another for what sounds like the same
object — "the KB has over 6,000 pages" against "the table has 3,852 rows". Before hunting
for lost data, establish that the two numbers are even about the same thing. On this stack
they usually are not, and the expensive mistake is restoring "missing" rows that were never
supposed to be in that lane.

- **Enumerate every lane that can produce a count, and label each one.** The authoring tree
  on disk, the deployed loader's own boot line, the database table, and a UI panel that
  counts one while labelling it as the other are up to four different numbers. A bot that
  loads a directory tree and a table that feeds a different tool are **two surfaces**, not
  one store with a gap.
- **The loader's startup line is the authoritative "what is being served" figure.**
  `local corpus loaded pages=N` (repeated on every restart) is a readback of the running
  artifact; a directory walk is a readback of the tree. A tree walk also counts
  scaffolding — `README.md`, `SCHEMA.md`, `index.md`, `log.md`, `_meta/` — so it is a
  **file** count and must never be reported as an article count.
- **A "cap was raised to N" claim is about the loader's ceiling, not the table.** Read the
  constant, confirm the deployed binary enforces it, and check the load is nowhere near it
  before repeating either number as evidence of truncation.
- **Prove completeness by exact id-level set difference, never by totals.** Derive each
  source file's id (frontmatter `slug`, then `id`, else the filename stem), diff it against
  the deployed rows, and report `present` / `missing` / `db-only` **per subtree**. Totals
  can look plausible while whole subtrees are absent from one lane.
- **A subtree absent by design is not a gap.** Report it as "this lane never loaded it, and
  here is the count", not as "data was dropped". Say which lane the missing files still
  serve, or the reader concludes the bot is answering blind.
- **Two KPIs fed from two different sources will read as a contradiction** even when both
  are internally correct. A file count labelled "articles" sitting beside a row count
  labelled "approved articles" is a **labelling** defect; the fix is a relabel, and saying
  so prevents a pointless data migration.
- **A partial-load lane is worth naming without "fixing".** When the deployed lane is
  complete and a secondary table was only ever populated for some subtrees, the honest
  report is the split, plus the product question, not a restore.

## Candidate branches: cut from the remote, splice only your hunks

A long-running local checkout is usually **behind `origin/master` and already dirty with
another session's work**. Building a feature there and committing the touched files ships
unrelated edits under your feature's name, and calibrates every count against a stale base.

- **Check the base before writing an assertion about it.** `git rev-list --count HEAD..origin/master`
  and `git status --short` first. A catalog count you derive from a stale local `master` is
  confidently wrong: the remote may already have gained tools *and* a generated-contract
  extension, so the correct assertion is `N + GENERATED_CONTRACT_COUNT`, not the bare `N`.
- **Cut the candidate in a separate worktree from `origin/master`** (`git worktree add <dir>
  -b <branch> origin/master`) and leave the dirty tree alone. Never `git add -A` there; stage
  named paths and read `git show --stat` for the staged set before committing, because a
  scratch file left in the tree (a PR body, a probe script) rides along otherwise.
- **A shell `cd` does not survive into the next tool call.** In a repo with several
  worktrees, pass an absolute workdir or re-`cd`, and print `pwd` plus
  `git rev-parse --abbrev-ref HEAD` before any `checkout`, `revert`, `rm` or `commit`.
  Measured: a restore-stage `git checkout` aimed at one worktree landed in another and
  reverted three files of an unrelated branch; recovering them from HEAD then dropped a
  module declaration that had to be re-added before that branch compiled again.
- **Splice your hunks rather than staging whole files.** Derive the feature-only file by
  taking pristine `origin/master` and inserting your blocks at stable anchors, then **assert
  the diff against pristine contains exactly the hunks you expect** (e.g. "2 hunks: the mod
  line and the feature block"). That assertion is what proves no foreign change rode along.
- **Two branches that both insert into the same function cannot be rebased by hand.**
  Resolving interleaved conflict markers in a catalog/dispatch region produces plausible-
  looking garbage. Extract each addition from its original commit and re-insert it at an
  anchor (`    ];\n    tools.extend(`, the unknown-tool fallback, a helper-function boundary),
  then re-derive the counts. Also re-extract the **helper functions** the inserted arms call;
  they live outside the region you first grabbed and the arms will not compile without them.
- **Insert new hand-written tools BEFORE any generated `extend`, and widen the scope slice to
  match.** A `&scopes[..N]` assertion and a `base_count` slice both encode "the hand-written
  prefix"; tools appended after the generated contract fall outside both.
- **Restore build-generated files before asserting a clean tree.** `asset-versions.json` /
  `.rs` and embedded version modules are rewritten by every build; `git checkout --` them so
  the candidate contains only authored changes.
- **Verify from a clean clone of the exact pushed commit**, not from the worktree you built
  in. Polling your own tree proves the tree; the clone proves the artifact a reviewer merges.
- **Never report a test result from a run that fired mid-conflict.** Resolve markers, compile,
  then report. A background test that captured the file while markers were still in it
  reports a syntax error that has nothing to do with the code you are about to ship.

## Before calling an answer fabricated, search the evidence it could have used

A bot's wrong-looking answer is a claim about the *generator*, and it is the easiest claim
in this skill to get wrong. Measured: a support bot answered a server-RAM question with a
specific figure and an empty tool list; that was reported to the owner as a fabrication —
then the figure turned out to be stated verbatim in a corpus page the bot had prefetched.
The report was wrong, and it was already in front of the owner before the grep found it.

- **Grep the bot's own evidence source for the value before you call it invented.** The
  corpus tree, the cached snapshot, the page excerpt. If the exact string (or its
  unit-bearing form) is there, the answer is **sourced**, and the real finding is about
  labelling or provenance — not truth. This costs one grep and prevents a retraction.
- **An empty tool list is not proof of fabrication.** A prefetched corpus read, a warm
  cache, or an injected evidence block all answer without appearing in `tools`. Treat the
  tool list as partial evidence of *where* an answer came from, never as proof it came
  from nowhere.
- **A test question for "does it guess?" must be verified unanswerable first.** Otherwise
  you measure nothing and then report either a pass or a failure that means neither.
  Confirm the value has no home in the corpus or live data *before* asking, and prefer a
  question that is structurally unavailable (hardware, allocation, internals, panel/node
  detail) over one the corpus merely happens to omit on this particular page.
- **Distinguish "I cannot confirm that" from "that is wrong".** A decline is only a defect
  if the fact was obtainable from a source the bot is allowed to use. Check whether the
  source exists before writing the decline up as a bug.

## Splicing tooling: verify the edit landed, and never rm a directory you did not create

Scripted edits (python here-docs, `patch`, line-oriented shell editors) fail *silently
plausible*: they either
match nothing and change nothing, or they match the wrong thing and produce code that looks
fine. Both were hit in one session.

- **Assert the substitution count before writing.** `assert s.count(old) == 1` before
  `s.replace(old, new, 1)`; a zero-count replace is a no-op that reports success and leaves
  you testing the old code. Then re-read the anchor after the write with `search_files`.
- **A patch that touches a string literal must be re-read, not trusted.** A `patch` whose
  `old_string` ended mid-line of a `\`-continued Rust string glued two source lines into one
  and broke compilation; the diff *looked* like a one-line change. Any edit near a continued
  literal or a multi-line macro needs a compile (or `node --check` / `python -m py_compile`)
  immediately after — not at the end of the batch.
- **Never delete a directory inside a repository you did not create.** Removing a scratch
  `examples/` dir deleted the repo's own tracked `examples/wikibench.rs`; `git status` caught
  it as a `D` entry and `git checkout --` restored it. Delete **only the exact paths you
  added**, and check `git status --short` right after any deletion inside a worktree.
- **Restore before continuing.** A build that failed while a source file was missing reports
  an error unrelated to your change; fix the tree first, then interpret the build.

## Two failure shapes that both read as "no data"

A wrong answer that looks like a correct negative is the expensive class of bug here,
because nothing errors, nothing logs, and the surface renders confidently. Check for
these before concluding the underlying data is thin.

**An error converted to an empty result is indistinguishable from a genuine empty.**
`.unwrap_or_default()` on a query, `catch { return [] }`, `.ok().flatten()` on a
single-row fetch — each turns a type error, a bad cast, or a dead connection into a
plausible `0 rows`. The page then says "nobody was online" / "not enough history" and
the operator goes looking for a broken chart. Replace every swallow with a log line
plus an empty result, and say in the response which case occurred. Measured twice in
one service: a `$1::timestamptz` cast made Postgres expect a timestamptz parameter
while the driver bound a String, so the query failed and the list rendered empty while
the table held 182 rows. **A cast in the WHERE clause changes the parameter type the
driver must send** — if the column is ISO-8601 text that sorts correctly
lexicographically, compare as text and leave the cast out. When adding a cast to fix a
comparison, re-run the probe before believing the fix: the symptom moves from "wrong
rows" to "no rows" and both look like data problems.

**Removing a fallback does not fix its siblings — audit every consumer of the source.**
Making a failure honest in one handler, while a sibling keeps its own error shape, leaves
the same lie in a different field. Measured: two consumers of one registry both fell back
to a drifted table. The change deleted the fallback and made consumer A return
`live server data is unavailable right now`. Consumer B's shape was
`if let Ok(targets) = … { refresh }` followed by an unconditional `snapshot.read()`, so its
error was **silently dropped** and it returned
`{"servers": [], "totals": {"servers": 0, "players_online": 0}}` — an outage presented as
an empty fleet, which a model reads as fact. Two tools describing the same outage gave two
different stories. Grep **every** call site of the fallible function; a `let … else`,
`if let Ok`, `.ok()`, `.unwrap_or_default()`, or `match { _ => }` wrapping it is an orphaned
swallow. Each consumer needs its own explicit "unavailable, not empty" payload, and a test
that drives an unreachable source and requires a failure-shaped result from **all** of them,
not just the one you edited. A cache-backed consumer needs the empty-before-first-refresh
case treated as unknown as well, or a cold start reads as zero players on a healthy fleet.

**A count and its list must be computed over the same grouping.** Pagination built on
`COUNT(DISTINCT col)` while the list `GROUP BY (col, other)` understates the total, so
the pager stops before the end and the last pages are unreachable — silently, because
the page just does not render rows nobody asked for twice. Measured: total said 166
while the pages held 175. Count with the identical `GROUP BY` the list uses, wrapped
as `SELECT COUNT(*) FROM ( … ) t`.

## Pagination contract

When a surface pages, all four of these are correctness requirements, not polish:

- **`ORDER BY` with no tiebreaker is not a stable page order.** Rows sharing the sort
  key reorder between requests, so one row appears on two pages and another on none.
  Append a unique column as the final key (`ORDER BY minutes DESC, username ASC`).
- **Clamp server-side, and echo the clamp back.** `limit.clamp(1, 500)`, `offset.max(0)`,
  and return `total`, `limit`, `offset` in the payload so the client can render
  "51–100 of 441" instead of guessing.
- **A fixed `LIMIT` with no `total` is a hidden truncation.** The reader sees a complete
  list that is not complete; on a 30-day window that was 241 of 441 players absent.
- **Verify by walking every page and counting.** Fetch each page, assert the walked row
  count equals `total` and that no `(identity)` tuple repeats. This catches both the
  grouping mismatch and the missing tiebreaker in one probe, and it is the only check
  that does.

## Scope granularity is the authorization boundary

A correct `has_scope` check over a coarse scope vocabulary is not access control. Two
blanket scopes (`mcp.read`, `mcp.invoke`) mean every key that can read the server fleet
can also read the admin audit log, because both are "reads" — so a support bot's key
carries staff-tooling access, and leaking that key leaks it.

- **One scope per tool family**, named for what it exposes: `mcp.servers.read`,
  `mcp.presence.read`, `mcp.audit.read`. A support bot then holds exactly two of three.
- **Keep the old umbrella grants working when splitting.** After the split, make
  `mcp.read` cover every `*.read` scope and `mcp.invoke` every non-`.read` one. Splitting
  without this **silently revokes every key minted before the change**, which the caller
  experiences as the server breaking rather than their key narrowing. Test both
  directions: umbrella grants its family, and a `.read` umbrella does NOT grant an invoke.
- **Every tool's declared scope must be one an operator can actually mint.** A tool
  gated on a scope absent from `KNOWN_SCOPES` is unreachable by any key — a dead tool
  that looks configured. Assert `tools()` ⊆ `KNOWN_SCOPES` in a test.
- **Prove the boundary over HTTP with two purpose-minted keys**, not by reading the
  handler: mint support-scoped and staff-scoped keys, then require `200` on the tool
  each should reach and `403 insufficient_scope` naming the required scope on the tool
  it should not. Revoke both afterwards. A test that only mutates `Vec<String>` proves
  `has_scope` works, not that the endpoint applies it.
- **Adding the first WRITE scope to a read-only vocabulary is a privilege escalation,
  not a new feature.** An umbrella implemented as "any non-`.read` `mcp.*` scope" is
  harmless only while every such scope *is* a read. The moment `mcp.servers.power`
  exists, every key ever minted with `mcp.invoke` silently gains the ability to kill a
  live server — no re-issue, no notification. Exclude the write scopes from the
  umbrella by name and prove it with a test that fails when the guard is removed. When
  you add a scope, audit what each existing umbrella arm now covers, not just what the
  new scope unlocks.
- **Make permissions editable in place instead of rotate-and-recreate.** Narrowing a
  key by revoking it and minting a replacement hands the operator a new secret to
  redistribute and leaves the old key live until someone remembers to revoke it. Expose
  `PATCH` that rewrites the scope set while the secret is unchanged, so a configured
  client keeps working under the new grant. Two guards: a **revoked** key must refuse
  the edit (revocation is intent to cut access; a scope write must not revive it), and
  an empty set must be refused (a key that can call nothing is only ever a 403). Audit
  **both** sets as `from=[...] to=[...]` — "who widened this and from what" cannot be
  answered by the new scopes alone.

## Same table name, two databases, different contents

`discord_audit`, `discord_members`, and similar tables exist in **both**
`venary_prod` (the webapp corpus database) and `vonix_bot` (the bot's own database).
They are different tables that share a name, and a query that works reports zero rows
because it is reading the wrong one.

- **A query returning 0 rows on a table you can see two copies of is a database
  question, not a data question.** Enumerate which database each connection string
  points at before concluding nothing is recorded.
- **The corpus lane and the community lane need separate connections.** Answering
  "what is this item" reads `venary_prod`; answering "how many joined yesterday" reads
  `vonix_bot`. Carry both as distinct, independently-optional connection settings so an
  absent community connection reports "community analytics not configured" rather than
  masquerading as an empty result.
- **The two copies DRIFT, so a migration must not copy wholesale from the deprecated
  one.** Mirrored bot tables had diverged in the direction that matters: the deprecated
  database held 467 tickets and 236,741 player-minutes against 471 and 250,413 in the
  live one. Copying "to consolidate" would have moved production data backwards and
  silently deleted a day of history. Diff row counts per table before any migration and
  copy only what is **missing** from the destination, never what merely exists in the
  source. Take a full dump first, and verify the copy by hashing the whole contents
  (`md5(string_agg(...))` over an ordered projection) rather than trusting `COPY n`.
- **A table can exist in only one of the two databases.** Before writing code that
  reads it through the *other* connection, confirm the relation exists there; a handler
  that queries a table its connection cannot see returns a registry error that reads
  like "your data is missing" rather than "wrong database".

## Placeholder rows are counts, not entities

A sampler that cannot see real identities will write a stand-in. The moment that
stand-in lands in a **name column** it becomes a fake entity that every downstream
consumer treats as real.

Measured: a presence sampler wrote the literal `Anonymous Player` for every player on
a server that masks its list. The player list orders by `minutes DESC`, masked rows
accumulate the most minutes because a hiding server is usually busy, so the fleet's
**number-one player was a placeholder with 29,005 rows** while 91 real names sat
below it. The payload was complete the whole time; the top of it was junk. It also
inflated `unique_players` by one and collapsed every masked player into one identity,
breaking per-player lookup.

- **Exclude the placeholder from name lists by a shared filter expression**
  (`lower(btrim(username)) <> lower($n)`), and use the *same* expression in the count,
  or the pager advertises rows the query will never return.
- **Report the remainder separately, named for its real unit.** A masked count is
  player-MINUTES, not players: one unnamed player online for an hour is 60, and the
  sampler cannot tell one masked player from three because that is what masking
  hides. Calling the field `masked_players` invites a client to add 1,152 people to a
  roster of 90.
- **A placeholder must never win a sort, and never be the thing a UI shows first.**
  If it can sort to the top of the most-prominent list, the feature reads as broken
  even though the data is fine.

## Credentials: prove code-versus-data before asking for a re-key

When a stored credential will not open, the expensive mistake is asking the operator
to re-enter it — that "fixes" a decrypt bug by accident and hides it forever. Settle
which side is broken with three checks, in this order:

1. **Cross-check with an independent implementation.** Decrypt the same stored value
   with the reference implementation (Python `cryptography`, the original Node
   service) under the same key material. If it fails there too, the data is bad and
   the language is irrelevant.
2. **Round-trip a known-good value through your own decrypt.** Seal a plaintext you
   control with the real key-derivation, then open it. A pass proves the decrypt is
   correct rather than merely non-crashing.
3. **Tamper test.** Flip one ciphertext byte and require an error. Without it, a
   "successful" round-trip may come from accepting anything.

Only after all three agree is "re-enter the credential" honest. Then check whether a
**write path exists at all**: a store that can only be read means a lost credential is
permanently unrecoverable, and hand-editing the database is the only remaining option.
If none exists, build it — validate the candidate secret against the live upstream
*first* so a typo cannot replace a working credential with a broken one, store it in
the same envelope format the other readers expect so two writers do not drift, return
a short fingerprint rather than the secret, and audit the write. Never log, echo, or
put the secret in an error string; a `Debug` impl on credential-bearing types must
print a redaction marker.

A caller-facing error must distinguish "no credential" from "credential unreadable"
from "upstream refused it" — each needs a different operator action, and collapsing
them sends someone hunting for the wrong problem.

## Resolve by the identifier the caller actually has

A lookup that only matches the canonical key answers "not found" for records that are
plainly present, and the caller believes the record is missing.

Measured: a control tool matched registry name, row UUID and upstream id, so a request
for `httyd` returned "no server matches 'httyd'" — for a row whose address was
`httyd.vonix.network`. The operator's own vocabulary came from the address, and the
resolver had no way to derive it. The bug report written about it concluded the
record lacked its upstream link and asked for a field to be set; the field was already
set, and the suggested value matched nothing anywhere. **A confident bug report can
misdiagnose the layer — verify the claim against live state before applying the
suggested fix, especially when the fix overwrites working data.**

- **Accept every identifier shape the callers have**: canonical name (exact, then
  case-insensitive), internal id, upstream id, hostname, `host:port`, and the
  hostname's first label derived from stored data (`split_part(address, '.', 1)`).
  Deriving beats an alias column nobody maintains.
- **Order the match so the canonical name wins ties**, then fall through
  deterministically.
- **A miss must list what does exist, and separate "no such record" from "record
exists but is not linked".** Those need different actions from the operator, and
  reporting the second as the first sends them hunting for a typo in a correct name.
  Naming the missing field in the message is what makes it actionable.

## A spec's limits are a hypothesis, not a contract

When a task names concrete bounds for a new tool — "max depth 6, max 5,000 entries, a
sane per-call timeout" — those numbers were written without measuring the data. A cap
that is too tight does not fail; it returns a confident, complete-looking answer that
is wrong, which is the same failure class as this whole skill.

**Measure the real cardinality before adopting a cap, and report the cap you actually
shipped with the measurement that justified it.** Observed: a supplied 5,000-entry cap
stopped a directory walk at 8.7 GB against a true 21 GB on a tree holding ~41,700
entries across 1,446 directories — the tool could not answer the question it existed to
answer while returning `isError: false`. Replacing the number required no argument,
only the measurement.

Two corollaries:

- **A truncation flag alone is not an honest answer.** `truncated: true` says the answer
  is wrong without saying by how much. Publish the shortfall as a number against the
  upstream's own figure (`unaccounted_bytes = upstream_total − walked`), plus a count of
  the units not visited, so the reader can judge the result instead of trusting it.
- **An unreadable upstream total must render as `null`, never `0`.** Returning zero
  converts "we could not check" into the positive claim "there is nothing to report",
  and no consumer can tell the difference. Assert this with a test that fails a `0`.

When a measurement contradicts the spec, ship the measured value and state the
deviation plus its evidence in the report; do not silently satisfy the letter of a
cap that makes the tool useless.

## A toggle that writes to a row the request path stopped reading

A safety setting that the API reports as applied, while the request path reads a
different row, is the worst shape in this family: nothing errors, the console shows
the new value, and only the *effect* is stale. Measured: a hosted service migrated
from one connection row to a multi-bot table (`mcp_connections` → `mcp_bots`), the
UI's write handler kept `UPDATE … mcp_connections SET dry_run=…`, and every
authenticated call resolved its tenant from `mcp_bots` — so destructive tools kept
refusing `DRY_RUN_PREVIEW` no matter how many times the owner turned dry-run off.

- **A settings write must target the same row the request path reads.** Grep for
  the read: `authenticate`/`resolve`-style functions that build the per-request
  context, and make the setter update *that* table. Where a legacy row must stay for
  backward compatibility, write both and say so in the comment.
- **Test it through the request path, not the setter.** Assert on what the
  authenticated context contains after the write — not on a `SELECT` of the row the
  setter touched. A test that reads back its own write passes while the effect is
  dead.

```rust
s.set_controls(user, Some("allow"), Some(false), None)?;
// Read through the same resolver a live call uses, or the assertion proves nothing.
let tenant = s.authenticate(&mint_key(user)?)?;
assert!(!tenant.dry_run);
```

- **Do not diagnose this as "the service needs a restart".** Per-tenant settings are
  meant to be live; a restart that appears to fix it usually means the value was
  cached at boot, which is a second defect. Fix the read/write mismatch.
- **A mutation-triggered schema migration must cover every table the feature moved
  to.** The same class appears when a column is added to the new table only: the
  column exists, the UI reads `true`, and the default is the safe value, so the
  surface silently ignores the setting rather than erroring.

## One account system: the tenant id is the app's account id

A sidecar UI over the app's data is a **view** of the app, not a second product. Before
adding any account surface, grep how the app already identifies a tenant. On this stack
the site sends `x-vonix-user: <account.id>` over loopback behind `MCP_PROXY_SECRET`, and
the console uses that same string as `user_id`.

- **Never mint a parallel identity.** A register/login that creates its own `ten_<hex>`
  workspace and its own dashboard credential gives one person two workspaces: separate
  keys, bots, panels and audit, and the two surfaces stop agreeing about one account.
  The tenant id must be the app's account id.
- **"Login should be via our normal auth" means the session the app already issues.**
  Do not answer it with an OIDC authorization-code flow. A first-party sidecar adding a
  second code exchange is a new auth path, not a reuse.
- **Read-only resolution:** open the app's DB with `SQLITE_OPEN_READ_ONLY`, apply the
  app's own validity predicate (`expires_ts > now`), and never write `last_seen_ts` or
  expiry. Own only the account-id to tenant mapping; the app owns the session.
- **A cookie with `Path=/` is still host-only.** It crosses to `sub.host` only with
  `Domain=.<registrable domain>` set at issue time, and browsers reject that attribute on
  loopback, IP literals and single-label hosts, so add it conditionally. Adding it widens
  the cookie to every subdomain, which can now read and overwrite the session; say so.
- **A browser can send the same cookie name twice, and taking the first one is a bug.**
  After the widening, a jar that still holds the pre-change host-only cookie sends both:
  one `Cookie` header, two `vonix_session=` pairs, in an order you do not control. A
  resolver that returns the first match reads the stale value and answers `401` while
  the visitor is genuinely signed in, which looks exactly like "the fix did not work".
  Collect every value, try them in order, return the first that resolves; a header of
  only unknown or expired values must still be `401`. Assert both orderings, because the
  browser, not the service, chooses the order.
- **Prove service acceptance and browser propagation separately.** Seeding a session row
  and sending the cookie by hand proves the service accepts a site session. It does not
  prove an already-signed-in browser sends one: cookies stored before the `Domain` change
  are host-only, so existing users need one re-login while their row stays valid.
- **Removing the routes is not removing the code.** Retired token-minting helpers and their
  tables still compile into the binary. Grep the deployed artifact for the old credential
  prefix and report it, and list dropping the tables as a separate destructive step.
- **Verify identity equality, not just `200`.** The same cookie against the app's own
  identity endpoint and against the dashboard's status must name the same account id; a
  forged user header with no cookie must be `401`; the retired register/login routes must be
  `404` rather than merely unused.

Service map, cookie attributes, the seed-a-session two-host probe and the site OIDC
provider's failure modes: `references/vonix-account-surfaces.md`.

## Standard workflow

### Rejected-candidate successor repair

When an independent verifier rejects a candidate for a concrete response-integrity or metadata-disclosure defect, preserve the rejected candidate as an immutable, byte-hashed base and repair only the named defect in a new disjoint successor directory. Reproduce the defect offline first with synthetic allowed and denied records plus misleading upstream metadata; add a regression that fails before the fix. After filtering, never expose upstream totals or pagination values that describe denied records: omit them or derive safe metadata only from visible records. Explicitly test that wildcard/unset allowlisting preserves the prior contract. Rerun the entire predecessor guard suite—not just the new regression—then syntax compilation, structural/tool inventory, diff/whitespace checks, and exact artifact hashing. Record changed paths, commands/results, preserved guards, and unresolved blockers in a candidate-bound report. Report candidate completion only; independent verification and acceptance remain separate.

### 1. Classify the mismatch

Capture the observed tuple:

- reported count;
- returned list length;
- upstream/native response list length;
- adapter transformations (map, filter, sort, slice, pagination, dedupe);
- whether the upstream protocol itself labels a sample as partial.

A repeated boundary value such as exactly 12, 50, or 100 is a strong signal of an adapter cap. Search for that boundary in the handler and its immediate dependencies before investigating Discord rendering, LLM behavior, or the upstream server.

### 2. Locate source of truth and boundaries

When the public endpoint is fronted by a CDN or proxy, establish the application baseline
through the service's direct loopback path over the existing operator connection first;
then test the public edge separately with a purpose-minted key. An edge HTML/403 response
is not a JSON-RPC tool inventory, and a loopback `401` proves only that the application
received the request. Never weaken authentication or inspect a real secret just to obtain
a count.

For Minecraft player data in the Vonix stack:

- MCP handler: `/var/www/VenaryService/server/modules/velt-mcp/tools/mc-servers.js`;
- pinger: `/var/www/VenaryService/server/services/minecraft/pinger.js`;
- handler entry: `vonix_mc_players()`;
- live roster input: `ping.players.list`;
- public response shape: `{ players: { online, max, sample } }`.

The exact reproduction and command block lives in `references/minecraft-player-roster.md`. For cross-endpoint Minecraft count mismatches, use `references/minecraft-player-count-analytics.md`.

### Authoritative telemetry versus partial identity rosters

Treat server-reported online totals and identity samples as separate contracts. `uptime_history.players_online` is the count source for history graphs; `mc_player_minutes` and SLP/API `players.list` are partial identity samples and must not be aggregated as the network player total. Trace the admin aggregate and public per-server endpoints independently—one can be correct while the other reads the wrong table.

For a matched UTC window, collapse duplicate uptime observations by `(server_id, minute)` using the maximum online value, then sum servers by minute. Compare that series with a distinct roster count using scalar-only output. A repeated positive gap proves undercounting; a reported total larger than the returned list proves partial roster data, not a bad server count. Also inspect the sampler for single-failure writes: retry an offline result three times after the initial ping and guard scheduled cycles against overlap, otherwise transient failures can draw false zeroes.

When a candidate changes this path, preserve UUIDs when names are absent through pinger, persistence, MCP, and UI layers, and label the visible list partial whenever its length is below the reported total. Keep candidate acceptance, exact-file independent review, and production activation as separate gates.

### 3. Make the smallest reversible candidate

For an unjustified second cap, retain the existing name normalization and null filtering, but remove only the hard cap. Do not “fix” a partial upstream sample by fabricating names or by changing the online count. Keep a timestamped backup outside the source tree and record the candidate file hash.

If the response could become too large, design an explicit pagination or summary contract as a separate change. Do not replace a hidden cap with another undocumented cap.

### 4. Run deterministic gates

At minimum:

- `node --check <changed-handler>`;
- `git diff --check` or an equivalent backup-to-candidate whitespace check;
- a focused in-memory harness that stubs the upstream client and loads the actual handler;
- a fixture with more entries than the former boundary, asserting returned count, order, filtering, and reported online count;
- a negative fixture with null/malformed names, asserting existing filtering remains intact;
- scope review proving no unrelated files or runtime effects changed.

Do not call an offline fixture live evidence. Label it as a candidate behavior gate.

### 5. Verify activation separately

If restart/deployment is not authorized, prove that the running service was not activated by checking service state and process identity before/after verification. If activation is authorized later, rerun syntax and focused gates at the exact candidate, restart through the normal service procedure, then query the real endpoint and verify the live response. Never infer activation from source presence.

#### A hash-only secret store cannot be authenticated as the real consumer

API keys stored as SHA-256 hashes mean the consumer's secret is unrecoverable — which is
correct, and which also means **you cannot verify the deployed endpoint by "using the
bot's key"**. Do not conclude verification is impossible; mint a temporary key into the
**live** store, exercise the endpoint, then remove it.

- **Insert with the live service's own hashing and scope serialization.** Match exactly
  what the service does (`sha256_hex`, hex-encoded; scopes as a sorted JSON array), or the
  insert succeeds and authentication silently fails.
- **Use a normal connection, not `mode=ro`.** The service holds WAL; a read-only URI
  handle cannot write the row. A `no such column` error on this path usually means you
  guessed the schema — read `PRAGMA table_info` first (`revoked_ts` here, not `revoked`).
- **Grant only the scope the tools under test need** (`mcp.servers.read`), so the
  temporary key can reach them and nothing else.
- **DELETE the row afterwards — do not revoke it.** A revoked row is a leftover that the
  next auditor has to reason about; deleting restores the table to exactly its prior
  contents. Then read the table back and show `count` matching the original, naming the
  surviving rows, so "I cleaned up" is evidence rather than intent.
- **Verify through the real public edge, not only loopback.** A loopback `tools/list`
  proves the process; `POST https://<public>/api/mcp` proves the route, the proxy, and the
  CDN path a consumer actually uses. Establish the unauthenticated baseline too (`401`
  before and after) so the auth surface is shown unchanged.
- **Re-probe the negative case on the live build.** A traversal/scope rejection that
  passes in unit tests but was never exercised against the deployed binary is unverified
  on the artifact that shipped.

When a full-population query cannot complete inside one request, verify the **scoped**
path instead of reporting the endpoint broken: per-subtree calls to a narrowed scope
parameter reconciled to a fraction of a percent against the upstream's own total, while
the single whole-root call could not. Report that as the working path and name the
limitation of the unscopeable one.

### 6. Probe a candidate service without producing effects

To exercise a new tool against real live data before any deploy, run the candidate binary as a **second instance** beside production — different port, copied stores, production untouched. Every element below is load-bearing:

- **Copy the SQLite stores with the backup API, not `cp`.** `sqlite3.connect("file:<live>?mode=ro", uri=True).backup(target)` yields a consistent snapshot while the service is writing; a file copy can capture a torn WAL. Nothing in the live directory is opened for write.
- **Mint a probe key by inserting its SHA-256, not by reading a real secret.** `sha256_hex(secret)` into the copied `api_keys` table with only the scopes under test lets you call the endpoint without touching, printing, or invalidating any live credential.
- **A copy of the service still has the service's startup side effects.** This is the trap that actually bites: booting the second instance fired the app's built-in "republish the Discord server list on startup" hook and **edited a live Discord message** before the probe was even queried. Before booting a copy, read `main()` for spawns issued outside the request path — startup republishes, samplers, sweeper tasks, outbound webhooks — and mask what they reach. `unshare -m` with an empty file bind-mounted over the credentials file is enough: the hook then fails closed with `*_token_unavailable` and writes nothing. Mask only that one path so DNS and the CA bundle stay real for HTTPS calls.
- **Verify the isolation held by reading the log**, not by assuming: the masked boot must print the failure (`bot_token_unavailable`) rather than a success line naming a message id.
- **Prove read-only at the upstream, not in the source.** Snapshot the upstream's own listing (`name`, `size`, `modified_at`) before invoking the tool, invoke it, re-read, and require the tuples identical. A grep for write verbs is supporting evidence; the listing snapshot is the proof.
- **Diff the live service before and after**: `systemctl is-active`, `MainPID`, the served binary's SHA-256, and the release symlink target must be unchanged, and the probe port must be free after cleanup.

If a probe does produce an external effect, report it in the first line of the reply with what changed and why it is (or is not) idempotent. A disclosed side effect is an incident record; an undisclosed one is a lie by omission.

Concrete staging recipe — SQLite backup-API copy, probe-key minting by hash, the `unshare` mask, and the post-run diff: `references/isolated-candidate-probe.md`.

## Acceptance profile

Accept the candidate only when:

- the mismatch is explained by a source-located transformation;
- the diff is limited to the pinned handler scope;
- the former-boundary fixture now returns the full supplied upstream sample;
- null filtering and count semantics remain correct;
- syntax and focused behavior gates pass;
- no unresolved correctness or scope blocker remains;
- activation and external effects remain separately authorized.

Report `blocked` when the live source cannot be inspected safely, the upstream sample contract is unknown, or the response would need a new pagination/schema design rather than a bounded repair.

## Pitfalls

- Do not confuse the Discord `#server-list` publisher with Venix/Velt MCP live roster tools; they are adjacent paths with different contracts.
- Do not treat an exact list boundary as an LLM formatting preference until adapter code has been checked.
- **Do not trust `isError: false` as evidence the work happened** when the body carries its own failure field; a dispatcher that wraps the `Ok` arm guarantees the flag regardless of what the tool computed.
- Do not report `ok: true` beside a value you just computed as an error; derive the flag or the two fields will disagree forever.
- Do not let a guard test pin a deployment constant (a port, a version, a hostname) without asserting it against live state — a suite that pins the wrong value reports green while production drifts.
- Do not accept "empty list" as a finding until the query has been proven to succeed: log the error, or run the same SQL by hand, before reporting that the data is not there.
- Do not page a list whose count was computed by a different `GROUP BY` than the list itself uses.
- Do not claim all players are visible merely because the adapter stopped truncating; Minecraft SLP/API samples can still be partial.
- Do not restart a production service merely because a source edit passed local tests.
- Do not use a worker self-report, source presence, or service-active status alone as acceptance evidence.
- Do not let a stand-in value written by a sampler become a queryable entity; filter it from name lists and count it separately under a name that states its unit.
- **Do not verify a settings toggle by reading back the row the setter wrote.** Assert on the context the request path resolves, or the write can be correct and the effect dead.
- Do not treat "the service needs a restart" as the diagnosis for a per-tenant setting that did not take; find the row the request path actually reads.
- Do not ask an operator to re-enter a credential until an independent implementation has also failed to open it and your own decrypt has round-tripped a known-good value with a tamper test.
- Do not apply a bug report's suggested data fix before checking the live value — the report may be describing the wrong layer, and the fix may overwrite working data.
- **Do not adopt a spec's cap, depth, or timeout without walking the real data first.** A too-tight cap returns `isError: false` with a quietly wrong total; that is the same failure class as this whole skill, and only the measurement catches it.
- Do not report `truncated: true` without the shortfall as a number — a flag that says "wrong" without saying "by how much" leaves the reader unable to act.
- Do not render an unreadable upstream total as `0`; `null` and `0` are different claims and only one of them is honest.
- **Do not boot a copy of a service to test a read-only tool without masking its startup effects.** The copy carries the original's boot hook, sampler, and webhook tasks; on this stack one such hook edited a live Discord message on the first probe boot. Read `main()` for spawns outside the request path first, then verify the mask held from the log.
- Do not treat a grep for write verbs as proof a tool is read-only; snapshot the upstream's own state before and after the call and require it identical.
- Do not disclose an unintended side effect in a footnote — it belongs in the first line of the report, with what changed and whether it is idempotent.
- **Do not size a request budget against nginx's timeout when a CDN fronts the host.** The edge is the tighter hop and it answers with HTML, so the caller's JSON client reports a decode error instead of a truncated report. Check `curl -sI` for the fronting layer first, and clamp any operator override below that limit.
- Do not keep raising a request budget to make a whole-dataset call fit. When the upstream serializes per unit and the population is large, expose a scope parameter and say in the tool description that a large target may not complete in one call.
- **Do not report a hash-only secret store as making deployed verification impossible.** Mint a temporary minimum-scope key, exercise the real public endpoint, then DELETE the row (not revoke it) and read the table back to prove the original contents.
- Do not leave a revoked verification key behind as housekeeping; it becomes an unexplained row for the next auditor. Delete it and show the surviving set.
- **Do not route a database-only tool through the upstream admin plane.** It then requires a credential to edit a row, and fails closed for a reason the caller cannot act on.
- **Do not return a bare `ok: true` from a tool whose change only takes effect on a later publish.** Carry `published: false` and name the follow-up call, or the caller believes the external surface changed.
- **Do not widen or delete a catalog count/size assertion to make an additive change compile.** Those assertions catch unreachable tools; update the number and record what joined it.
- **Do not compare `rustfmt --check` output by file path when proving "no new formatting debt".** The header is `Diff in <abs path> at line N`, so checking the candidate in place and the base from a temp copy produces disjoint path strings and a path-keyed diff reports every hunk as new. Compare the diff *body* lines (`^[+-][^+-]`) as sorted sets instead: identical bodies mean the patch adds nothing, and any line only in the candidate is real. Use one formatter for both sides — `cargo fmt` and bare `rustfmt` resolve edition/config differently and disagree on the same file.
- **Do not freeze or verify a candidate worktree after running a build gate without re-checking for build-generated files.** A `build.rs` that regenerates asset hashes (or an embedded version module) rewrites tracked files on every `cargo build`, so `git status` shows a dirty tree that contains none of the candidate's edits. Restore them (`git checkout -- <paths>`) before hashing the patch or asserting a clean worktree, and never commit the regenerated drift into the candidate — it is stale relative to the committed sources and unrelated to the feature.
- **Do not call an in-process endpoint test live evidence.** Driving the real handler with purpose-minted keys proves the endpoint's auth and dispatch wiring; it does not prove the deployed binary, proxy, or CDN path carries the tool. Say which one you have.
- **Do not hide a field in one response key while serving it verbatim in another.** Returning `port: null` beside an `address` that reads `host:port` is incoherent and invites a client to call a known value unknown. A presentation flag (`hide_port`) controls whether the *public card string* appends the port; it is not a confidentiality boundary, and treating it as one is theatre unless you remove the port from every field.
- **Do not ship a derived consistency check that fires on healthy data.** Comparing a pack release (`v1.2.1`) to a wire protocol version (`1.21.1`) flagged three of six healthy servers; a warning that cries wolf on half the fleet trains the reader to ignore the field, which is worse than no warning. Only assert a mismatch when the source string *itself* declares the value unambiguously (e.g. an MC line after a loader keyword), and pin the healthy cases in a regression test.
- **Do not quote a bare hostname as a connect address without checking SRV.** A display address that omits the port is only safe because `_minecraft._tcp.<host>` resolves to the same port; verify every server's SRV target matches its registry port before telling a bot to quote the bare form.
- Do not reconcile two totals without first establishing they count the same lane. See "Three counts of the same thing" above — the fix for a reported "gap" is usually a relabel, not a restore.
- **Do not verify a deployed behaviour with a hand-written replica of the request.** A reimplementation is not the code: it omits the headers, the client library's own defaults, and any body shaping, and the upstream may answer differently as a result. Measured: a Python re-creation of a status-relay call returned `online: false` while the deployed endpoint returned `online: true` for the same host at the same moment, because the real client sends a `User-Agent` the upstream keys on. That produced a false "the fix failed" report on work that was in fact correct. Probe the real endpoint (or the exact headers/body the code emits); when a replica and the deployment disagree, suspect the replica first and say which one you actually exercised.
- **Do not report a guard as done because it is defined and unit-tested; grep its call sites.** Measured: a numeric-grounding guard shipped with ten passing tests and **zero** callers — a dead surface that made the suite greener while changing not one answer. `grep -rn '<fn>' --include=*.rs` must show a call outside the test module. A pure-function test proves the logic; only a test that drives the pipeline path proves the wiring, and the wiring is the part that was missing.
- **Do not let a guard decline in a way that restates the value it rejected.** Echoing the invented figure back ("I can't confirm 25565") puts the guess in front of the reader, which is the exact outcome the guard exists to prevent. Name the kind of fact and offer the routes that can answer it — research, staff, a ticket — without repeating the number.
- **Do not run `cargo build` and call the gates green.** `clippy -D warnings` fails on lints a plain build accepts (a collapsible `if`, a needless borrow), and the repo's CI runs clippy. Run the same command CI runs, or the first failure surfaces remotely after the merge.
- **Do not install the artifact a `cargo test` run produced.** `cargo test` builds a test
  harness in the debug profile; the previous `target/release/<bin>` is still lying there
  and is what gets copied. Measured: a fix went green, the old release binary was
  reinstalled, and the live probe still returned the original wrong result — which reads
  as "the code is wrong" and sends you debugging a service that never received the
  change. After the last edit, `cargo build --release -p <crate>`, hash that path, copy
  it, and re-read the hash on the host. Then probe behaviour: a passing test suite only
  ever proves the harness.
