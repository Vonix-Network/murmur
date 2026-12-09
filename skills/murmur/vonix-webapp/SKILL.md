---
name: vonix-webapp
description: Use for the Rust Vonix web app: deploy, wiring, CSP.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-webapp sha256:db9be8c2e480aa41; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix web app (Rust)

The Rust replacement for the Venary Node AIO. Use this for anything touching the
web app, its bot, or its public MCP service — build, deploy, wiring, and status
paths. For the Node Venary service use `venary-aio-deployment`; for the wider
host/service map use `vonix-network`.

## When to Use

Load when the task involves `/opt/vonix-webapp`, the Rust `vonix-bot`, the
`discord-mcp` service, the site's pages or `/api/*` routes, or any question about
what the new web app does or does not yet implement. Also load when an operator
reports that something they configured in the admin panel has no visible effect,
or that a public page and the admin console disagree about the same thing.

## Shape

Workspace at `~/DEV/vonix-webapp`, crate-per-surface:

| crate | binary | live |
|---|---|---|
| `api` | `api` | `/opt/vonix-webapp/current/api`, `:8123` |
| `bot` | `botd` | `/opt/vonix-bot/current/botd` |
| `discord-mcp` | `discord-mcpd` | `/opt/discord-mcp/bin/discord-mcpd`, `127.0.0.1:3920` |
| `ping` | (lib) | Minecraft SLP client used by `api` and the bot |
| `web` | (assets) | embedded with `include_str!` / `include_bytes!` |

Pages are **compile-time embedded**: a new page or stylesheet needs a filesystem
path under `crates/web/web/` *and* a route registration in `crates/api/src/main.rs`.
There is no runtime file read, so "just drop the file in" changes nothing.

Static assets are cache-busted by `page_with_versions()`, which rewrites
`href="/x.css"` and bare `"/x.js"` literals to `?v=<hash>`. Reference assets as
literal `"/file.ext"` strings — a path built by concatenation silently escapes
versioning and serves stale after deploys.

## Deploy

**No Rust toolchain on the VPS, by design** (1 GB box). Build locally, ship the
binary. Each unit has its own script and its own staging behaviour:

```bash
cargo build --release -p api --bin api
SRC_BIN=./target/release/api SKIP_TESTS=1 bash scripts/deploy-vps.sh
```

- `deploy-vps.sh` — atomic `ln -sfn` + `mv -Tf` switch into
  `/opt/vonix-webapp/releases/<stamp>`, keeps `api.rollback`, restarts the unit,
  installs the nginx vhost only when bytes differ, and refuses to ship if
  `nginx -t` fails. Pass `SKIP_TESTS=1` only after running the suite yourself — a
  bare `cargo` is not on PATH under `set -e` and would abort the deploy.
- `deploy-bot.sh` — stages the release and installs the unit but **deliberately
does not start it**. Cutover is an explicit `systemctl restart vonix-bot.service`.
Only one process may hold the Discord gateway session, or Discord invalidates the
older connection. **Do not read `venary` as active = a conflict**: `venary` is the
legacy *web* backend and legitimately runs `active`+`enabled` alongside the Rust
bot. The discriminator is whether it holds a Discord token, not whether its unit
is up:

```bash
grep -cE '^DISCORD_(BOT_)?TOKEN=' /etc/venary.env /opt/venary/.env 2>/dev/null   # 0 = not a gateway holder
systemctl show venary -p ExecStart --value                                     # node server/index.js = web only
```

Establish that before restarting `vonix-bot`; refusing to restart because "venary
is active" leaves a correctly-staged release unstarted.
- `discord-mcpd` has no script — copy the binary beside the old one as
  `discord-mcpd.rollback-<stamp>` first, then `install` and restart.

### Paired API + hosted MCP deployment

When one candidate changes both `crates/api` and `crates/discord-mcp`, build both
artifacts from the exact frozen commit in a private target directory; never reuse a
shared `target/` from another worktree:

```bash
CARGO_TARGET_DIR=/path/to/private-target \
  cargo build --release --locked \
    -p discord-mcp --bin discord-mcpd -p api --bin api
sha256sum /path/to/private-target/release/discord-mcpd \
          /path/to/private-target/release/api
```

Before writing the VPS, capture both units' active state, PID/start time, restart
count, `ExecStart`, listener owner, live hashes, API `current` target, and nginx
syntax. Stage the API into a new `/opt/vonix-webapp/releases/<stamp>/api` and stage
the MCP binary beside the live binary. Verify remote SHA-256 against the local
artifacts before either active path changes. Create separate rollback handles: a
stable API rollback symlink to the prior release and a copied MCP rollback binary.
Then atomically switch the API `current` symlink, atomically replace the MCP binary,
and restart only the units whose binaries changed.

After activation, require exact candidate hashes, changed PIDs/start timestamps,
`active` plus `NRestarts=0`, listener ownership from `ss`, journal readiness lines,
loopback routes, and public routes. A public MCP `401` proves the auth boundary and
edge routing only; it is not authenticated `tools/list` or tool behavior. If no
protected MCP credential is available, report the authenticated tool calls as
unverified rather than manufacturing a token or treating the service's tool count
as functional proof. Preserve the rollback handles until authenticated read-back or
owner-directed cleanup is complete.

**Do not use the API deploy script blindly for a paired MCP change.** It may install a
unit or nginx file outside the code candidate, while the MCP service has no script;
inspect the script's full effect scope and compare live unit/vhost hashes before
using it. Prefer a scoped manual release stage when units and nginx are unchanged.

### Deploy from the merged default branch

When a PR is merged, build from the exact post-merge `origin/master` SHA, not from
an older PR worktree or the dirty long-lived checkout:

```bash
git fetch -q origin master
MERGED_SHA=$(git rev-parse origin/master)
git worktree add --detach /tmp/vonix-deploy-merged "$MERGED_SHA"
cd /tmp/vonix-deploy-merged
export CARGO_TARGET_DIR=/tmp/cargo-target-vonix-deploy
cargo test --offline --locked -p vonix-wiki -p api -p bot
cargo build --offline --locked --release -p api --bin api -p bot --bin botd
sha256sum "$CARGO_TARGET_DIR/release/api" "$CARGO_TARGET_DIR/release/botd"
```

Record the merged SHA and both artifact hashes before any effect. **Capture the baseline on the target named by `HOST`, not on the build workstation:** over SSH read the active release symlink, live API hash, unit state/PID/start time/restart count, listener owner, real loopback route statuses, and nginx config hash/test. A local `/opt` tree or local systemd state is not production evidence when `deploy-vps.sh` targets a remote host.

Stage the bot artifact first, then deploy the API. Read `systemctl show vonix-bot.service -p
PartOf`; when it is coupled to `vonix-webapp.service`, restarting the API also
restarts the bot, so verify **both** new PIDs/start times, hashes, zero restart
counts, and the bot's database/Discord/`READY` journal markers after the API deploy
rather than issuing a second blind restart. If it is not coupled, restart the bot
once explicitly after staging. Never run the Discord gateway cutover script again
when `VENARY_DISCORD_MODE=disabled` and the Rust bot is already the authenticated,
READY holder; a second gateway session invalidates the first.

The API deploy script owns the main vhost only. A new subdomain or an existing
subdomain that must move to an internal `/wiki` mount needs its own reversible
vhost candidate: back up the active file, preserve `/wiki/...` asset and article
paths, rewrite only legacy root paths if needed, run `nginx -t`, reload, and verify
one root page, one article, one asset, and the public `/wiki/` route. Do not infer
subdomain activation from the API listener or the main-vhost deploy output.

After activation, require all of these independently: the live API and bot hashes
equal the local artifacts; both units are `active` with fresh PIDs and zero restart
loops; the bot journal shows database connection, Discord authentication, and
`READY`; direct loopback routes answer; and the public hostname serves a
candidate-specific marker. Keep old release paths and the vhost backup as rollback
handles. A newly deployed TempVoice or Discord effect that would create a real user
channel is not an automatic smoke test—report it as runtime-unexercised unless the
owner separately authorizes that mutation.

**Capture the pre-deploy baseline before shipping anything**, so "did it change"
and "roll back to what" are both answerable afterwards:

```bash
for u in vonix-webapp vonix-bot discord-mcp; do printf "%s %s\n" "$u" "$(systemctl is-active $u)"; done
sha256sum /opt/vonix-webapp/current/api /opt/vonix-bot/current/botd /opt/discord-mcp/bin/discord-mcpd
readlink -f /opt/vonix-webapp/current     # the release dir to fall back to
```

### Read the deploy script's own output honestly

Treat the script's health result as a probe, not as deployment proof. The available
health routes can change with the merged binary, so inspect the current router and
verify the returned status/body against the artifact actually deployed. A `000`
can mean connection failure or a wrong/nonexistent route; a `200` on a liveness
route proves only that the process answered. Do not fix or roll back from one
wrapper line alone.

Confirm with routes that exist, on loopback and then the public edge:

```bash
for p in / /api/servers /nyx /minecraft; do
  printf "%-14s " "$p"; curl -s -o /dev/null -w "%{http_code}\n" --max-time 12 "http://127.0.0.1:8123$p"
done
```

A startup journal line is stronger evidence than the script's exit summary —
`api listening on 0.0.0.0:8123`, `knowledge base connected (… N published articles)`,
and `READY bot=… guilds=N` all prove the process did the work rather than merely
started.

Build from an **exact pinned commit** in a scratch worktree, not from a dirty
tree. Use an isolated `CARGO_TARGET_DIR` plus explicit `--manifest-path` and
`--locked`; otherwise Cargo can reuse a target produced from a sibling worktree.
After building, prove the artifact carries the change before shipping:
**A marker check must match what `strings` can actually see.** `strings` defaults to
ASCII runs, so any marker containing a non-ASCII character — an em-dash, an emoji, a
curly quote — is **invisible** to `grep` over its output. A zero hit there is a
measurement artifact, not a missing feature, and it reads exactly like "my change
never compiled in".

Check the symbol instead, which is encoding-independent:

```bash
nm -C "$T/release/api" 2>/dev/null | grep -c player_field   # >0 = compiled in
```

Or grep the raw bytes. Never conclude a change is absent from an artifact on the
strength of an ASCII-only `strings` miss.

A shared target across worktrees means the file on disk may be a *different* build — always
re-assert the pin with `git log -1` in the build worktree and the marker check on
the artifact.

**Concurrent sessions share that target dir and will starve your build.** Other
profiles run their own cargo builds against the same path, so `cargo build` can
sit compiling for many minutes with no artifact of yours appearing, and the file
that *is* there may be theirs. When a build does not finish promptly, check
`ps aux | grep -c '[c]argo build'`; if it is contended, re-run with a private
`CARGO_TARGET_DIR` and accept the one-time full rebuild. Do not deploy an
artifact whose timestamp predates your build start.

**Stacked background builds starve each other — kill the stale ones, do not wait.**
Each retry that was backgrounded earlier is still running and competing for the
same cores, so N builds take far longer than one. Enumerate them, kill every PID
that is not your current build, and let the survivor finish:

```bash
ps aux | grep '[c]argo build' | awk '{print $2, $12, $13}'
for pid in <stale pids>; do kill -TERM "$pid"; done
ps aux | grep -c '[r]ustc'        # should fall to your build only
```

**Poll on the artifact, never on elapsed time — and never park on a blind sleep.**
`[ -f $T/release/api ]` is the answer to "is it done". Sleeping for fixed minutes
to "wait it out" wastes the owner's time, hides a dead build, and invites the next
question being "why such a long sleep". Sample state in a short loop and report
what is actually moving:

```bash
for i in $(seq 1 8); do
  [ -f "$T/release/api" ] && { echo DONE; break; }
  echo "$(date +%H:%M:%S) rlibs=$(find $T/deps -name '*.rlib' | wc -l) rustc=$(ps aux | grep -c '[r]ustc')"
  sleep 20
done
```

A rising `rlib` count is real progress; a flat one with a live process means it is
linking (the single slowest step on this workspace, often several minutes with
`rustc` idle). A flat count with **no** process means the build died — relaunch
rather than waiting.

Do not deploy an artifact whose timestamp predates your build start.

A clean isolated release build of this full workspace can take several minutes and
may emit many pre-existing warnings while linking. Do not treat a quiet heartbeat
or warning-heavy output as a failed build; wait for the artifact, then verify its
hash, mtime against every changed source path, and candidate marker before any
restart.

`.cargo-build-lock` held by another PID is the same symptom: cargo is waiting on
a lock, not working. A stale build can also leave `release/api` older than the
source you just changed — compare its mtime against `git log -1` before shipping.

**Confirm a backgrounded build actually started before waiting on it.** A detached build can die
at launch and leave no log file and no artifacts, which looks identical to "still compiling"
until you go looking. Check all three: the log exists and is non-empty, `pgrep -c rustc` is
non-zero, and the target dir is growing. If the log is absent, the job died — relaunch and
capture the output rather than assuming progress.

## The dead-config class of bug

**A setting that is stored, parsed, configurable — and read by nothing.** It looks healthy
everywhere you check except the one place that matters, the effect. Two shapes, both seen here:

* a **behaviour** setting nobody consults: `XpSettings::cooldown_ms()` and `cooldown_ready()`
  existed and were unit-tested while `award_xp()` called neither, so the configured 60-second
  cooldown was dead and every message granted XP;
* a **display** setting nobody renders: written by the API, returned by the endpoint, and
  referenced by no line of the client script.

How to check, in order:

1. Search the *symbol* with the native search tool, not a phrase: does anything call the parser,
   helper, or field outside its own module and its own test?
2. Follow the value to the effect. A setting that reaches a `struct` field and stops is not wired.
   A column that reaches a JSON payload and stops is not displayed.
3. Distinguish "written but not read" from "read but not shown" — the first is a behaviour bug,
   the second a UI bug, and they need different fixes.

When fixing one, prefer reusing the helper that already exists over writing a second
implementation beside it: a tested helper that nothing calls is usually correct already, and a
parallel implementation is how the two drift. If the helper turns out to be unusable, find out
*why* before replacing it — here the cooldown could not be consulted because `last_message_at`
is a TEXT column holding an ISO-8601 instant, and comparing that to an integer clock is
meaningless. The dead code was a symptom of an unconvertible type, not of laziness.

## Consolidating several branches into one push

When the owner asks for one release instead of N separate landings, merge into a release
branch off the integration base and resolve by **reading both sides against the merge base**
before touching anything:

```bash
git show :1:path   # base
git show :2:path   # ours
git show :3:path   # theirs
diff -u <(git show :1:path) <(git show :2:path)   # what ours actually changed
diff -u <(git show :1:path) <(git show :3:path)   # what theirs actually changed
```

That diff is what tells you whether a conflict is textual or real. Measured: a homepage
conflict looked like both sides adding markup, but ours had added two elements and theirs had
replaced the enclosing block wholesale — so the resolution was *take theirs, re-add our two
lines*, not a hand-merge of the hunk. Resolving the visible conflict without that check produces
a file that parses, keeps neither side's intent, and can duplicate an `id`.

Rules:

- **`CHANGELOG.md` conflicts on every concurrent merge** because every branch prepends under
  `## Unreleased`. Keep both sides, collapse to one `## Unreleased`, and verify no `<<<<<<<`
  survives. That file accumulates several `## Unreleased` headings over time — inserting a new
  entry must target the *first* one.
- **Never resolve generated files by hand.** Take either side's `asset-versions.{json,rs}` and
  re-run the generator; a hand-merged hash table serves stale assets.
- **After resolving, assert structural invariants the merge could break** — duplicate `id`s in
  HTML, an element one side needs that the other removed. `grep -c 'id="x"'` must be exactly 1.
- **Test the merged tree, not each branch.** The contract disagreement only exists after the
  merge, which is why the crate suites must run on the result.

## Merging to master: prove the base is not stale first

`gh pr view` reporting `MERGEABLE` says the diff applies cleanly **to its own base**. It says
nothing about what production loses. A PR opened against a feature branch can have a base that
master already contains and that is dozens of commits behind, so merging as-opened ships a tree
missing everything that landed since.

```bash
git fetch -q origin
git merge-base --is-ancestor origin/master origin/<base> && echo "base contains master" \
  || echo "base DIVERGED from master"
git rev-list --count origin/<base>..origin/master        # commits master has, base lacks
git merge-base --is-ancestor origin/master origin/<head> && echo "head has all of master"
git rev-list --count origin/<head>..origin/master        # must be 0 before merging
```

The gate is the last count: **`0` means the head already contains every master commit** and the
merge is additive. A non-zero count means retarget before merging:

```bash
gh api -X PATCH repos/<owner>/<repo>/pulls/<n> -f base=master --jq '.base.ref'
```

`gh pr edit --base` can exit noisily on GraphQL deprecation warnings **without changing the
base** — always re-read `.base.ref` from the API rather than trusting the command's exit, then
re-run the full suite on the merged result.

### Red checks are not automatically gates

On a private-plan repo the branch-protection REST endpoint returns **403**
("Upgrade to GitHub Pro…"). That 403 is the answer, not an error: **no checks are required**, so
a failing third-party reviewer (`Kilo Code Review`, `CodeRabbit`) is advisory. Establish this
rather than assuming either way — do not bypass a real gate, and do not block on a decorative
one. State in the report which checks you examined and why they did not block.

## The query-that-cannot-succeed class of bug

Sibling to the dead-config class, opposite mechanism: the setting **is** read,
the code path **does** run, and the SQL is invalid on every single call. It
survives because the failure is swallowed.

Measured twice, in the same table shape:

```sql
WHERE enabled = true   -- discord_automod_rules, discord_log_config
```

`enabled` is `INTEGER` on both tables, so Postgres rejects the comparison with
`operator does not exist: integer = boolean` on **every** call. One call site did
`.unwrap_or_default()`, the other `.ok()` — so a hard SQL error became "no rules
configured" and "no log channel set". The features were entirely dead while the
UI showed them as merely unconfigured, and nothing in the logs said otherwise.

Rules:

1. **Never assume a 0/1 column is a boolean.** This schema uses `INTEGER` for
   `enabled`, `is_embed`, `dry_run`. Read `information_schema.columns` before
   writing a comparison, and use `= 1` / `= 0`.
2. **Prove new SQL against the live schema before you trust it** — parse-and-plan
   catches what a unit test with a mock cannot. Run the real statement inside an
   explicit transaction and `ROLLBACK`:

   ```sql
   BEGIN;
   <the exact statement, with $1 substituted for a literal>
   ROLLBACK;
   ```

   `psql -v ON_ERROR_STOP=1` makes a failure loud. This is how the
   `integer = boolean` defect surfaced — the code compiled, the tests passed, and
   only execution against the real columns said no.
3. **A feature-loading path must never swallow its error.** `.unwrap_or_default()`
   and `.ok()` on a `SELECT` turn "this is broken" into "this is empty", which is
   the most plausible-looking possible failure. Log at `warn`/`error` with the
   query's purpose, then degrade — an operator needs "rules failed to load" to be
   distinguishable from "no rules configured".
4. Grep the whole tree for the pattern once found: `= true` / `= false` against any
   column name that could be an int. One instance is never the only instance.
5. Match driver integer widths to the live schema, not only to Rust's convenient
   domain type. `tokio-postgres` binds `i64` as `INT8`; it will not serialize that
   value into a PostgreSQL `INTEGER` (`int4`) parameter even though both are numeric.
   Model persisted `INTEGER` fields as `i32` at the database boundary and convert to
   a wider domain type only after reading them. A Discord/API side effect that runs
   before the insert can otherwise leave an untracked external object.

## Claim the row, or the scheduler fires twice

A tick that does `SELECT … WHERE due`, then POSTs to Discord, then `UPDATE next_run_at` will
double-send: two runners (or two tick paths over the same table) both read the row as due,
both send, both advance. The presence of a *second* scheduler over the same table makes this
likely rather than theoretical — this repo has `run_due_scheduled` in `botd` and
a `scheduled_tick` in `features.rs`, and only the first one claimed.

**Make the read the claim** — one statement, so a second reader no longer matches:

```sql
UPDATE t m SET last_run_at = $1, next_run_at = <computed>
  FROM (SELECT id FROM t
         WHERE enabled = 1 AND next_run_at <= $1
         ORDER BY next_run_at LIMIT 25
         FOR UPDATE SKIP LOCKED) due
 WHERE m.id = due.id
RETURNING m.id, m.channel_id, m.content;   -- OLD values of untouched columns
```

- `FOR UPDATE SKIP LOCKED` inside the subquery is what makes concurrent runners cooperate
  instead of blocking each other.
- Compute what SQL can compute inline (interval → timestamp). **Cron expressions have no SQL
  equivalent** — set those to `NULL` in the statement and recompute them in code afterwards,
  or the schedule silently never advances again.
- **Advance the row even when the send fails.** A loudly-skipped announcement beats a silently
  duplicated one; log the target channel at `warn` so the miss is visible.
- Validate the whole statement against the live schema in a rolled-back transaction. That is how
  `enabled = true` against an `INTEGER` column surfaced here, before it could ship.

## The config-drop class of bug

**A value that is settable in the admin panel, writable through MCP, and present
in the DB can still never reach the page.** That is the most common wiring
defect here because the chain has four hops that each silently drop unknown
fields:

```
Postgres/SQLite row → ServerRow → row_to_entry → RegistryEntry → make_card → ServerCard → JSON → client JS
```

When an operator says "I set X and it doesn't show", do not read only the client.
Trace the value hop by hop and grep each struct for the field name. Measured
shape: `hero_url` existed in the table, had an admin form field, and was writable
by MCP listing tools — but `row_to_entry` never copied it onto `RegistryEntry`, so
it could not reach a card. The client was blamed first and was innocent.

Corollary: fix the rule **server-side**, in one resolved field, rather than
adding fallbacks in JS. Server-side resolution means the field is testable
without a browser and there is exactly one place the precedence lives.

### The mirror image: written, served, and never rendered

The same report — "I set X and it didn't work" — has a second cause that looks
identical and is not a data bug at all: **the value is written correctly and the
UI simply never displays it.** Separate the three stages before touching code:

1. **Write** — hit the action, then read the row back directly. If the value is
   there, the write path is innocent; stop looking at it.
2. **Serve** — call the read endpoint the UI uses and check the payload. A field
   can be stored and still be *absent from the response*; this is common because
   the response is assembled by hand and nobody added the new columns.
3. **Render** — grep the client for the field name. Zero hits means the value has
   no display path, no matter how correct stages 1 and 2 are.

Measured shape: a close-with-reason action stored the reason perfectly and the
thread endpoint returned it — but the endpoint omitted who closed it and when, and
the dashboard script referenced none of the three fields. The operator concluded
the feature was broken; it had worked on every attempt.

Consequences worth designing for: ship the *context* fields alongside a value
(who/when next to what), and render an explicit "nothing was given" state rather
than a blank — an empty box where text is expected reads as a failure even when
the record is correct.

### A missing JSON key is three cases, not one

"The field is absent from the response" has three distinct causes, and only the
first is a wiring bug:

1. the adapter never copies it (the config-drop bug above);
2. the field exists and is `null`;
3. the field is **conditionally serialised** — `#[serde(skip_serializing_if =
   "Option::is_none")]` — so a `None` emits *no key at all*, which is byte-identical
   to case 1 in the payload.

Case 3 against an empty table looks exactly like a failed fix. Distinguish it by
round-tripping a real value through the public endpoint rather than by reading
code:

```python
orig = SELECT description, modpack_name FROM servers WHERE name = ?
assert orig == (None, None)          # refuse to touch data that is already set
UPDATE ... SET description = 'PROBE', modpack_name = 'PROBE PACK'
# read /api/servers, assert the keys now APPEAR with those values
UPDATE ... SET description = orig[0], modpack_name = orig[1]   # restore verbatim
assert db restored == orig
```

That converts "I think it is wired" into evidence, and leaves the store exactly as
found. Two corollaries: a client must treat a **key-absent** field as absent rather
than assuming `null`, and a deploy that "didn't change" a config-driven surface may
simply have no data behind the control yet — say that plainly instead of claiming
the fix failed.

## Browser routes vs server-facing routes need different credentials

When adding an API that an in-game mod/plugin calls *and* a page calls, split the
auth by caller class:

- **page-facing** → session cookie + CSRF, exactly like the rest of the site
- **server-facing** → a dedicated env-var secret (e.g. `VONIX_MC_SERVER_KEY`), and
  **refuse every caller when it is unset**

Never put a "mint a credential for an arbitrary player" endpoint behind the page
session: any signed-in user could then issue one for someone else. Fail closed on
a missing secret rather than defaulting open, and compare it with a length check
plus a folded XOR rather than an early-return `==`.

Server-facing responses should also disclose the minimum: "is this player linked",
not the account id or profile details. The game server needs a boolean, not an
identity dump.

## Moving a satellite table across a database boundary

When a table has to move because the thing it attaches to already moved (links
follow accounts, profiles follow users):

1. **Find the identity bridge and prove it 1:1 before writing anything.** The old
   `user_id` points at a foreign key in the old database; the new store has
   different ids. Look for an imported/upstream column and assert the match count
   equals the source row count with zero unmatched. If there is no bridge, stop —
   inventing ids attaches rows to the wrong owner.
2. **Ship a migration script that is dry-run by default.** Print translatable vs
   unmatched, list the unmatched rows rather than silently dropping them, and
   require an explicit `--apply`.
3. **Make it idempotent and reconciling.** Insert with `ON CONFLICT DO NOTHING`,
   then compare the destination count against the translatable count and **exit
   non-zero** if they disagree. A migration that reports "done" without a
   reconcile number is not verified.
4. **Create the tables from the app's own schema, not a hand-written DDL copy.**
   The schema is applied at boot, so the app is the authority on the shape —
   indexes included.
5. **Verify with a real row afterwards**: mint a short-lived session for an
   account that *has* a migrated link and call the live endpoint. A row count of
   15 proves the copy; one real request through the new API proves the feature.

Preserve source timestamps (`linked_at`) through the move; they are usually the
only evidence of original ownership.

**A preserve-not-recreate rule also applies to the auth store.** Duplicate one
unique rule at the database level, not only in the handler: "one link per account"
and "one account per linked identity" are both `CREATE UNIQUE INDEX`, because two
simultaneous claims pass every application-level check and only the index stops
the second insert. And consume the one-time code in the same step as the insert —
a code that survives a failed write is a code someone else can still use.

## Probe with a scratch schema, not a scratch database
The app's database user often **cannot** `CREATE DATABASE`. Creating a separate
schema (`CREATE SCHEMA probe_x` + `SET search_path`) and pointing a probe DSN at
it with `options='-c search_path=probe_x'` gives the same isolation without
needing elevated rights. Drop the schema with `CASCADE` afterwards and read the
production table's row count back to prove it was untouched.

**Strip SQL comments before splitting a schema file on `;`.** A comment-only
lead-in line above `CREATE TABLE` makes a naive split produce a block that is all
comment, so the table silently never gets created and the next statement fails
with `relation … does not exist` — which reads like a schema problem and is
extraction. Remove `--` lines first, then split, then count the statements you
extracted against the tables you expect.

## Widening a cookie's scope needs a migration, not just a new flag

Sharing one session across subdomains means adding `Domain=.vonix.network` to the
cookie. Setting it on the login response is **not enough**, and the failure it
leaves is invisible:

- Browsers holding the old **host-only** cookie are still validly signed in on
  `vonix.network`, so they are never sent to the subdomain, so the dashboard reads
  as signed out — with no error anywhere.
- Every path back to the login handler short-circuits for a signed-in visitor. On
  this site `/login` is a static page whose script redirects when `/api/auth/me`
  returns an account, so **the login POST never runs** and the new scope is never
  issued. "Sign out and sign in again" is the manual version of a missing
  migration, and it is not a fix.

**Migrate on read.** Re-state the presented token with the new scope from a
request every signed-in page already makes (`/api/auth/me` does exactly this):

```rust
if let Some(token) = cookie_of(&headers) {
    if let Some(domain) = cookie_domain(&headers) {          // None on loopback/IPs
        res.headers_mut().append(SET_COOKIE,
            session_cookie(&token, is_https(&headers), Some(&domain)));
    }
}
```

Idempotent for a browser that already has the scoped cookie, and it must mint
nothing when the request is unauthenticated — re-issuing on an unknown token
would hand out cookies to anyone.

Scope the `Domain` by host, and test the negatives: `vonix.network` and every
subdomain get it; `localhost`, IP literals, `evilvonix.network` and
`vonix.network.evil.example` must not. The **clearing** cookie needs the same
`Domain` it set, or sign-out leaves the scoped copy behind and the visitor stays
signed in.

State the cost of the widening in the changelog: every `*.vonix.network` origin
now receives the session cookie and could overwrite it, so each subdomain is held
to the site's own standard.

### A browser can send two cookies of the same name

After the widening, a browser that signed in earlier holds the host-only copy
*and* the domain-scoped one, and sends both. **Taking the first match lets a stale
value shadow a live session**, and the symptom is a signed-out page for someone
who is demonstrably signed in. Collect every value for the name and try them in
order, returning the first that resolves; a header holding only unknown or expired
values is still `401`. Test both orderings explicitly — the bug is invisible in the
lucky one.

## `cargo test` does not rebuild the release artifact

`cargo test` compiles the test harness, not `target/release/<bin>`. After changing
source and seeing green tests, the release binary on disk is still the **previous**
build, so `install`-ing it ships the old code and every live probe reports the bug
as unfixed. This looks exactly like "the fix does not work" and invites a hunt for
a logic error that is not there.

Always `cargo build --release -p <crate>` after the test run and before
installing, then prove the installed bytes are *your* build of the *merged* code:

```bash
git worktree add -q /tmp/verify origin/master
cd /tmp/verify && cargo build --release -p <crate>    # fresh build of what the PR merged
sha256sum /tmp/verify/target/release/<bin>            # compare against the deployed copy
```

A deployed hash equal to a fresh build of `origin/master` is evidence the artifact
*is* that commit. A deployed hash equal to your pre-merge branch build is only
evidence that you deployed something.

## CSP is strict — it dictates the architecture

```
default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self';
connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'
```

- **No external images.** A user-supplied CDN URL (PostImage, Imgur, Forge CDN)
  is blocked by the browser — a naive `backgroundImage = url` renders nothing.
  Serve it same-origin through a narrow proxy instead of widening the CSP.
- **No external fonts or JS.** No Google Fonts, no Tailwind CDN, no third-party
  widgets. Self-host under `/fonts/`, `/icons/`, `/vendor/`.
- **No inline `<style>`, no `style="…"` attributes, no `onclick=`.** All CSS in a
  served stylesheet, all JS bound with `addEventListener`.
- **No chart library, no analytics snippet.** `script-src 'self'` means charts are
  hand-rolled SVG/DOM built with `createElementNS`. That is the cost of the policy
  and it is the right trade on a page that holds API keys — do not answer a
  rendering gap with `'unsafe-inline'`.
- **Cloudflare injects scripts at the edge and your CSP will refuse them.** Expect
  console lines about an inline script at a line number plus
  `static.cloudflareinsights.com/beacon.min.js`. Those are **Bot Fight Mode** (JS
  Detections) and **Web Analytics**, injected in front of the origin — the origin
  HTML has zero inline scripts while the public response has one. They do not stop
  the page working, so do not read them as "the page is broken". Allow them by
  hash if you must: the detection script embeds a per-request ray token, so **no
  hash can ever match it** — the only fixes are turning the feature off in the zone
  or allowing the beacon host explicitly. The four `Permissions-Policy:
  Unrecognized feature` warnings that arrive with them are also the challenge
  frame's, not yours; compare against your own header before chasing them.
- **`opacity` on a chart's track fades its children.** A bar/gauge built as
  `track > fill` where the *track* carries `opacity: 0.12` renders the fill at 12%
  too, so every bar looks empty and the chart reads as broken data. Use an explicit
  translucent track colour instead. Only a rendered screenshot catches this — the
  DOM and the CSS both look correct.

When adding a proxy for external media, remember the URL is operator-editable and
therefore an SSRF surface: **allowlist hosts, follow no redirects, accept
`image/*` only, cap the size, and refuse `user@host` userinfo**. A redirect is how
an allowlisted host hands the request to a disallowed one.

## Querying the live database without leaking or fighting quoting

Three traps, all with the same fix: **write a small script, ship it, run it.**

1. **Nested quotes through `ssh` mangle SQL.** `psql -c "... WHERE name='x'"`
   inside `ssh '...'` fails with `column "x" does not exist` because the inner
   quotes are lost. Do not add more escapes — that is how a query ends up in the
   transcript three times.
2. **Credentials must never reach argv or the transcript.** `psql` invoked as
   `root` prompts for a password and fails; a DSN on the command line is visible in
   `ps` and in the shell history.
3. **Two databases share table names.** `linked_accounts`, `mc_servers`, `users`
   and friends exist in both the legacy and current database. A query that returns
   zero rows on a table you can see in another connection is a *database* question,
   not a data question.

The script pattern that handles all three: read the `/etc/*.env` file into a dict in
Python, build the conninfo string in memory, run `psql` via `subprocess` with the
DSN as an argument, and print only counts, column names, or a redacted shape
(`password=***`). Assert which database you are connected to before interpreting
any result.

To find what a *service* can actually see, use **its own env file** rather than the
superuser — `has_database_privilege`, `PRAGMA table_info`, and an
`information_schema` listing under that user answer "can this app do it", which is
the question that matters.

### Quote every value that contains a space

An env file line written bare works under systemd and **truncates under a shell**:

```bash
VONIX_KB_DB_URL=host=127.0.0.1 port=5432 dbname=x user=y password=z   # truncates to "host=127.0.0.1"
```

`set -a; . /etc/foo.env` word-splits at the first space, so the variable becomes
just the first token. systemd's `EnvironmentFile=` accepts it fine — which is why
the service can work while every hand-run probe reports "not configured" and you
go hunting in the code.

Always single-quote: `KEY='host=… port=… password=…'`. Then verify by **length**,
not presence, when sourcing:

```bash
echo "${#VONIX_KB_DB_URL}"   # a suspiciously short number means it split
```

"Is the variable set?" is the wrong test — it is set, to the wrong thing. Compare
its length against the file's raw value length, and mask the password
(`re.sub(r'password=\S+', 'password=[REDACTED]', v)`) whenever printing the shape.

## Liveness has two paths and they must agree

There are two independent liveness resolvers and they diverge easily:

- public picker → `ping_entry` → direct SLP, then a relay fallback (mcstatus.io /
mcsrvstat.us)
- admin console → `probe_alive` → historically a bare `.is_ok()` on direct SLP

When only one path has a fallback, the *same server* reads online publicly and
offline in the console at the same instant. Any fix to liveness must land in both,
or better, both must call one rule. When adding a fallback, keep it off protocols
it cannot serve (the relay APIs are Java-only, so Bedrock must not inherit it).

## Routing: there is no fall-through to the old backend

`vonix.network.conf` has ~45 explicit `location` blocks pointing at Rust and then
`location /` that **also** points at Rust. nginx never falls back to Venary. So a
surface the Rust app does not implement returns **404**, not the legacy page.

Before calling a surface "missing", check whether it still lives on
`api.vonix.network` (which proxies the old Node app) — the difference between
"never ported" and "moved hostname" changes the whole fix.

### A new subdomain is a second vhost, not a `location` in the main one

`deploy-vps.sh` installs **exactly one** file — `NGINX_VHOST`, defaulting to
`/etc/nginx/sites-enabled/vonix.network.conf`. It does not create or update
subdomain vhosts, so a `*.vonix.network` hostname that resolves and is
Cloudflare-fronted will still answer **404 from `000-catchall.conf`** until someone
installs its own vhost. Never read that 404 as "the app does not implement this".

Adding one means a `deploy/nginx-<sub>.vonix.network.conf` modelled on
`deploy/nginx-mcp.vonix.network.conf` (HTTP→HTTPS redirect, `server_name`, the
wildcard cert, `cloudflare-real-ip.conf`, the security headers, `location /` →
`vonix_webapp_main` via `/etc/nginx/vonix-webapp-proxy.conf`), installed beside the
main vhost and reloaded. That proxy include already carries
`proxy_read_timeout 130s`, which a chat/agent surface needs — Nyx answers take
10–60 s and nginx's 75 s default cuts a legitimate reply mid-flight.

Verify the hostname is *matched*, not merely answering: `nginx -T | grep server_name`
must show it, and the origin must respond with the new vhost's own contract to a
forced `-H 'Host: <sub>'` request. Full diagnosis order lives in the
`vonix-network` skill, at `skill_view(name='vonix-network',
file_path='references/vonix-catchall-404.md')`.

### Host-routed surface recovery

Treat a hostname that returns the wrong product as a route outage even when the
backend unit is healthy. A normal-site `200` proves only that nginx reached a
process; it does not prove that the named host selected its intended surface.
Recover in this order:

1. **Capture the live baseline.** Read the enabled and available vhost paths,
   current vhost hash, symlink target, nginx listener, upstream PID/port, unit
   state, and rollback file. Probe the backend directly with the expected Host
   header, then probe nginx locally and the public HTTPS hostname. Record the
   title or a route-specific marker, not just status codes.
2. **Choose by observed contract.** If the candidate backend serves the normal
   site, or returns a normal-site page/404 for the named surface, do not route
   production traffic to it merely because it is the intended replacement. If a
   verified incumbent renderer already serves the requested home, category, and
   article paths, route the vhost to that incumbent as the bounded recovery;
   otherwise stop at the backed-up state and repair the candidate first.
3. **Apply the smallest reversible change.** Back up the exact active vhost,
   install the known-good route, run `nginx -t`, reload nginx, and leave the
   candidate service and unrelated units untouched. Preserve both handles: the
   pre-recovery vhost and the candidate vhost that was refused or displaced.
4. **Read back the user path.** Run a forced local TLS/Host probe and public
   HTTPS probes for the real home, one category, one article, one asset/index
   route, and an intentional negative route. Require route-specific titles or
   markers and expected status codes at every layer. `systemctl is-active`, an
   upstream listener, or nginx syntax alone is not completion evidence.
5. **Reconcile source with live routing.** Update the tracked vhost source and
   changelog to match the selected runtime so a later deploy cannot silently
   reinstall the broken upstream. Compare the repository vhost hash with the
   installed vhost hash; if comments or formatting differ, either make them
   identical or record the deliberate difference.
6. **Separate candidate and effect records.** Keep the candidate's acceptance
   and verifier result intact, but mark the active route and recovery effect
   separately. Report the chosen runtime, exact public proof, active vhost hash,
   and both rollback paths before calling the surface live.

### Standalone embedded-page release recipe

For a new public page on its own hostname, use this order; it prevents a polished
static candidate from becoming a 404 or a stale binary:

1. **Freeze the page candidate before integration.** Record its exact commit/tree,
   changed paths, CSP/DOM safety checks, rendered desktop and mobile checks, and
   the backend request contract. Do not substitute a new design when the owner
   approved a specific one.
2. **Wire the embedded asset into the Rust binary.** Add the page files under
   `crates/web/web/`, add dedicated handlers with `include_str!`, and register
   distinct routes in `crates/api/src/main.rs`. A file present in the web tree is
   not served until both the handler and router entry exist. Preserve the existing
   page route when the new hostname is a replacement surface rather than a
   replacement implementation.
3. **Regenerate asset metadata after adding files.** Run the repository generator
   or release build, inspect the generated diff, and freeze the candidate only
   after that output is final. Never hand-edit `asset-versions.{json,rs}`. If the
   page handler uses `page_with_versions()`, include the generated entries; if it
   serves literal paths without version rewriting, document that choice and apply
   an explicit cache policy at the vhost.
4. **Build from an isolated pin with a private target directory.** Run formatting,
   the crate's actual test target, static CSP checks, `git diff --check`, and a
   release build. For a bin-only crate, `cargo test --lib` is the wrong gate;
   compile the binary test target instead. Recompute the final candidate digest
   after generation or any integration edit, then obtain fresh independent review.
5. **Install a dedicated vhost.** Route the hostname's `/` to the new internal
   page route, serve exact asset paths, preserve the wildcard certificate and
   real-client include, and set a timeout appropriate to the backend. Do not
   replace the main site's same-named path merely because the new hostname is
   related.
6. **Activate only after acceptance and read back each layer.** Copy the exact
   binary and vhost, run `nginx -t`, reload/restart through the canonical deploy
   path, then verify the active release hash, fresh PID/start time, `nginx -T`
   hostname match, forced-Host origin response, public HTTPS page/assets, and a
   bounded real API round-trip. A service-active result, source file, or local
   mock response is not live user-path proof.
7. **Report effect and acceptance separately.** Name the release/vhost handles,
   live status codes, route/API evidence, rollback target, preserved routes, and
   any residual blocker. Keep the candidate's independent verdict distinct from
   the separately authorized production effect.

**Static-origin check pitfall:** allow deliberate absolute links to the site's own
canonical hostname when checking for external dependencies. Reject third-party
origins and CDN requests, but do not turn a same-site navigation link into a false
CSP/dependency failure merely because it contains `https://`.

## File-backed wiki and local-media workflow

Use this workflow for a wiki or documentation surface that lives inside the Rust app and is generated from a repository corpus rather than a database query path.

1. **Pin the visual baseline and integration boundary first.** Record the exact candidate commit, corpus root, mount prefix, changed-path scope, and whether the work is preview-only or production-authorized. Keep visual refinements in an isolated worktree; do not replace an owner-approved composition with an unrelated dashboard redesign.
2. **Audit the full corpus before editing the shared renderer.** Count Markdown files, loadable pages, visible pages, and page archetypes. Inspect representative home, category/hub, detail, guide/article, technical/table, search, and mobile layouts. A screenshot of three pages is not coverage of a shared renderer.
3. **Verify rendered behavior, not source resemblance.** Run the renderer against the real corpus, then use a real browser/CDP capture at desktop and mobile widths. Check hierarchy, density, responsive behavior, navigation/search, internal links, asset loading, and console errors. CSS presence or a successful route alone is not visual acceptance.
4. **Treat external artwork as a build/cache-time dependency.** Discover project identities from explicit corpus metadata; query the provider's documented metadata endpoint with the same user-agent/headers used by the app; download only verified image content; write files atomically; and maintain a manifest mapping page/project identity to local asset. Cache refresh must be an explicit command, never a page-request side effect.
5. **Serve only local cached media from pages.** Load and validate the manifest at startup or render time, reject traversal and unsupported/oversized content, expose a narrow same-origin asset route, and render a safe no-art fallback when metadata is absent or invalid. Sweep generated HTML for remote image URLs and verify every emitted icon path resolves locally.
6. **Exercise the complete corpus after shared changes.** Run the package tests, API route tests, locked/offline checks where the environment supports them, formatter and diff checks, icon-cache refresh against the real corpus, and a full render. Record page count, load problems, local/remote image counts, and representative route probes as evidence.
7. **Separate candidate acceptance from installation.** Build and review the exact merged tree, including a release build and the final generated cache manifest. Do not use a temporary cache directory as a production plan: choose a persistent release-independent cache path, wire it through the service environment, refresh it against the deployed corpus, and read back the active path and local asset responses only under separate deployment authority.

Common failure modes:

- Do not infer rendered UI from Rust/CSS or a source screenshot; the browser is the evidence surface.
- Do not call CFWidget or another image provider from an HTTP handler; provider outage or latency would become page availability.
- Do not treat a small number of discovered project URLs as proof that every page has artwork; report coverage and retain the no-art fallback.
- Do not claim a generated page sweep is production proof until the release binary, persistent cache, service environment, and public route are independently verified.

See `references/file-backed-wiki-and-local-media.md` for the reusable cache manifest recipe and verification matrix.

## Probe a candidate without touching production

To exercise a new build against real data before deploying:

1. Take a **backup-API snapshot** of the store from the VPS — a live SQLite file
   cannot be captured by a plain file copy, which can catch it mid-write and lose
   the WAL tail. Copy the snapshot file down with an explicit byte transfer.
2. Boot the candidate on a **spare port** with the DB path env var set.
3. Probe it, then kill the listener by PID from `ss -ltnp`.
4. Re-assert production is untouched: same `sha256sum`, same `MainPID`.

**The env vars are per-store and each defaults silently.** A probe boot needs all
of them, and getting one wrong does not error — the app falls back to a plausible
default:

| store | variable | wrong value looks like |
|---|---|---|
| `registry.db` | `VONIX_REGISTRY_DB` | `/api/servers` returns a *smaller* list from the compiled `fallback_registry()` |
| `auth.db` | `VONIX_AUTH_DB` | every request reads as signed-out |
| `admin.db`, `panel.db` | `VONIX_WEBAPP_DB_DIR` (directory) | admin/login state appears empty |
| community Postgres | `VONIX_BOT_DB_URL` | `community_not_configured` on every community tool |
| knowledge base | `VONIX_KB_DB_URL` | `/api/kb/*` answers `kb_not_configured`; startup omits the `knowledge base connected` line |

If a probe answers with fewer rows than the real store holds, or with a session
that is ignored, check these before reading any code. `VONIX_WEBAPP_DB_DIR` alone
is **not** enough — the registry and auth paths are resolved separately.

### `discord-mcpd` will not boot without three vars

Booting the MCP service standalone (to probe the console routes, the SSRF guard or
tenant isolation) fails fast with a specific refusal rather than a default, and the
**names are not the obvious ones**:

```bash
MCP_TOKEN_KEK=<64 hex chars>          # NOT MCP_KEK — 32 bytes as hex, or it refuses
MCP_TENANT_DB=/tmp/probe/tenants.db   # multi-tenant HTTP needs a tenant store
MCP_PROXY_SECRET=<any non-empty>      # the console/admin routes 503 without it
MCP_BLUEPRINT_STATE_DIR=/tmp/probe    # keeps catalog/blueprint state out of the real one
```

Each missing var produces its own startup error naming itself — read that message
instead of guessing, and generate a fresh KEK per probe (`secrets.token_hex(32)`)
so a throwaway store can never be opened by, or decryptable with, the live key.
The template catalogue path also matters for `/mcp` (`tools:222` when healthy), so a
probe that reports zero tools started against the wrong root.

## Testing a signed-in page

**`chrome --headless --screenshot` cannot carry a cookie**, so it renders the
signed-out state every single time. An auth-dependent page tested that way always
passes while being broken. Drive devtools instead: start Chrome with
`--remote-debugging-port`, then `Network.setCookie` before `Page.navigate`.
`scripts/cdp_shot.py` does exactly this over a raw websocket (no third-party
client needed) — pass the session token and it writes a real signed-in
screenshot.

When a page shows "signed out" for a signed-in visitor, check the **shape of the
session endpoint before the page script**. Measured contract on `/api/auth/me`:

```
signed in  -> the account object itself   {"id":…,"username":…,"display_name":…}
signed out -> {"account": null, "signed_in": false}
```

Two shapes on one endpoint. A client that reads only `body.account` therefore
reports signed-out for everyone who *is* signed in — while `nav.js`, which reads
`data.id`, looks correct on the same page. Accept either shape: the account is
whatever carries an `id`. When one surface shows the right account state and
another does not, diff what each one *reads*, not whether the session exists.

## Verify through the deployed path, never through a replica

A hand-written copy of an outbound request is **not** the code. Measured: a
Python replica of the relay call returned `online: false` while the deployed
endpoint returned `online: true`, because the real client sends
`User-Agent: vonix-webapp/1.0` and the upstream answers differently without it.
That cost a false "the fix failed" report.

Probe with the real endpoint, or with the exact headers and body the code sends.
When a replica and the deployment disagree, suspect the replica first.

## Result reporting: `ok` must be derived, not asserted

A tool that computes a failure and returns `"ok": true` beside it reports success
by construction. Anything that wraps `Ok(value)` as `isError: false` makes the
envelope a statement about transport, not work. Derive the flag from the error
field (`ok: channel_error.is_null()`), and make the dispatcher read the body so a
partial result surfaces as an error carrying the completed work. Depth, including
the admin-plane credential and partial-failure pattern, lives in
`vonix-mcp-live-data-integrity`.

## Derive internal concepts — never make the user pick one

When a form asks the user for something the system can work out from data they are
already providing, **derive it and drop the field**. Asking is not just extra
friction: a wrong pick succeeds at save time and fails later, somewhere else,
with an error that names the wrong thing.

Measured: registering a Pterodactyl panel asked for name, URL, **API tree**, and
key. The tree is a property of the credential — a client token starts `ptlc_`, an
application token `ptla_` — and each tree rejects the other's key. Choosing wrong
stored the panel happily and only failed on first use with the panel's own 401,
with nothing at registration hinting at the problem. The owner's correction was
direct: the form should be name, URL and token.

Two halves, and both are required:

- **The client derives it** so the payload it sends is internally consistent.
- **The server derives it again and does not trust the request's claim.** A
  hand-crafted call must not be able to store a record whose classification
  contradicts its own credential.

Handling for a supplied-but-contradictory value: **refuse with a specific error**
(`token_domain_mismatch`), do not silently override. A mismatch almost always means
the user pasted the wrong credential for the record they meant, and telling them is
kinder than a later 401 from the upstream service. Refuse an unclassifiable value
outright rather than defaulting to the common case — a guess stores something that
can only fail later.

## Method-split routing: one host, GET for UI, POST for the API

When a service already owns a public hostname for its API and needs a web UI on
the same host, split by **method and path**, not by subdomain:

- `POST /mcp` — the existing API. Keep the handler byte-identical; the owner's
  requirement is usually "do not move or change the API".
- `GET /` plus static assets — the UI.
- A distinctly-prefixed JSON API for that UI (e.g. `/dashboard/api/…`) so it can
  never be confused with, or shadow, the public API path.

Two hazards specific to this shape:

- **A catch-all `location /` or router fallback can shadow the internal routes.**
  Adding the dashboard's fallback is how `/console/*` and `/admin/mcp` become
  publicly reachable. Keep the plain 404 fallback and prove all three paths after
  the change — public 404 for the two admin routes, working `POST /mcp`.
- **The dashboard must not reuse the internal proxy secret as its auth, and must
  not honour an identity header on a public route.** `MCP_PROXY_SECRET` + a
  user-id header is a site↔service trust boundary; publishing a route that accepts
  it lets anyone forge an identity. Dashboard sessions are their own mechanism.

## A second login on one store forks identity silently

The site console keys a tenant by the **site account id** (`x-vonix-user` behind the
proxy secret). A new dashboard that mints its own `ten_<hex>` row gives the same
person a second, disjoint workspace: different API keys, different connected bots,
different registered panels, separate usage and audit. The same Discord bot token
verifies in both, because verification is per-workspace, so nothing ever raises a
conflict.

Before shipping any second registration surface, answer: **what is `user_id` in the
shared store, and can two entry points produce it?** If yes, the product has two
identities for one human. That must be said in the copy that ships, not only in a
design note.

Owner direction decides the shape, and it is not always OIDC. **Ask what the
service already is in the codebase before designing a login for it.**

`discord-mcp` is a **crate in this same workspace**, so its UI is a surface of the
site and authenticates with the site's own session — a `vonix_session` cookie
resolved against `auth.db`. That is the default, and an OIDC authorization-code
flow is explicitly *not* wanted: it duplicates a session the site already has and
adds a second way to sign in to a service that lives in the same process tree.
When the owner says "sign in with the regular account", first check whether the
surface is already a sibling crate with a session cookie available.

If SSO really is needed because the service is genuinely a separate deployment,
the provider-gate caveat in `venary-aio-deployment` still applies: confirm it can
mint a token before building the client.

Either way the rule holds: **delete the local register/login path in the same
change** that introduces the shared one, so there is never a moment with no
working way in and never two.

### Prefer verifying a session over reading its store

Reading `auth.db` couples the consumer to auth internals and widens the credential
surface. When the owning service already exposes a verification route, **call it
server-side instead** — same identity, no second copy of the validity logic, and
the consumer never holds a path to the session store.

```
GET {AUTH_BASE}/api/auth/me   with the forwarded vonix_session cookie
```

Rules that make that cheap and safe:

- **Cache the answer for a short TTL** (tens of seconds, bounded entry count) so a
  signed-in reader costs one auth round-trip per window, not per request, and an
  anonymous reader costs none — no cookie means no call at all.
- **Never cache a transient failure as "signed out".** Only cache a 200. Caching a
  5xx or a timeout pins every visitor as anonymous for the whole TTL, so a brief
  auth blip logs the site out and looks like a session bug.
- **Key the cache on a hash of the cookie, never the raw value**, so session
  material cannot surface in a heap dump, a log line or a crash report.
- **Accept both response shapes** (see the `/api/auth/me` contract above) — the
  account is whatever carries an `id`.
- **Redirect to the account flow for sign-in.** Do not build a second login form:
  the session is domain-wide, so the consumer inherits it after sign-in and never
  needs a password field.
- This contract survives the consumer folding into the Rust binary later — it
  becomes an in-process call instead of an HTTP one, with no change at the caller.

### Reading another service's session store

Resolving a session out of the site's `auth.db` is legitimate and cheap, but only
tightly scoped:

```rust
Connection::open_with_flags(&path, SQLITE_OPEN_READ_ONLY | SQLITE_OPEN_NO_MUTEX)
// validity predicate identical to the owner's: expires_ts > now
// tenant id = CAST(a.id AS TEXT) — the same value the site proxy sends as x-vonix-user
```

- **Read-only, always.** Expiry, `last_seen_ts` and sign-out stay the owning
  service's. A bug in a public-facing listener must not be able to extend or
  revoke someone's site login.
- **Use the owner's own validity predicate.** Reimplementing "is this session
  live" with a different clause makes the two surfaces disagree about a session
  that is expiring *right now*.
- **Key the tenant by the same id the other surface uses.** Emitting a fresh
  `ten_<hex>` instead gives one human two disjoint workspaces (see above).
- **Distinguish "not signed in" from "cannot read the store".** A missing or
  unreadable `auth.db` must not degrade to `401`; that converts a broken mount
  into a silent logout and hides the cause behind the symptom the operator
  reports.
- **Ship the path via the site's own env var** (`VONIX_AUTH_DB`), and give the
  service the *same* value, or it silently reads a different (or absent) file and
  every request looks signed out.

## A worker's "pre-existing failures" claim is unverified until you run the base

A delegated worker that reports *"N tests fail, but they are pre-existing sandbox
errors"* is making two claims at once, and that framing is attractive because it
explains away red output. Run the base commit yourself before accepting it.

Measured: a worker reported 19 API and 10 Discord failures as pre-existing
sandbox socket-bind errors. The base commit passed **261 / 0**, and its own branch
passed **261 / 0**. Nothing was failing at all. Accepting the framing would have
hidden a real regression had one existed under the same story.

```bash
git worktree add -q /tmp/base-check <base-commit>
cd /tmp/base-check && cargo test -p api -p bot -p discord-mcp   # the actual baseline
```

Compare three numbers, not two: the base, the worker's branch, and the count you
were told to expect. A worker that is *right* about a genuine pre-existing failure
is useful; a worker that invents one is telling you its test run did not happen the
way it described. Either way the base run is the only thing that settles it — and
quote the counts in your report so the next reader does not have to rerun it.

The mirror case is just as costly: a worker's *"isolation is tested"* claim can be
really-thorough work that a careless symbol search misses. Load the file and read
the test before either believing or rejecting a claim.

## Every list that can grow is paginated — no exceptions

Owner rule, stated emphatically: **paginate always**. Do not render an unbounded
collection and do not add it later "once it is big". Two lists here shipped
without pagers and both had to be retrofitted: the tool catalog (222 rows, every
one carrying a schema) and the audit log (already thousands of rows, requested as
a flat 100 with no way to reach anything older).

Any table, list, log, catalog or feed gets a pager in the same change that renders
it. That includes a list curated by a third party — the tool catalog is generated
and 222 rows is already too many.

### Paginate server-side, and filter before you slice

`limit`/`offset` on the endpoint, returning the metadata the pager needs:

```rust
// catalog
matched, limit, offset, has_more        // matched = rows AFTER filtering
// audit log (unbounded, needs the true total)
total (COUNT), limit, offset, has_more
```

- **Filter, then slice.** Slicing first and filtering in the client makes search
  silently cover only the page already downloaded — the result looks like a
  correct search over a smaller dataset, which is worse than an error. A query for
  a term must return matches from the whole collection.
- **Clamp the limit** (`clamp(1, 100)`). A client asking for `limit=100000` must
  not receive everything; the clamp is part of the contract, not an optimisation.
- **Run a `COUNT` for the total, never infer it from `rows.len()`.** A page holds
  `limit` rows no matter how many exist, so a total derived from the fetched rows
  always says "page 1 of 1". This is the single most common way a correct backend
  renders as broken pagination.
- **Reset to page 1 on every filter change** and when a category is picked from
  another tab. Leaving the cursor at page 5 of a now-2-page result is how the list
  renders empty while matches exist.

### The paging metadata bug the server cannot show you

The failure mode here is not a broken query — the API is usually correct. It is the
**client reading the pager fields off the wrong object**, and it presents as
"pagination does not work" while the endpoint returns perfect data:

```js
renderUsage(acc.usage, …)        // usage has no audit_total
$('label').textContent = `page 1 of ${Math.ceil(summary.audit_total / limit)}`
// -> audit_total undefined -> math on undefined -> "page 1 of 1", forever
```

Measured twice in one change: the labels showed `page 1 of 1` over thousands of
rows, and separately a label computed the *last* page's cumulative total instead of
the rows currently on screen (`showing 25 of 222` must be `offset + count`, not the
final total). Both looked like a broken backend.

**Diagnose by calling the endpoint directly before touching either side.** If the
response carries correct `total`/`offset`/`has_more`, the bug is in the renderer's
data path — follow where the values actually come from. Do not "fix" the query.

### Prove a pager by clicking it, not by reading the diff

Every one of the defects above type-checks, passes unit tests, and is invisible in
the diff. Drive the rendered pager and assert the **content** changes:

- click Next and assert the first row's identifier differs from page 1
- assert the last page reports `has_more: false`
- assert `limit=100000` comes back clamped
- apply a filter and assert the label resets to page 1 and the page count shrinks

`scripts/cdp_shot.py` drives a real signed-in page over CDP; use the same session
for scripted DOM assertions. A probe cannot reach a value held in a JS closure, so
drive the actual button (`document.getElementById('next').click()`) rather than
setting internal state — poking `state.page = 4` silently no-ops and reads as "the
pager is broken" when it is only your access that is.

## Panel clients: two types, and the console lives on the other one

The Pterodactyl integration has **two** client types sharing one `PanelCreds`, and
the split is not guessable from the name:

| need | type | constructor |
|---|---|---|
| send a server command (`command`) | `PanelClient` | `PanelClient::new(creds, server_identifier)` |
| read the websocket console (`console_tail`) | `ApiClient` | `ApiClient::new(creds, ApiDomain::Client)` |

Reading a server's console therefore takes **both**: one to send `list`, one to
capture the reply. Reaching for `PanelClient::console_tail` fails to compile and
reads like the feature does not exist — check which type owns the method before
concluding that.

Credentials come from the site's own panel store, not from the panel itself:

```rust
let store = PanelDb::open(&env::var("VONIX_PANEL_DB")?)?;
let creds = mcp::load_panel_store(&store).creds("thegamehosting")?;
```

A code path that runs **outside a request** (a publish timer, a background job)
has no `AppState`, so it must resolve creds this way rather than taking a
dependency on request context. Return `None` when the panel lane is unknown and
let the caller fall back a step — never guess which panel to talk to.

## Dashboard/MCP UI deployment gate

For a dashboard or operations-console change, treat the UI as a deployed artifact, not as source markup. Run this sequence from one exact candidate pin:

1. Inspect the real backend data path and existing routes before changing the UI; prove whether the requested surface is single-record or multi-record, and preserve the backend contract unless the candidate explicitly changes it.
2. Run deterministic checks on the candidate (`node --check` for browser JavaScript, an HTML parser, `git diff --check`, and the relevant locked crate tests). Obtain one independent read-only review of the exact candidate before building.
3. Build a release binary with a private `CARGO_TARGET_DIR`; record the candidate commit, artifact size, and SHA-256. Do not install a test build or an artifact from a sibling worktree.
4. Capture the current live binary hash and service state, copy the old binary to a timestamped rollback path, then atomically install the exact artifact and restart only the changed service.
5. Read back the live service (`active`, fresh PID, zero restart loop, listener, and live hash), then verify the public route. Check the UI's candidate-specific markers, absence of stale markers, and every CSS/JS asset's HTTP status and browser-applied MIME type. Verify the service health endpoint and one expected negative API path separately.
6. If the page is session-gated, do not claim the authenticated workflow from a signed-out public shell. Use an isolated CDP session with a short-lived test session when authorized, assert the real data path and rendered state, and delete the test session with a count read-back; never preserve credentials, cookies, or tokens in evidence.
7. Record acceptance, deployment effect, artifact identity, health evidence, and rollback path separately. Leave database, credential, DNS, unrelated-service, and rollback-cleanup effects explicitly marked as unperformed when they were out of scope.

A public `200`, an active unit, or a source marker alone is not deployment proof. The minimum acceptance packet is exact candidate review, locked tests, release artifact hash, live hash match, rollback handle, service read-back, route-specific public verification, and an honest statement of whether authenticated behavior was exercised.

## Gates before claiming done

```text
[ ] built from an exact pinned commit, marker string present in the artifact
[ ] cargo test -p api -p bot -p discord-mcp green on the MERGED tree, not just the branch
[ ] deployed sha256 matches the locally built artifact
[ ] fresh MainPID, unit active, no restart loop
[ ] the named route answers on the public edge, not only loopback
[ ] asset-version hashes regenerated (build.rs owns them; do not hand-edit)
[ ] CHANGELOG entry written — this repo enforces it per change
[ ] rollback path retained and named in the report
[ ] any change that parses or transforms EXTERNAL text was run against real samples
```

### A parser of external text is unproven until it has seen real noise

Unit tests over the reply shapes you *expect* prove nothing about the input that
actually arrives. Measured: a roster parser accepted "any text containing the word
*players*" and took the first two integers from it, so ordinary console output —
log lines, plugin banners — parsed as a reply, and live cards shipped reading
`32/15` with a log fragment as the value. Every unit test passed, because every
unit test fed it a well-formed reply.

Before any change that parses or transforms text from outside the process — a
console, a log, an API reply, an operator-entered field — do all three:

1. **Capture real samples first**, then read them. Pull the actual text the parser
   will see (`journalctl`, the live endpoint, the real mailbox) and read it before
   writing the grammar.
2. **Whitelist the shape, do not scan for fields.** Require the reply to *start*
   with the marker phrase; read values only adjacent to their label words. "Find
   the first two integers" and "split on every digit run" match timestamps.
3. **Assert on the negative space.** Feed it a real log line, a similarly-named
   neighbour format, and impossible values (`online > max`, a nonsensical
   maximum). A `None` refusal that makes the caller keep its previous value is the
   correct outcome for all of them.

Then verify on the live surface, not only in tests — a deployed card/page/value is
the evidence, and if it is wrong, **roll back before fixing** so production is not
left serving garbage while you work. Re-deploy the fix from a clean build.


## Working notes

- **`main.rs` has more than one `#[cfg(test)] mod`.** `mod tests` and
  `mod tab_permission_tests` both exist. Appending tests to "the last closing
  brace" lands them in the wrong module and every helper is out of scope. Insert
  relative to the module you mean by locating its `mod <name> {` first, then its
  own closing brace.
- **Verify a hand-written test constant instead of trusting mental arithmetic.** An
  ISO/epoch test written from memory was a year off and failed against correct
  code. Compute the constant with a one-line date conversion and paste the result —
  a failing test you wrote is a claim about your arithmetic until proven otherwise.
- Keep `CHANGELOG.md` current — it is a house rule for this repo, and the file is
  add/add conflicted on nearly every concurrent merge, so expect to resolve it by
  keeping both sides.
- The changelog accumulates **several `## Unreleased` headings** over concurrent
  work. Insert a new entry under the *first* one; a blind replace on
  `"## Unreleased"` will match a stale section further down.
- `crates/web/web/asset-versions.{json,rs}` are regenerated by
  `scripts/gen_asset_versions.py` / `build.rs`; never hand-edit them. Run the
  generator when you add a new asset, inspect the resulting hashes, and either
  include the generated files when the page uses version rewriting or revert only
  unrelated generated churn after proving the page does not consume it. A stale
  generated map silently defeats cache-busting after deploy.
- Dirty trees are common (other sessions run concurrently). Confirm which files
  are yours before `git add`; never `git add -A` across unrelated modifications.
- **After adding an `AppState` field, search every initializer, including `#[cfg(test)]` fixtures.**
  Minimal handler tests often construct the state directly and will fail only when the
  full package test target compiles; use the smallest valid default handle for an
  unrelated field rather than weakening the production state.
- **The local checkout can be BEHIND `origin/master`, and a missing file is not a missing feature.**
  Other sessions work in worktrees, so `~/DEV/vonix-webapp` frequently sits dozens of
  commits back while master has moved on. A search against that tree reports
  `No such file or directory` for files that exist on master, which reads exactly
  like "this crate does not exist here" and sends you hunting for a wrong answer.
  Measured cost: three separate searches failed this way on a crate and three source
  files that were all present on master.

  ```bash
  git fetch -q origin
  git log -1 --format='%h %s' HEAD              # what the tree actually is
  git log -1 --format='%h %s' origin/master     # what it should be
  git ls-tree --name-only origin/master crates/ # files that exist, regardless of HEAD
  ```

  Do exploration in a worktree created from the ref you mean
  (`git worktree add -q /tmp/x -b <branch> origin/master`), not in the long-lived
  checkout. If a path is missing, check `git ls-tree origin/master -- <path>` before
  concluding anything about the codebase — and never report a file as absent from a
  read of a stale tree.
- **The 73-tool Pterodactyl contract already exists as data** — `crates/api/src/pterodactyl_specs.rs`  (39 `ptlc_` client tools + 34 `ptla_` application tools, each with method, path,
  query, body mapping and JSON schema, plus a count/split test), dispatched by
  `crates/api/src/pterodactyl_exec.rs`. **Search for this before describing any
  Pterodactyl tool work from scratch** — enumerating a tool list from your own
  understanding produces one that disagrees with the repo, and a worker will build
  your wrong list faithfully. The hosted MCP (`crates/discord-mcp`) does not yet
  port it; tools there live as `Extension` entries in `extensions.rs` and must
  resolve credentials via `TenantStore::panel_for(user_id, panel_id)`, never the
  service-level store.
- **Before `git worktree add`, check the path and the branch name separately.** A
  previous session can leave a *bare directory* at the intended path (no `.git`, so
  `git` refuses with "already exists") and a *stale branch* of the same name that
  already points at master with zero commits. Neither is data loss, but both abort
  the add and look like real obstacles. Inspect first: `git worktree list`, then
  `git log -1 <branch>` and `git rev-list --count origin/master..<branch>`. An
  empty branch (0 commits ahead) is safe to reuse; a directory with no `.git` and
  only your own new file is safe to replace. Preserve anything with actual commits.
- See `references/wiring-audit.md` for the systematic inventory of what is
  miswired, unwired, or still only in the Venary binary, and how to diff the two
  HTTP surfaces credibly.
- See `references/mcp-public-isolation.md` for the public-vs-admin MCP isolation
  model: the three surfaces one process serves, the live probes that prove the
  boundary, credential/storage standards, the SSRF guard checklist for a
  tenant-supplied base URL, and the gaps that recur in that shape.
- `scripts/cdp_shot.py` screenshots a page **with a session cookie** over raw CDP —
  the only honest way to test a signed-in view.
