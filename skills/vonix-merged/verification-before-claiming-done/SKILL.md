---
name: verification-before-claiming-done
description: Use when about to report work done — verify it first.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/verification-before-claiming-done sha256:f2392031c809fdd5; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Verification before claiming done

## When to Use

Before reporting any task complete — especially UI, integration, routing, auth,
config, or anything the user will look at themselves. Also load before building
any frontend/design work so the review loop is in place from the start.

## The core rule

**A passing HTTP status is not proof.** Server-side 200s and a green test suite
say nothing about client-side routing, hydration, CSS application, or whether
the user actually sees what you claim. Verify in the same runtime the user uses.

Make every probe print an explicit positive marker (`RESULT=PASS`, `GUARD=ABSENT`, `FLAG=on`) so
absence of output is diagnosable instead of reassuring.

A negative control can pass for the wrong reason: the mutation was regenerated from source, or the
switch never reached the forked child process. Before trusting any paired gate, see
`references/false-controls-and-unreachable-flags.md`.

A run killed by a tool timeout leaves a log that looks complete but has no tally — and
`pgrep -f` readiness loops match their own command line. For both, see
`references/long-running-gate-integrity.md`.

For generated prose (commit messages, briefs, docs), see `references/emitted-text-integrity.md`.

### A probe that authenticates differently than the user's client tests a different path

"I ran curl against the real server, real TLS, real session" can still be the wrong
experiment. If your probe presents a credential the user's client never sends, you have
proven what the *server* accepts — not that the *user's surface* works.

Measured: a streaming endpoint was verified with a bearer token and reported fixed. The
user's surface still failed, because that surface authenticates by cookie only and never
sets an `Authorization` header anywhere. The endpoint was genuinely fixed; the report was
still wrong about the user's experience.

Before claiming a user-facing fix:

- **Name the credential the failing surface actually presents**, read from that surface's
ow source — not from what the API supports. `grep -c '[Aa]uthorization'` and
`grep -c 'zeon_token\|localStorage'` over the client file settle it in one command.
- **Reproduce with that credential**, or drive the surface itself. A probe using a
*different* valid credential is a probe of a different code path.
- If the surface's own fetch is a duplicate of a shared helper rather than the helper
itself, say so — duplicated client fetch code drifts, and fixing the canonical copy does
not fix the copy that is actually running.

### One backend, several clients: a fix in the shared layer is not a fix in every surface

A product with more than one client — web console and a voice HUD, a TUI and a web app, a
desktop shell and a mobile view — will not receive a backend fix uniformly. Each client
has its own transport, its own auth, and its own retry behaviour; they only share the
server.

So when a defect is "the UI does not stream / does not update / does not authenticate":

1. **Enumerate the surfaces** before fixing one. `grep -l <route or helper>` across the
   client assets, and list every page that talks to the endpoint.
2. **Fix the shared path, then re-point each surface at it.** Two copies of `getJSON` in
   one file is the tell that they have already diverged.
3. **Verify per surface.** A green probe on one client is one client. State which
   surfaces you exercised and which you did not — "the console streams; the HUD was not
   exercised" is the honest report, and it is far better than a blanket "streaming is
   fixed" the owner disproves in ten seconds.

### A streaming endpoint's success looks exactly like a timeout

For a long-lived response (SSE, chunked progress, a held-open stream) the normal
"status code" idiom reports nothing and a bounded probe reports failure:

- `curl -w '%{http_code}'` on a connection that stays open prints **no code at all** —
the transfer never completes, so the write-out never runs. On screen it looks like a
blank failure.
- `timeout N curl …` exits **124** on a healthy stream, because the timeout fired on a
connection that was working perfectly. `curl --max-time N` instead exits **28**.
- A 401/403/404 returns immediately with a code, which is the *failure* you were looking
  for — so the ordering of "instant code" versus "no code" is inverted from intuition.

Read the exit status, not the missing status code:

```bash
timeout 5 curl -sk -H "Authorization: Bearer $TOK" -D /tmp/h.txt -o /dev/null "$STREAM_URL"
case $? in
  124) echo "CONNECTED AND HELD — this is success";;
  0)   echo "connection closed immediately — check headers";;
  *)   echo "failed — inspect /tmp/h.txt";;

esac
grep -iE '^HTTP|content-type' /tmp/h.txt   # require 200 + text/event-stream
```

**Prove data actually arrives, not just that the pipe stayed open.** A 200 with
`text/event-stream` and a held connection proves the handshake; the capability is only
demonstrated when real frames land. Send a turn and require named frames before claiming
the stream works — and observe them in the client's DOM, not only over curl.

## Review steps that actually catch bugs

0. **Read your own diff before you restart anything.** Review the change the same
   way a reviewer would: named constants vs. the symbols each call site actually
   references; values that get *stored* or rendered compared against the source the
   patch was authored in; guards checked to be guarding what they claim; and every
   field the patch was supposed to leave alone confirmed absent from the diff. A
   patch generated by a script that substitutes text is not self-checking — the
   defect that matters most in one (a template string referencing a symbol that was
   never defined, so it throws at runtime only on the path that renders it) passes
   `node --check` and every import-time probe.
1. **Run it in a real browser** (Playwright/Chromium): read `document.body.innerText`,
   `document.title`, computed styles. Screenshots alone hide failures.
2. **Capture console + pageerror** during the run. Hydration and CSP failures are
   silent in status codes but loud in the console.
3. **Watch the network requests**, not just status codes: a 404 on a *derived*
   path (e.g. `/api/api/...`) reveals a prefix bug a 200 elsewhere hides.
4. **Test an authenticated path AND a guest path** — gates differ by cookie state.
5. **Reload after navigating** — stale state often masks the bug (e.g. "refresh
   logs me out").
6. **Check the assets the page claims to use** actually load: `document.fonts.check()
   for fonts, request status for the CSS/JS.
7. **Compare against the reference by reading it**, not eyeballing: pull the live
   site's computed CSS custom properties and use those exact values.
9. **`node --check` and a successful `require()` probe do not execute the paths you
   changed.** Both only prove the module parses and evaluates at import time; a
   broken template string, a bad property access, or a wrong argument shape inside
   a function body stays invisible until that function runs. When the changed code
   is not directly invokable in a probe (not exported), reproduce the exact
   expression the patch produced and render it, rather than treating "it required
   fine" as verification.
8. **After editing a minified bundle, reload it in a browser.** `node --check`
   passes on code that still breaks at module scope.

## Prove a backup by restoring from it, then reconcile against the source

For any backup, archive, or migration deliverable, the finish line is not "the tool
exited 0" and not "the integrity check passed" — it is **an independent reconciliation
of the restored content against the live source**. The three rungs, weakest to strongest:

1. `validate` / `check` — proves the artifact is internally consistent. Necessary, not
   sufficient: it says nothing about whether the right data went in.
2. **Restore to a scratch directory and diff against the source**
   (`diff -r <source> <restored>`), not a count comparison. File counts match when the
   wrong files are present. This is what proves the artifact is *recoverable*.
3. **Reconcile the tool's own inventory against an independently computed count.**
   Count the source with `find` and compare files AND bytes against what the tool
   reports it captured. This is the rung that catches silent omission — a pipeline can
   drop every file above a size threshold while reporting success, and only an external
   count exposes it.

   **When the copy deliberately excluded anything, classify the missing paths before you
   believe the total.** Byte totals reconcile while the wrong subset moved, in both
   directions: an exclusion pattern that matches a *name* at any depth removes far more than
   intended (excluding a directory called `hermes-agent` also removes `skills/.../hermes-agent/`),
   and a re-run over a partially-applied first attempt produces a destination that is a
   superset. So: list source files and destination files, `comm -23` them, classify every
   missing path against the named exclusions, and **require zero unclassified** — printing each
   exclusion with its count. "MISSING=0" and "all differences accounted for by node_modules
   (137,841 files)" are different claims; only the second one is verified.

Delete both the scratch restore and any probe directory afterwards, and state that you
did — an owner reading "I verified the restore" needs to know you did not leave a second
copy of their data lying around.

### Verify the recovery credential, not just the backup

A backup whose key cannot be found is not a backup. When a tool generates the only key
for an encrypted repository:

- **Never print the secret.** Report a structural fingerprint instead — e.g. the first
  12 hex characters of `sha256` of the value — so you and the owner can confirm identity
  without disclosing it.
- **Prove the key works by using it from its final stored location**, not from the
  original variable. Read it back out of the saved file and perform a real unlock plus a
  real restore. A key that exists but was never exercised is an untested assumption.
- **Do not guess the line number of a secret inside a generated file.** Extract it with
  explicit delimiters (`awk '/^>>> BEGIN PASSWORD/{getline; print; exit}'`) or bracket it
  with unmistakable marker lines. An off-by-one reads a blank line and the unlock fails
  with "empty password" — which looks like a wrong key rather than a wrong reader.
- **Check a chosen save location is not cloud-synced before writing a credential into
  it.** A Desktop or Documents folder may be OneDrive-redirected; confirm the resolved
  path and that the sync client is not running, and say so, rather than assuming a local
  path is local.
- Tell the owner plainly that key loss is unrecoverable where that is true, and that the
  file is the single point of failure until it is in a password manager.

## Verify a live deployed change from live evidence, not its own log line

**First: confirm the process you are testing is running the code you just changed.**
A long-lived server keeps its old binary in memory across every rebuild, so a fix can
be complete, tested and green while the endpoint you probe still runs yesterday's
code. Both directions of this error are expensive: reporting a working fix as broken
(the old process answers), and reporting a broken one as fixed (the new process was
never started). Before probing behaviour, resolve the listener to its executable and
compare:

```bash
ss -ltnp | grep ":$PORT"                      # -> pid
readlink /proc/<pid>/exe                      # which binary is actually serving
tr '\0' '\n' < /proc/<pid>/environ | grep -E '^<PREFIX>'   # is the new config even in this process
```

If the exe path is a different build directory from the one you just compiled, or the
environment lacks the variables you added, restart before verifying. An empty or
wrong-prefix `environ` also explains an entire class of "my setting had no effect":
the process was never started with it.

### When the change ships inside the binary, the exe hash cannot answer the question

A binary-identity check is necessary and, for embedded/bundled assets, **not sufficient —
it produces the same reading for a fresh deploy and for an old process**. Server frameworks
that bake assets into the executable (`include_str!`, `go:embed`, bundled resources) make
the build reproducible: change only an asset and rebuild and you get the *identical*
binary hash. So `sha256(/proc/<pid>/exe) == sha256(target/release/<bin>)` passes while the
running process predates your change, and it also passes when the process already has it.

Measured consequence: an exe-hash match led to reporting "not deployed" to the owner for
work that had been live for two minutes. The inverse is equally available — claiming a
deploy from a hash that an unchanged process also satisfies.

For any change whose payload is served rather than executed by the process itself, hash
the **served artifact against its source file** and additionally prove the *fix* is present:

```bash
curl -sk -H "Authorization: Bearer $TOKEN" https://<host>/<asset-path> | sha256sum | cut -c1-16
sha256sum <source-path> | cut -c1-16                       # must be identical
curl -sk ... https://<host>/<asset-path> | grep -c '<fixed-form>'   # >= 1
curl -sk ... https://<host>/<asset-path> | grep -c '<old-form>'     # == 0
```

Timestamps are corroborating, never decisive: a process younger than the commit cannot
contain it, but an older process *can*, because assets on disk before the build are baked
in. State which evidence you used; "the hash matched" alone does not distinguish deployed
from undeplyed when the payload is embedded.

A service that reports `active` with a clean startup proves the process booted, not
that your change is in the running code. Sequence, in order:

1. **Syntax-check every changed file** (`node --check`, `python -m py_compile`).
2. **Require the changed module in-process** where the runtime allows it, to catch
   import-time failure before a restart takes the service down.
3. **Record the pre-change hash and keep a rollback copy** of each touched file, so
   "revert" is a file copy rather than a reconstruction.
4. **Restart, then read the health surface.** Do not guess the health path — probe
   the candidates (`/health`, `/healthz`, `/api/health`) and record which one
   answered. A 404 on one path is not a failed service.
5. **Confirm restart identity**: `is-active`, `ExecMainStatus=0`, `NRestarts=0`, and
   fresh startup markers in the journal, plus a grep for errors that must return
   zero.
6. **State plainly what was NOT exercised.** If the changed path only runs on a real
   user action (a DM, a webhook, a signup), say the behaviour is unverified at
   runtime rather than implying the restart was the proof. Offer the user the
   cheapest way to exercise it.
7. **Measure the process that does the work, not the one that supervises it.**
   When a service is a supervisor plus a worker — a gateway spawning a child, a
   shell script wrapping a CLI, systemd launching a unit — resource accounting and
   logs belong to the unit, but the WORK happens in the child. Sampling the unit's
   `MemoryCurrent` while launching a turn in a separate process measures an idle
   supervisor and reports a flat, meaningless number. Confirm your probe targets
   the actual worker PID (and its descendants, for tools that spawn subprocesses),
   and state which process the number came from. The same trap applies to logs: an
   error written by the child is invisible in `journalctl -u <unit>` operated on by
   a different process.

   Related: a service reporting one process's memory understates the real
   footprint when a companion process runs outside that unit's cgroup. Report the
   total and say how it was derived rather than quoting the supervisor's number as
   the service's cost.

## A deferred-effect API returns success without changing anything

Some APIs do not apply your change immediately. They queue it for the next
pump/frame/commit, or they only *compute* a result you are expected to apply
yourself. A probe written against them reads the unchanged state and reports
whatever the absence supports — including a pass.

Measured: a physics character controller's `moveCharacter()` computed the correct
collision-resolved delta and queued it via `setNextKinematicTranslation`, which
only takes effect on the next `world.step()`. The probe called it, then read the
position — which never moved. Three checks passed vacuously because "the player
stopped before the wall" is indistinguishable from "the player never moved".

Two rules, and the first one is the one that generalises:

1. **Assert that the effect CAN happen before asserting that it was blocked.**
   Any test claiming a constraint (blocked, rejected, refused, clamped, rate
   limited) needs a positive control in the same probe proving the mechanism
   works when unconstrained. "Stopped at z=-18.5" only means something next to
   "travelled 0 → 6 m in open space". A negative assertion with no positive
   control is the single most common way a suite reports green over broken code.
2. **After calling a mutating API, read back the thing it claims to have
   changed — and if it did not change, suspect deferral before logic.** Check
   whether the library expects a step/tick/flush/await, or whether it only
   *returns* the value for you to apply.

### Applying a computed result directly can bypass the guarantee entirely

The obvious fix for a deferred API is to write the result straight out. That is
usually worse: `setTranslation(next)` on a kinematic body is a **teleport** and
ignores collision completely, so the capsule then walked through every wall while
the probe reported movement. The correct shape is to queue the *collision-resolved
target* and let the solver apply it, then read back:

```js
body.setNextKinematicTranslation(collisionCorrectedTarget);
world.step();                       // make the effect real
const p = body.translation();       // and read the truth, not the plan
```

Whenever a library separates "decide" from "apply", the apply step is part of
the contract — skipping it silently discards the very validation the library
exists to provide.

## A path that has never received a real event is not verified

Compile success, a green unit suite, and a process that reaches READY prove the
*plumbing*: the binary starts, authenticates, and holds a connection. They say
nothing about whether any handler works, because a handler only executes when a
real inbound event arrives.

Measured: a service cut over and reported working on `active` + `READY`. Four
successive defects then surfaced one per user interaction — a type mismatch that
panicked on the first message, a schema mismatch that made a panel query fail, a
`null`-into-`Vec` deserialization that emptied a button array, and a lookup that
never resolved. Each was invisible to every gate that had already passed, and each
was reported to the owner as "fixed" before the next one appeared.

So when a surface handles inbound events — webhooks, Discord interactions, queue
messages, form posts, socket frames — the honest status is:

| Evidence | Proves |
|---|---|
| builds, unit tests green | the logic compiles and its pure parts are right |
| service `active`, `READY` in the log | the process started and connected |
| **one real event handled end to end** | **the handler path works** |

- **Say "deployed but unexercised" until a real event has been through it.** Do not
  let `active` stand in for working; it is the same claim shape as a 200 that proves
  only that a server answered.
- **Instrument the inbound path BEFORE asking the owner to test it.** A one-line log
  at handler entry (`event kind, routing id, caller`) is what turns "this
  interaction failed" from a Discord-side mystery into a server-side fact. Without
  it you cannot tell an event that arrived and errored from one that never arrived,
  and those need opposite diagnoses.
- **When a user reports a failure on such a surface, read the log first, not the
  code.** Ask whether the event appears at all. "Arrived and errored" (handler bug)
  and "never arrived" (routing/registration/permission) are different problems and
  guessing between them wastes cycles on the wrong layer.
- **A crash loop masquerades as an intermittently dead feature.** A handler panic
  that systemd restarts looks like a surface that "sometimes" does nothing. Check
  `NRestarts` and `journalctl | grep -c panic` before theorising about the logic.

### Put the negative gate in place before enabling the path

If a class of defect is discoverable by a static check — type mismatches against a
live schema, missing columns, an unreachable route — **write and run that check
before the cutover, not after the crash that reveals it.** A gate added after the
fourth incident catches the fifth; a gate added before the first catches all of
them, and costs the same to write.

The tell that you are about to skip it: you are porting or wiring several surfaces
against a schema you have read only partially, or inferred from field names. Stop
and dump the real shape first.

## A claim about a mechanism needs the mechanism exercised, not the verdict reproduced

Two failure shapes cost real credibility in one session, and both look like competence
until the owner checks.

**1. A harness that produces the same reading on a broken and a correct page proves
nothing.** Measuring `:focus-visible` by calling `el.focus()` from script returns
`outline-style: none` on a page whose keyboard rings work perfectly, because the
focus-visible heuristic is only set by real user interaction. The negative was reported
as an accessibility defect; a genuine Tab press then showed
`solid 2px rgb(230,183,123)` on every item. Before reporting a capability as absent, prove
the probe CAN observe it: trigger the state the way a user does (dispatch real key
events), or run the probe against a known-good control and require it to read positive.
An absence measured by a harness you never validated is not evidence.

**2. A count read from configuration describes one deployment, not the product.** A
platform count taken from the orchestrator's own `config.yaml` measures what that install
enabled. The product's shipped source had 27 platform plugins, not the 11 the config
implied — and because the number appeared in a competitor comparison, the error flattered
the home product. When a figure will appear in an external-facing artifact, source it from
the product tree (`plugins/`, `tools/`, module directories) and count from the directory
listing, not from any config, allowlist, or running service. Then state the source beside
the number.

## A benchmark's zero is usually the corpus, not the code

When a relevance/search measurement returns **zero hits on every query**, stop before
debugging the ranker: print the number of documents the index actually loaded. A probe
run on the dev box pointed at the production corpus path loads `docs loaded: 0` and
every query returns nothing — which looks exactly like a catastrophically broken
ranking function. The engine was fine; the path did not exist on that host.

- **Print the load count as the first line of any search benchmark**, and fail loudly when
  it is zero rather than reporting per-query zeros.
- **Run the benchmark against a local copy of the real corpus, not the production path.**
  `rsync` the tree down once, then benchmarks are repeatable and cannot silently measure
  an absent directory.
- **A zero from a detector you have not validated is not evidence** (see below) — same rule,
  different instrument. Prove the probe returns non-zero on a known-good input before
  reporting an absence.

## An answer-quality score must be repeated before it is a regression

Scoring a set of generated answers against ground truth once produces a number that looks
like a capability measurement and is often a coin flip. Measured here: the same question
scored MISS, then CORRECT, then MISS across three batches on an unchanged binary, because
the model chose a different tool per turn.

- **Repeat the question set and report the distribution** (`5/5 correct`, not `1/1`). A single
  run of a nondeterministic path is an anecdote.
- **Keep per-run tool/round counts in the harness output**, so a flapping answer is visibly
  a tool-selection difference rather than a capability gap.
- **Give each question a distinct caller identity.** A harness that reuses one user id trips
  the per-user burst limiter and reports `rate_limited` in the answer column, which then
  scores as a wrong answer.
- **Score against facts quoted from the source, not vibes.** Required-fact present /
  forbidden-claim absent is checkable and reproducible; "this reads well" is not, and a
  scorer that only rewards keyword presence will happily pass a confident fabrication.
- **Separate "the engine cannot" from "the data is not there".** Before blaming the model,
  probe the tool endpoints directly. In this case an item endpoint returned `results: []`
  while the wiki endpoint returned correct pages — a data-registration gap behind the
  service, not a reasoning defect. Quote both probes in the report.

## "Is X deployed?" is answered by the running process, never by the tree

A directory of source is not evidence of what a service runs. Answer this class of question
from the process and the unit, in this order, and quote each command:

```bash
systemctl cat <unit> | grep -E '^ExecStart|^User=|^WorkingDirectory='   # what it starts
ps -eo pid,ppid,args | grep -E '<entrypoint>|<worker>' | grep -v grep    # what is actually up
find <deployed-tree> -name 'Cargo.toml' -o -name '*.rs' | wc -l         # negative proof, see below
```

- **Name the stack from the unit and the live process tree, not from a file listing.** A
  two-language service shows as a parent entrypoint plus a spawned child; reporting one
  language is wrong in both directions.
- **Prove an alternative implementation is absent with a `find`, not with silence.** "It is
  not the Rust port" is an evidence claim: zero `Cargo.toml`/`*.rs` under the deployed tree
  **and** no compiled binary on the exec path. An empty grep output is not that proof until
  you state what it would have matched.
- **A second implementation on disk is a CANDIDATE, and its age is irrelevant to what runs.**
  Answer "is it ready to replace X" from that tree's own readiness output and its stated
  gaps, never from the fact that it builds or that its tests pass. A port that compiles,
  passes 157 tests and has a clean lint run can still be missing a whole subsystem — read
  its status table and quote the gaps (`web control plane not ported`, `no live-turn
  executed from this tree`) rather than reporting "ready".
- **A candidate's own readiness command reporting NOT READY is the gate working.** Six of
  eleven checks failing for absent provider keys, an unset corpus path and no MCP backend
  on a dev host is a correct verdict about that host, not a defect to explain away — and it
  is simultaneously not evidence about production.

## A symbol you did not grep is a symbol you invented

Writing an assertion, a call, or a fix against a function name you have not seen in
the tree produces code that looks correct, reviews clean, and is fiction. Measured
twice in one session by the same agent, on the same file:

- tests were written against `as_prompt_bytes(...)` and a `yyyy`-label symptom;
  neither the function nor the symptom exists in that codebase. The shape had been
  pattern-matched from a different stack and reported as a finding.
- a fix was written calling `self.force_answer(...)`, a method invented to make the
  wiring read plausibly. It did not exist; the call would not compile, and only the
  build caught it.

Both are worse than a missing fix, because an invented symbol **reads as specific
evidence**. A reader cannot tell `as_prompt_bytes` from a real function.

Before writing any of these, take the name from the source:

```bash
rg -n 'fn <exact_name>\b' crates/            # definition exists?
rg -n '<exact_name>\(' --include=*.rs crates/ | grep -v 'mod tests'   # production caller?
```

- **Quote the definition line into your reasoning before using the symbol.** If you
  cannot, the symbol is a hypothesis and the test is unbuildable.
- **A test that will not compile is a fabricated API, not a compile error to work
  around.** When the first build of a new test fails `cannot find function`, the
  finding is that you invented it — delete the test, do not stub the function to
  make it compile. A stub makes the fabrication permanent and green.
- **The same rule for a defect description.** "It renders list items as `yyyy`" is a
  claim about observed output. If you have not seen that output, you are describing
  a memory of a different bug. Open the artifact and quote the real line.
- **When you catch yourself doing it, say so in the report.** An agent that quietly
  deletes three invented tests reads as though it never made them, and the next
  session repeats the pattern.

### Verifying a deployed UI behind a login: build the asset URL from the manifest

A fingerprinted-asset check assumes you can read the served HTML to discover `?v=<hash>`.
When the page is login-gated, the unauthenticated fetch returns a **redirect**, not HTML:

```bash
curl -fsS "$EDGE/control/" | grep -oE 'admin\.js\?v=[a-z0-9]+'   # empty — page is a 303
```

That empty result is not a missing asset and not a broken deploy. Get the expected version
from the source manifest the build generated, then fetch the asset directly — asset routes
are usually public even when the page is not:

```bash
V=$(python3 -c "import json;print(json.load(open('crates/web/web/asset-versions.json'))['admin.js'])")
curl -fsS "$EDGE/admin.js?v=$V" | sha256sum
sha256sum crates/web/web/admin.js            # must match byte-for-byte
```

Then confirm the *fix* is present in the served bytes, not merely that a hash matched:
`grep -c '<new element id>'` >= 1 for the added control and for its handler hook. A hash
match proves the accepted candidate is being served; the marker proves the feature is in it.

## A hydration join is unverified until you compare it to the authoritative rows

Adding "read the real value from the authoritative store and merge it into the payload"
looks correct in review and passes every unit test, because the unit test builds its own
matching row. In production the join silently returns **null for every record** while the
data sits one table over — and the UI renders an empty field, which is indistinguishable
from "no value stored".

After wiring any cross-store read (SQLite presentation row ← Postgres/control-plane mapping,
cache ← source of truth, API response ← internal registry), verify in this order:

1. **Read the authoritative rows directly** and print the join key alongside the value.
2. **Fetch the endpoint the UI actually consumes** and compare field-by-field.
3. **Treat `null` where the source has a value as a defect in the join, not as absent data.**

The usual cause is a key-shape mismatch: the presentation row stores `host` and `port` as
separate fields while the authoritative row stores `address` as `host:port`, so
`map.get(&row.address)` never hits. Compare the same *shape*, not the same *name*:
normalize both sides (strip or append the port, lowercase the host) or build the lookup
from a key both sides genuinely share. Verify by printing a hit and a miss for the join —
a lookup that returns `None` for every row is broken even when it compiles and returns the
right type.

Corollary: when the fix is "show the authoritative value in the editor", the acceptance
test is an editor that *displays a live non-empty value for a record that has one*. Render
or query it with real data; a mocked payload with the field pre-filled proves only that the
form can render a string.

## A green gate cannot detect a feature that is simply ABSENT

Every gate in this skill tests something the artifact DOES. None of them can tell you the
artifact is missing work you believe is in it, because an absent feature answers nothing and
errors nowhere. Measured: two deploys passed `check` READY 11/11 and a 10/10 live eval, and
had replaced a binary carrying merged functionality with one compiled from a base **64 commits
behind** the default branch. Nothing failed. The missing work was not broken; it was gone.

So **provenance is its own claim, checked before the gates, not inferred from them**:

```bash
git fetch origin -q
git rev-list --count HEAD..origin/<default>   # 0, or you are not building today's code
sha256sum <artifact>                          # name the exact byte you deployed
```

- **A detached worktree or a long-lived local branch pins its creation commit.** Building
  from it ships that snapshot forever, silently. Cut from `origin/<default>` and re-check the
  count after any rebase or merge.
- **State the ref as a commit SHA in the report, and rebuild that SHA afterwards.** "Built
  from the repo" and "tests pass" are both compatible with an old tree, so neither is a
  provenance claim.
- **Use a second artifact as a free cross-check.** When a component you are NOT changing has
  an accepted deployed binary, rebuild it from the candidate ref and compare hashes: identical
  output proves the merged work for that component is physically present in the tree. A
  `--version` string cannot do this — it is compiled from a hand-edited constant and survives
the staleness.
- **A test count that MOVES between two builds of "the same" change is the tell.** 1,041 vs
  1,107 here, and the 66 extra were the merged tests that were absent from the wrong base.
  Quote the count, not just "all green".

### When a record blames an "external writer", check whether it was you

A durable record that attributes an unexplained change to an outside actor closes the
question, and closing it is exactly the harm. Before accepting that explanation, search your
own history for it: an earlier turn, a different branch, a worktree, a deploy from a stale
base. Measured here, a deployment record named an unknown external writer for a byte change
that was our own deploy an hour earlier — and the story suppressed the real finding (the
stale base) under a narrative that sounded like diligence.

- Treat "someone else changed this" as a LEAD to verify, never a conclusion to record.
- Write the mechanism with its evidence (hashes, PIDs, timestamps, refs), not a judgement
  about who. A future session reads the mechanism and can re-derive it; it cannot re-derive
  "external".
- If the honest answer is embarrassing, it is still the answer — and it is usually the one
  that exposes a live defect.

## Claim discipline

- Separate **verified** (with the command/output behind it) from **assumed**.
- **Never infer user intent or history from timestamps — verify or say unknown.**
- **Re-measure every figure at the moment you write it into a durable artifact.** A
  handoff document, README, or report outlives the session that produced it and is acted
  on by people who cannot check it. Numbers quoted from working memory drift within the
  same session — a binary size, a test count, a file count each move as work lands. Run
  the command again beside the claim.

  **A figure you cannot re-verify is deleted, not softened.** "The catalog test asserts 17
  but the server serves 18" read as a precise, load-bearing finding; the assertion no
  longer existed in a restructured module, so the row was removed rather than hedged. One
  confident wrong number in a 345-line document teaches the reader to distrust the other
  344, which is a far larger loss than the finding was worth. Say "could not verify" in
  the report if the omission matters, and leave it out of the artifact.
- Partial work is reported as partial ("tokens unified; layouts not yet"), never
  folded into a blanket "done".
- **Write the durable message from the diff you can grep, never from the plan you
  intended.** A commit message, changelog entry, or handoff note is the strongest
  claim you make — it outlives the session and the next reader has no reason to
  doubt it. Measured: a commit shipped describing a rate-limit UI fix that had
  never been written; `grep` for the error code in the client returned nothing.
  The claim was authored from intent, several steps before the code, and the code
  step was then skipped without the sentence being revisited.

  So before any durable artifact asserts a behaviour, grep the symbol that would
  implement it and paste the result into your reasoning:

  ```bash
  grep -n '<code-or-copy-this-commit-claims>' <changed-files>   # require >= 1 hit
  ```

  A zero-hit grep is the finding, not a formatting problem. When it happens after
  the message is already pushed, **fix the code and correct the record in a
  follow-up commit that names the earlier message as wrong** — do not silently
  amend, and do not leave a true-looking changelog over an absent feature. Saying
  "the previous commit's message claimed this; it did not" costs one line and
  restores the reader's ability to trust the rest.

  This is the durable-artifact form of the same defect as reporting an unexercised
  path as verified: both substitute a statement of intent for evidence, and both
  are read later by someone who cannot cheaply re-check.
- **A completeness or coverage number must be measured against the SOURCE, not
  against how much work the effort felt like.** When asked "is X fully ported /
  implemented / done", the honest number comes from counting the reference's own
  units — modules and lines in the upstream tree — and counting how many have a
  real counterpart. An agent that has just written 1,500 tested lines over many
  turns reliably believes it is nearly finished; the same session measured against
  the reference was 9%. Do the count before answering, print both numbers
  (`3 of 38 modules, ~9%`), and name the largest missing unit so the reader can
  judge the remainder. Never let "the tests pass" stand in for "the feature set
  is complete" — those are unrelated claims.
- **A failure report is not stale just because later work happened.** When a
  background job or worker notification reports a non-zero exit, verify the
  CURRENT state before dismissing it — re-run the failing gate. Calling a real
  failure "stale" without re-measuring is the same error as trusting a
  self-report: both substitute an assumption for evidence. If it did fail, say so
  and fix it; if the fix already landed, quote the passing run that superseded it.
- **When an earlier claim proves wrong, retract it explicitly.**
- **Never report a sensory property you have no channel to observe.** You cannot
  hear generated audio, see an image you did not load, or feel a device. "The
  audio sounds correct", "the voice came through as intended", "the render looks
  right" are unverifiable claims, not observations — inferring them from a
  successful tool result is fabrication even when the inference is plausible.
  State what the tool returned (path, size, duration, MIME type, exit status),
  name the assumption explicitly, and hand the judgement to the user, who is the
  only one with the sense in question. Where the artifact does need your eyes,
  load it with the vision tool first; where no such tool exists, say so.
- **Answer in the user's language, every turn.** Do not drift into another
  language for narration, headings, or commentary mid-session — including after
  emitting a non-English payload such as a localized voice clip. A reply in the
  wrong language is a correctness failure the user has to stop and correct, so
  hold the session's language unless the user changes it.

  **A model or provider switch mid-session is the usual trigger, and it is not a
  licence to drift.** When the runtime reports a new model, keep writing in the
  language the conversation has been using; switching providers does not switch
  the audience. Two drifts in one session produced a direct complaint, and each
  reply that followed spent the owner's attention on the drift instead of the
  work. If a drift does happen, treat the artifact question as the owner's real
  concern: scan the diff and the rendered output for the wrong script and quote
  the counts (`zero non-Latin characters in the diff and the served page`), and
  exclude binary assets from that scan since a font or image matching a character
  range is a byte coincidence, not contamination.
- **A delegated agent's report is a claim, not evidence.** When an external
  coding CLI (Grok Build, Claude Code, Codex, OpenCode) wrote the diff, run its
  tests and one independent probe yourself before relaying results; if its run
  was killed mid-flight, re-run the affected tests first — the tree may hold
  partial work.

  **A diagnostic report that PRESCRIBES a data change is the most dangerous form,
  and its diagnosis gets verified before the change is applied.** The report's
  reasoning can be sound while its premises are stale, and the prescribed value can
  be wrong in a way that destroys working state. Measured: a fix report concluded a
  tool could not reach a server "because its row has no `pterodactyl_server_id`" and
  asked for that field to be set to a specific panel id. Checking the live row first
  showed the field was already set — to a *different*, working id — and that the
  prescribed id matched nothing anywhere in the system. Applying the fix as written
  would have replaced a working link with a broken one while reporting success.

  So before executing any prescribed change:

  1. **Read the current value of every field the report claims is missing or
     wrong.** "Is absent" and "I could not read it" are different findings, and the
     second one is common.
  2. **Search the tree and the data for the prescribed value.** A value that appears
     nowhere is a hypothesis, not an identifier.
  3. **Confirm the report's own reproduction, if it gave one.** When the reported
     symptom does not reproduce on the current state, the cause was fixed or was
     never what the report thought.
  4. **Say which of the report's claims did not survive**, with the evidence, and
     fix the real cause. Silently fixing something else leaves the reporter's model
     wrong and the next report will repeat it.

  A report is most likely to be wrong about *why* precisely when it was written by
  something that could not read the failing layer — an agent that sees only the error
  string will name the field the error message happens to mention.
- **Re-run a delegated suite twice, on a clean process.** One green run proves
  nothing about repeatability. Suites that hardcode fixture credentials or row
  IDs against a durable store pass on the first run and fail every run after,
  because the fixture now exists; generate unique per-run identifiers instead.
  A suite whose assertion window is shorter than the behaviour it waits on is
  flaky by construction — read the implementation's constant and bound the
  window by it. Report which failure mode you found, and whether it was a test
  bug or a real defect, rather than collapsing both into "tests failed".

## Evidence has a timestamp

State that describes a machine, a service, or a config file is evidence of the moment it
was read — nothing more. Two consequences, both of which cost real time:

### A live fact's answer carries its retrieval, not just its value

Facts that change without your code changing — who holds an office, which version a service
runs, a price, a quota, a player count — are indistinguishable in prose from recollection once
stated. "X is Y" reads the same whether it came from a fetch this turn or from training data, so
the reader has to ask "did you check?" before they can price the claim at all.

- **Check before answering, and put the check in the answer:** local date/time, the sources
  fetched, and the exact line quoted. One line of provenance costs less than the challenge it
  prevents.
- **Memory supplies the query, never the verdict.** Use it to know what to fetch and where;
  state the value only from the fetch.
- **If you cannot retrieve, date the recollection and call it unverified.** A stale fact
  labelled stale is usable; a stale fact presented as current is a fabrication in shape.
- **Do not add provenance only after being challenged.** A follow-up evidence block reads as
  reconstruction, and the first answer has already been discounted.

- **Capture the before-state BEFORE you change it, and keep it.** When a fix rests on a
diagnosis ("X was blocking Y"), record the value and the time you read it — registry
value, service state, process list, raw refusal output — in the same turn you make the
change. Anyone who re-measures afterwards is reading the post-change world and will
report "no problem", which is *not* a refutation of the pre-change diagnosis and must not
be accepted as one. When you present both readings, give the time and the direction of
the change.
- **Ask a reviewer with a contradicting reading for its timestamp.** "The control is
already off", "the binary already runs", "the port is already listening" are all equally
consistent with a fix that worked. Separate *observed-was-broken* from
*observed-is-fine-now* by demanding the earlier reading, not by re-measuring harder.

A toggle you flipped, an ACL you repaired, a service you started: each one makes the
machine testify for the new state. Whoever argues that your diagnosis was wrong is very
often arguing from your own footprint.

Corollary for your report: when your own evidence is weak (a status you read through a
pipeline, a loader that reported success), retract it explicitly and say which claim it
was propping up — a withdrawn data point costs nothing, a defended one costs credibility.

## Your own verification harness lies in three predictable ways

A harness that reports PASS/FAIL is itself an artifact that needs checking. All three
of these produce a confident, wrong verdict while every command involved "worked".

1. **An exit status captured after a pipe belongs to the last command in the pipe, not
the one you meant to test.** `cmd ... | tail -5; echo $?` reports `tail`'s status,
which is almost always 0 — so a check that genuinely failed reads as a clean pass.
Redirect to a file and read the status on the next line instead:

```bash
cmd > /tmp/out 2>&1
RC=$?
printf 'EXIT=%s\n' "$RC"; tail -10 /tmp/out
```

Never report an exit code you took from `$?` while a pipe was the previous command,
and if you already reported one, retract it and re-measure — a status that came from
the wrong process is not weaker evidence, it is no evidence.

2. **Judging a check by grepping its output for a word produces false positives.** A
`grep -iE 'error|fail|damag'` over combined output matches the word inside an unrelated
traceback, a permission warning, or a progress line. In one case a mutation step had
silently failed with a `PermissionError`, and the harness still printed its success
marker because the traceback contained the word "error". **Judge a check by its exit
status, and grep only to summarise for a human.**

   **On Windows/MSYS, a `C:/...` path is not a safe positional argument to GNU `tar`.**
   `tar -cf C:/Users/.../x.tar .` fails with `tar: Cannot connect to C: resolve failed`
   because tar reads `host:path` as a *remote* archive spec and tries to reach host `C`.
   The command exits 128, no archive is written, and every downstream gate then runs
   against a missing or stale file while reporting plausible-looking nothing. Use
   `git archive --format=tar HEAD -o <path>` for tracked trees (it takes a plain path),
   or write to a relative path after `cd`, and verify the archive exists with `ls -l`
   before copying it. The same `host:path` parsing affects `rsync` and `scp` source
   arguments; `git commit -F C:/...` is fine because git takes a path, not a remote spec.

**A zero is only evidence if the detector was capable of a one.** Before reporting absence —
"the file lacks the fix", "no such record exists", "the pattern never appears" — re-run the
search in a form that cannot be misused and compare the two. `grep 'a|b'` treats `|` as a
literal, so it searches for a 9-character string and returns 0 on a file that contains both
alternatives; `grep -E 'a|b'` or `grep -e a -e b` returns them. The same class: an anchored or
escaped pattern, a case-sensitivity difference between the two sides of a comparison, a search
run against the wrong tree, a `find` whose `-prune` swallowed the answer, a file filter that
excluded the very file you ruled out. State the invocation AND what it would have matched had
the thing been present. An absence claim from an unvalidated invocation is not weaker evidence
— it is no evidence, and it will be used to overwrite a correct conclusion.

**Never declare a feature missing because one grep for its name found nothing.** A module is
named after its concept, its type, or neither — `scheduler.rs` exists, `cron.rs` does not, and
a search for `cron` in a codebase that implements scheduled jobs returns only a config flag.
Reporting "scheduling is absent" from that search is a false negative that a reader cannot
distinguish from a real gap, and it costs the credibility of every other finding in the same
report. Before any absence claim about a capability, take all three of:

```bash
ls crates/*/src/ | sort                       # every module by name
rg -l '<Concept>' crates/*/src/               # the concept anywhere, not a filename
rg -n 'fn (register|tick|schedule)\b' crates/ # the operations, not the noun
```

Then read the module you found and trace whether a production caller reaches it. "No module
named after the concept" and "no module implements the operation" are different findings and
only the second one is a gap; the first is a naming mismatch you were about to publish.

**Never conclude a feature is unwired from a search for the caller name you invented.**
Finding the symbol in one file and then grepping for callers of a method name *you guessed*
returns zero for a fully-wired feature, and the zero reads exactly like a real gap. Measured
twice in one session: `ClickEvent` was present and genuinely wired, but the caller search used
`stylize(` when the real method was `interactive(` — so two shipped features were reported as
"still open" to the owner, who had to correct it. Then the correction itself was made from a
file-count grep rather than reading the call site.

```bash
# WRONG - the name is your hypothesis, and zero means nothing
grep -rn 'stylize(' --include=*.java src/ | wc -l     # 0

# RIGHT - read the defining method, then search for its ACTUAL name
grep -n 'static.*Component.*hover' src/ChatRenderer.java   # -> interactive(theme, role, ...)
grep -rn 'interactive(' src/ --include=*.java | grep -v 'public static'
```

Rules that prevent it:

- **Take the caller name from the definition, never from memory or intent.** Open the method
  that consumes the symbol, read its real signature, then search that exact string.
- **A file count is not a wiring check.** `grep -l` returning one file proves the symbol exists
  somewhere. Wiring is "a production call site passes real arguments to it" — read that line.
- **When publishing an open/closed list, re-verify each item in the same turn as the publish.**
  A status list assembled from earlier reasoning drifts as work lands, and a public page is
  the worst place to be wrong: the owner reads it, acts on it, then reports a bug that is not
  one. Verify against the tree immediately before writing counts.
- **A grep that hit a nonexistent path returns silence plus an error, and silence is not
  absence.** In a multi-path `grep -rln pattern a/ b/`, a missing `b/` contributes nothing and
  the single hit from `a/` looks like a complete answer. Check the path exists first, or grep
  from a root you have confirmed.

The same applies to enumerating what a system *has*: a capability inventory built from
`grep '<feature_word>'` reports the words the author chose, not the features the system
implements. Prefer structural evidence — the module list, the route table, the tool registry,
and the caller of each — over lexical evidence.

3. **Prove the precondition actually happened; do not infer it from the verdict.** A
detector cannot validate a mutation that never occurred. When a test corrupts, edits,
deletes, or writes something and then checks that the result was detected, hash the
target before and after and assert it changed. A "tamper detected" result is
meaningless if the tamper no-op'd — and a detector that read the wrong file, or an
unwritable one, will still report success.

   **A mutation script's own success message is not evidence the mutation landed.**
   Two shapes, both observed in one session on the same file:

   - **CRLF files silently defeat `\n`-anchored replacements.** A repo whose files
     use CRLF makes `src.replace("...;\n", "")` match nothing. The script still
     prints "removed 4 guard calls" because the count came from a separate
     `count()`/`findall()` that did not include the newline — so the reported
     number and the actual edit disagree. The "negative control" then passes on
     the *fixed* code and looks like proof the fix was unnecessary. Use `\r?\n`
     (or `re.sub` with `\r?\n`), or normalize line endings first, and re-read the
     file to confirm the change is present before running the test.
   - **A count taken from the same pattern as the edit must be taken after the
     write.** Assert on the post-state read back from disk (`grep` the file), not
     on a variable computed before the write.

   The general rule: for any scripted edit whose purpose is to *prove* something
   by absence, verify the absence independently — `grep -c <removed-pattern>
   <file>` returning 0 — before trusting the result that follows.

   **A build tool's "up to date" check reports the PREVIOUS run's verdict on your mutated tree.**
   A mutation whose inputs live outside the build module — a doc file, a config, a fixture the
   task does not declare — leaves the task UP-TO-DATE, so the harness prints the last result it
   computed and your deleted line reads as PASS. A gate proven this way is worse than no gate:
   it will report green forever, including over the real drift it exists to catch. Force the
   rerun (`--rerun-tasks` on Gradle, `--rerun-tasks`-equivalent elsewhere, or touch a declared
   input) and require the mutated tree to FAIL before believing the unmutated tree passes.

   **A mutation that passes clean does not mean the code is redundant. It often
   means the test never called the code.** The cases above are mutations that
   never landed; this is the opposite and it is more dangerous because it looks
   like a successful control. The test seam re-implemented the behaviour under
   test instead of importing it, so swapping the real implementation for a wrong
   one changed nothing the test could observe: measured, replacing an
   append-to-prompt with replace-the-prompt left all nine tests green, because
   the test-facing helper had its own copy of the composition.

   - **Any test-facing projection must delegate to the shipped function.** A
     probe that re-derives the value is a second implementation with no
     compiler-enforced link; both drift freely and the test certifies behaviour
     it never executed.
   - **When a mutation passes clean, suspect the seam before the test.** Confirm
     with a one-line trace: change the real implementation to return a constant
     and check whether the test's expected value moves. If it does not, nothing
     is wired.
   - **After wiring the seam, re-run the same mutation and require a named
     failing assertion** (`voice mode dropped an operating rule: …`, `test result:
     FAILED`), then restore and re-verify green. A control you have only ever
     seen fail *or* only ever seen pass is half an experiment.

   **A mutation that does not compile proves nothing, and its exit code is
   identical to a caught mutation.** Both surface as a non-zero test run, so read
   the log rather than the status: a caught mutation prints `test result: FAILED`
   with named failing tests; a void one prints `error[E0560]` / `could not
   compile`. Only the first is evidence. Two of three mutations written in one
   session were void for exactly this reason — one returned a struct whose fields
   were guessed, the other edited the file it *assumed* held the logic while the
   implementation sat in a neighbouring module, so the "mutation" was dead code
   and the suite passed clean. Before running a mutation: `grep -rn 'fn <name>'
   --include=*.rs crates/` and confirm the file you are about to edit defines it,
   then read the struct/return type you construct. After restoring, re-run the
   same test and see it pass — a mutation you cannot show both ways is not a
   control.

   **A relative `cp` back from `/tmp` restores nothing when the shell's cwd has
   moved, and the file stays MUTATED.** Measured twice in one session: the mutation
   ran, its test correctly failed, and the restore copy targeted a path relative to
   a directory the earlier `cd` had already changed, so `cp` reported
   `No such file or directory`, the mutated source stayed on disk, and the next
   gate ran against deliberately-broken code while the summary said "restored".
   Two habits make this impossible rather than unlikely:

   - **Restore with an absolute path, then assert the restore landed** by grepping
     for the fixed construct (`grep -c '<fixed>' <abs-path>` must be >= 1) and
     re-running the gate green. A restore you did not read back is a hope.
   - **Never `cd` between the mutate and the restore** in one command. Do the
     mutation, the failing run, the restore and the passing run as separate calls,
     each opening with its own absolute path. A chained one-liner that changes
     directory mid-way is exactly how the wrong relative path appears.

   A mutate/restore pair is an experiment with a required ending: the artifact must
   be back in its fixed state and proven so, or the evidence for everything that
   follows is contaminated.

   **A script that exists to INSPECT a file must never write to it.** Measured: a
   helper was written to locate an insertion region and report the offsets so a
   patch could be applied — and it ended with `path.write_text("PLACEHOLDER")` to
   "reset" the target first. Running it destroyed several hundred lines of hand-
   written code, and the backup habit below is the only reason it was recoverable
   without redoing the work. Read and compute in one pass, write in a separate
   call, and never let an exploratory script hold a write handle to a file you
   did not just copy.

   **Copy before EVERY scripted edit, not just before a mutation test.**
   `cp <abs-path> /tmp/<name>-good.<ext>` costs nothing and converts a lost file
   into a one-line restore. Before scripting a multi-hunk splice into a large
   file, prefer the structured patch tool over `read_text`/`replace`/
   `write_text` — the patch tool fails loudly when its anchor does not match,
   whereas a script that finds `-1` or an unexpected region writes a truncated or
   corrupted result and reports success. When the splice is genuinely easier
   scripted, assert the file length grew/shrank by roughly the expected amount
   before considering it done.

The same shape applies to any agent-authored check: an assertion that the artifact is
absent, unchanged, or non-empty must be paired with evidence that the operation which
was supposed to produce that state actually ran.

### Triage a red suite before you call it a defect

A failing gate has two possible causes — a real defect in the candidate, or a
precondition your runner did not satisfy — and they are distinguishable in one read. Do
the read before re-running, and certainly before reporting.

- **Read the panic line, not the summary.** `test result: FAILED. 0 passed; 4 failed`
  where every failure sits on the same fixture line is a harness refusal, not four bugs.
  The panic text usually names its own precondition
  (`PEER_SHARING_TEST_ROOT must name a directory inside managed scratch`).
- **A precondition can be chained.** Setting the variable named by the first panic may
  expose a second assertion on the very next line. Treat each new panic as new
  information and re-read; do not conclude the first fix failed.
- **A suite that reports `0 passed` made no claim about the code.** Passing zero tests
  and failing zero are the same evidence value. Either make the tests execute, or state
  plainly that the gate is unexercised — never report it as green.
- **Report the totals you actually measured.** Split suites mean the number that matters
  is the sum across them (`61 suites, 2184 passed, 0 failed, 0 errors`), parsed from the
  per-suite summary lines. A single `test result: ok` line is one suite, not the run.
- **Distinguish a compiler crash from a lint finding.** A clippy or rustc invocation
  that dies with `signal: 11, SIGSEGV` or `could not compile <crate> (lib test)` produced
  no verdict; re-run it in isolation before treating it as a findings list. A crash that
  does not reproduce on a serial re-run was an environment artifact, and saying so is
  correct — but only after the re-run.

**Then write the command down, because prose about a gate is not a gate.** A release or
readiness document that *describes* required environment variables in a paragraph leaves the
next reviewer to reconstruct a command from the text, and the natural reconstruction — run
the bare tool — produces failures that look exactly like defects. Measured: two suites failed
on the documentation's own described gate (24 tests panicking for an unset build-directory
variable, 4 for an unset fixture root that spawns a headless server) while a correct
invocation passed every one.

So a gate section ships a copy-pasteable block, not a description:

```sh
export CARGO_TARGET_DIR=$PWD/.scratch/target
export <SUITE_ROOT>=$PWD/.scratch/<fixture>
export <PRIVATE_TMP_FLAG>=1          # when a suite spawns a display server
cargo test --workspace
```

And record the two consequences a reader would otherwise misdiagnose:

- **Name the variable that a deployment conventionally unsets.** `unset CARGO_TARGET_DIR`
  is the *right* thing before a release build, and it is precisely what makes a suite that
  refuses to create directories under `/tmp` panic. Both rules are correct and they
  collide, so the document must say so or every future reviewer hits the collision.
- **Name a known single-test flake and its signature.** One test failing under a full
  parallel workspace run and passing alone in seconds is a teardown race under load, not a
  regression. State the failure text to expect and the solo re-run that settles it, so the
  next person does not spend a cycle chasing it.

7. **A comparison reporting MISMATCH on identical values is a harness bug, not a
finding.** GNU coreutils escapes the output line when the FILE NAME needs quoting — a
Windows path containing backslashes does — so `sha256sum 'C:\Users\x\file'` prints
`\<digest>  <name>` and `[ "$local" = "$remote" ]` fails while the two digests are
byte-identical. Compare a value that cannot carry the filename: `sha256sum < file` emits
the bare digest. Before reporting an integrity failure, print both digests side by side —
an integrity verdict from a string comparison you never eyeballed is not evidence.

5. **A fixture that cannot reach the boundary asserts nothing.** When a check is
about a threshold — output longer than N, a timeout, a retry count, a rate limit —
the input must be built to EXCEED it. A "long reply is split" test whose fixture was
1020 characters against a 1900 limit passed its "split into multiple chunks"
assertion by never splitting at all, and only a printed input length made the gap
visible. Same class: a fixed-timeout test shorter than the real backoff, a
pagination test with fewer rows than one page, a cache test that never evicts.

Always print the measured quantity next to the threshold (`input=1020 limit=1900`,
`elapsed=0.4s budget=30s`) so an undersized fixture is obvious in the output rather
than hidden behind a green check. Building the fixture to just under the boundary is
the reliable way to get a check that reports PASS while exercising nothing.

4. **A contradiction between two of your own observations is a finding, not a
   glitch to reason past.** When a printout shows a string that a test says is
   absent, or a check reports PASS while the artifact is visibly wrong, the
   instinct is to explain it away. Do not. Dump the raw substrate — for text, the
   codepoints:

```python
for i, ch in enumerate(s):
    if ord(ch) > 127:
        print(i, repr(ch), f"U+{ord(ch):04X}", unicodedata.name(ch, "?"))
```

   Characters that LOOK identical can be different codepoints: a fullwidth `｜`
   (U+FF5C) is not `|` (U+007C), a Cyrillic `а` is not Latin `a`, and a zero-width
   space is invisible in every rendering. Two observations disagreeing is the
   cheapest available signal that reality is not what the display suggests, and it
   is exactly how a filter bypass that defeats every pattern-match was found — the
   substring test said absent, `repr()` showed it present.

   Corollary: never conclude "the code is wrong" from a mismatch before checking
   that the DATA is what you think it is. A validator that rejects a value it
   cannot match may be reading a different (or later-emptied) variable, and the
   detector that looks broken is often right.

6. **A checker laxer than the thing it checks reports PASS on a real failure.**
   When your harness re-implements the logic it is validating instead of importing
   it, the two drift and the harness gets WEAKER — so it certifies artifacts that
   are still broken. Measured: a live-review harness with its own regexes printed
   `VERDICT: CLEAN` for a reply containing `relics-1.20.1-0.8.0.13`, a jar filename
   that did reach users; the shipped filter's pattern was anchored differently and
   missed it too, and nothing compared the two.

   Two rules, and both are needed:

   - **Export one detector from the module that owns the filter**, and make every
     test and harness judge with THAT. A duplicate in a test can only drift laxer.
   - **Assert the invariant, not your expectations.** For every real input:
     `filter(x)` then `detect(result)` must be EMPTY. Hand-written
     `expect_absent`/`expect_present` lists silently skip the case you never
     imagined — the invariant does not. Pair it with a negation control (feed the
     raw known-bad value to the detector) so the test cannot be vacuous.

   Narrowing or widening a filter is a regression risk in BOTH directions: fix one
   leak by relaxing a pattern and you can start stripping legitimate content
   (here, an actionable version number — `\d+.\d+.\d+` also matches it). Re-run the
   full corpus INCLUDING the clean controls after any rule change; the consistency
   test caught that regression, not the targeted one.

## A claimed security boundary is unproven until a hostile payload is refused

"This input is data, never code" is a claim about an attack, so only an attack tests it.
A validator that refuses *keys* does not thereby refuse *values*, and that gap is the
common shape: a spec validator rejected `innerHTML`, `script`, `__proto__` anywhere in a
key position and passed every unit test, while a table cell holding
`<img src=x onerror=...>` sailed through — the string never appeared as a key. The doc
comment asserting "no downstream renderer has to sanitise" was false, and only a
purpose-built hostile payload showed it.

Rules for any boundary you are about to claim:

- **Write the attack before writing the claim.** Encode the payload in the shape a real
  consumer would receive it, in every leaf position the format allows (table cell, chart
  label, node name, image data), and assert refusal. A test that only plants the token in
  the position you happened to think of proves nothing about the others.
- **A negative control proves the detector can fire.** Include a benign string that
  resembles the attack — `use <1% of budget` — and require it to pass, so the rule cannot
  silently over-reject real prose. Both directions, or the test is vacuous.
- **A closed key set is not a schema.** Listing permitted keys constrains structure, not
  leaf types or leaf content. If the claim is "a client can render this without
  sanitising", the claim needs per-leaf validation (type, length, charset), not a
  forbidden-name list.
- **State the claim at the strength you tested.** "Markup in spec leaves is refused" and
  "no renderer needs to sanitise" are different assertions; only report the first after
  testing leaves.

## A coverage test that hand-builds the expected set cannot detect a new member

A schema/list coverage test that manually constructs the variants it expects — then asserts
the schema lists exactly those — passes forever and certifies nothing. When a new variant
was added to the enum, the published schema still listed seven kinds and the test still
constructed the same seven, so it went green while being wrong.

The fix is a test derived from the source of truth, not restated beside it: iterate the
enum's variants, assert each `kind()` appears in the schema, and assert the counts match so
adding a variant without updating the schema fails the suite.

**The same applies to PUBLISHED reference material, and it is the case most often missed.**
A docs page listing the tokens, action types, config keys, or event kinds an operator can type
is a hand-maintained copy of an enum, and it drifts the moment the enum grows. Then the
release ships a capability whose filter the docs never mention, and the operator greps the
reference, finds nothing, and concludes the feature is absent — which is worse than the
feature not existing, because the log looks empty rather than limited.

Gate it by parsing the doc's own table and comparing it to the enum: every variant's token
must appear, and any stated count must equal `values().length`. Two scoping rules make the
gate honest — parse the table rather than grepping whole prose (a token mentioned in a
sentence proves nothing about the reference table), and SKIP cleanly when the docs checkout
is absent so the guard does not break a build on a machine that only has the code. Note what
it does not cover: prose counts inside sentences stay unchecked, so the tables are the part
to automate and the sentences the part to re-read. Apply the same rule to any
enumerated surface — event kinds, route tables, error codes, migration lists, capability
matrices. **If you find yourself typing the members into the test by hand, stop: the test
is now a copy that can drift, and drift is exactly what it was supposed to catch.**

The inverse also holds: adding a variant to a closed enum is a compile-time event across
the workspace. Let the compiler enumerate the match sites (`cargo check`, `tsc`) rather
than grepping for the ones you remember — every exhaustive match is a consumer that must
decide what the new variant means, and a wildcard arm that swallows it is a decision too.

### Adding a struct field is a workspace-wide compile event — find every site first

A new field on a struct breaks every hand-built literal of that struct, and the compiler
reports **one missing field per build**. Fix only what the error names and you spend one
full build cycle per remaining site: measured, a two-field addition broke **47** literals
across six crates and two test trees, and the naive loop would have been 47 compiles.

Before building, enumerate the sites and patch them all at once:

```bash
grep -rn '\bTheStructName {' --include=*.rs crates/ | grep -v 'pub struct'
```

Then classify them, because they are not all literals:

- **Real literals** ending in the struct's last field — patch every one.
- **Struct-update syntax** (`..Default::default()`, `..existing`) needs no change; adding
  the field is safe there. Do not patch these or you duplicate the field.
- **Constructor calls** (`TheStruct::from_env()`, `::new()`) are *not* literals. A
  brace-matching script that injects fields into "the block" will happily dump them into
  a function body after the call and produce `expected ';'`. Match on the literal
  pattern, not on a nearby brace.

The same rule applies to adding an enum variant with exhaustive matches, a required
parameter, or a new trait method: **one compiler error is a sample of the sites, never the
set.** Enumerate first, patch once, then build. And after scripting the patch, re-read the
diff for double-insertions before compiling — a hand-patched site plus a script that also
matched it yields `field specified more than once`, which is another wasted cycle.

### A suite run against a stateful server that earlier runs already drained reports false failures

When the thing under test owns durable state — a save file, a wallet, a pool of
slots, an inventory — a second run starts from the first run's aftermath and fails
for reasons that have nothing to do with the code. Measured: a 44-check harness
reported "no free oven deck", "no plot assigned", a negative vault balance, and a
stalled AI, all of which were simply the residue of the previous run. The product was
fine; the test environment was spent.

- **Reset the state before a run you intend to cite.** Delete the save file, restart
the process, or give each run a unique namespace — and say in the report that you did.
- **Read the obvious canaries first when a run fails broadly**: a negative currency
  balance, "all slots occupied", a counter that should start at zero. Broad failure
  across unrelated assertions is an environment signal, not N findings.
- **Assert relative to a baseline you observed**, not to a fresh-install constant. A
  suite that hardcodes `players == 1` fails the moment a leftover client is still
  attached; assert that the new id is present and that counts are consistent instead.
- **Do not call an old result "stale" without re-running.** If a background job or a
  superseded run reports failure, re-execute the gate on clean state before dismissing
  it — and if it was already fixed, quote the passing run that superseded it.

## A gate can be green, red, or blind — and the last two look the same at first glance

Three distinct ways a check reports something untrue about the tree it claims to read.
All three were live in one repository's own doc checkers, and all three read at first
sight as "the tree is fine" or "the docs are stale".

**1. A checker that reads ONE file after the code moved to another reports red on a
correct tree.** A panel counter scanned `zeon.html` while the console had moved to
`zeon-console-host.html`; it saw 17 registers against a documented 22 and called the
README wrong. When a checker and a document disagree, measure the ground truth by hand
before trusting either — the checker's own scope is a hypothesis, not a floor.

**2. A checker that reads ONE module misses every route a sibling module answers.** A
route checker scanned only `service.rs` and declared `/api/docs`, `/api/peer-sharing/*`
and `/api/sheets/` unserved — all of which live in `office_routes.rs`,
`peer_sharing.rs` and prefix routers. Scan the whole source directory (minus `_tests`),
and teach the scan the shapes a route is declared in: match arms, `path == p` tests, and
`starts_with`/`strip_prefix` prefix routers (recorded as **prefixes**, so a client path
beneath one passes).

**4. A syntax validator's OK says nothing about semantics.** `validate` / `lint` /
`configtest` / `--check` overwhelmingly answer "does this PARSE", not "does this
classify traffic correctly". A rule set can validate clean and still route everything to
the origin, because the wildcard was one character too wide.

So for any router/firewall/proxy/ACL config, the validator is step one and the **rule
test** is step two. Most of these tools ship a resolver that answers "which rule matches
this input" — use it per URL/path with real values:

```bash
cloudflared tunnel --config <f> ingress validate                      # parses only
cloudflared tunnel --config <f> ingress rule https://host/allowed    # -> origin
cloudflared tunnel --config <f> ingress rule https://host/secret     # -> http_status:404
```

Then gate the NEGATIVE inputs as hard as the positive ones. The negative row is the one
that fails open: a path allowlist that admits a sibling endpoint (a ticket minter, an
uploader, a jobs API) passes every positive check, and only a deliberately-denied URL
shows it. Enumerate the sibling routes from the origin's own route table rather than
from the routes you happened to think of.

**5. A gate script you have only ever seen pass is half an experiment.** Before trusting
a PASS/FAIL harness you just wrote, run it against a state that MUST fail and require the
failure: point it at a closed port, an absent credential, an empty fixture. A harness
that exits 0 because its check silently no-ops (a `curl` that connected to nothing, a
`grep` over a missing file) reports safety it never measured. Record both readings —
"blocked when absent, PASS when present" — because only the pair is evidence.

Make the two failure modes distinguishable by exit code: absent precondition → `2`
(BLOCKED, do not interpret), check failed → `1`, all passed → `0`. A single `1` flattens
"I could not test" into "the thing is broken" and invites the wrong next step.

**3. An assertion on a TOTAL cannot tell a correct counter from a blind one.** The
mutation control that was supposed to prove the counter could see non-trio files still
passed when the counter was blinded: the total simply dropped and the assertion —
"README and code disagree" — fired for the wrong reason. When a check compares two
numbers, mutate the *reach* of the measurement, not its result, and **assert on the
measured SET** (`counted ids must contain <the members that live outside the default
scope>`) rather than on the count. Prove it by blinding the detector to those files and
requiring your new assertion to go red.

A stale self-test and a stale checker are the same defect: both keep asserting a shape
the tree no longer has. Check them against an older commit (`git worktree add --detach
<old>`) before blaming your own change — a red self-test that is red at an unrelated
older commit is pre-existing, and saying so is part of the fix.

## A registered capability is not a wired one

Registration is not wiring, and the difference is invisible to a unit suite. A tool,
route, handler or adapter can sit in the registry with a passing test for every branch of
its own logic while **no production code ever binds it to the thing it needs** — the
registry installs the `unconfigured()` variant, and the only `bound()` calls in the tree
are inside test modules. Every test passes, the capability is documented, and every real
call fails.

Detection is one grep, and it must exclude tests:

```bash
# every call site of the binding, then check whether any is production code
grep -rn '::bound(\|bind_\|with_sink\|attach_' --include=*.rs crates/ \
  | grep -v -e 'mod tests' -e 'cfg(test)' -e '/tests/'
```

An empty result means the feature exists only in tests. Pair it with the inverse check —
grep the registry for the `unconfigured()` construction — because "registered" is exactly
what made the gap look like completion.

Corollary: a test that constructs the wired object by hand proves the wiring is
*possible*, not that it is *done*. When a feature's only coverage builds its own
collaborator, the production seam is untested by construction — say so, and add a test
that reaches the object the way production obtains it (through the registry or the
server's construction path).

### Compare a producer's cap with its transport's cap

Two layers that both bound payload size will disagree, and the disagreement is a silent
drop, not an error. Measured: a tool validated specs up to 256 KiB while the event stream
rejected any serialized event over 64 KiB — so the tool approved panels that could never
be delivered, and nothing failed until an operator noticed a window that never opened.

- **Print both numbers side by side and reconcile them in one place.** Either lower the
  producer to fit inside the transport including encoding overhead (JSON escaping, base64
  expansion), or raise the transport cap for that payload class with a comment saying why
  it may exceed the default.
- **Do not leave the producer more permissive than the transport.** A limit that only
  bites downstream converts a validation success into an invisible loss, which reads as a
  rendering bug rather than a contract bug.
- **The same shape applies to counts:** a per-item cap and an aggregate cap, or a
  per-request limit and a per-session budget, must be checked together. State which cap
  actually governs.

## A check that cannot run is not a check that passed

When a gate announces "0 errors" but the command before it **timed out**, the zero was
counted over an empty stream. Same family as `grep -c` on a missing file: an absence
derived from no input at all.

```bash
timeout 200 cargo check 2>&1 | grep -cE '^error'   # prints 0 whether clean OR killed
```

Bound the gate generously enough that finishing early returns early (most tools do), read
the tool's own terminal line (`Finished … in 0.28s`), and treat a timeout as `UNKNOWN`
rather than as a pass. Never report a count you did not see a completion line for.

## A slow build is usually the host, not the compiler

A release build that normally takes ~90 s ran for **over an hour**. Two rounds of
suspicion at the compiler were wasted before checking the machine.

- **Read load before re-running anything.** `cat /proc/loadavg` and `ps -eo
pid,pcpu,etime,cmd --sort=-pcpu | head` answer it in one call. Load **17 on 4 cores** was
the cause; the build had been starved, not broken.
- **Look for your own debris first.** Long-lived headless browser processes from earlier
review or screenshot work — several of them GPU processes — were consuming ~200 % CPU and
had been alive for a day. They are invisible to `pgrep` by feature name but obvious in a
CPU-sorted `ps`.
- **Kill by resolved PID, never by a pattern your own command line contains** (see the
self-match note in the delegation skill). Collect PIDs from a bracket-escaped `ps`/`pgrep`
first, then `kill` the numbers in a separate call.
- **Confirm the symptom disappears**: load drops, and the artifact's mtime finally moves.
  Re-run the cheap currency check (`cargo build … | tail -1` returning `Finished in 0.2s`)
  to prove the artifact matches the tree.
- **Clean up what you spawned.** A headless browser used for a review is debris the moment
the review ends; leaving it running taxes every later build on the same host.

## Data can be correct end-to-end and still never reach the screen

A field that exists in the source file, is served correctly over HTTP, and is
absent from the rendered page is a **wiring** bug, not a missing-asset or
content bug. The usual mechanism is a server-side field whitelist: a serializer
(e.g. a `strip()`/`viewFor()` that builds the per-client payload) copies an
explicit list of keys, and any field added later to the source data is silently
dropped before the client ever sees it. Symptom: the UI renders a placeholder
for data you can `curl` successfully.

Diagnose in this order, and do not skip step 1 — it distinguishes the two cases
in one command:

1. **Fetch the payload the client actually receives**, not the source file.
   Compare the key list against the source. A field present on disk but missing
   from the API response localises the bug to the serializer immediately.
2. If the field *is* in the payload, inspect the client's render path for the
   element that consumes it.

When adding any new displayable field to source data, grep every serializer and
whitelist between the store and the UI, and carry the field through each one.
Also check the instantiation/constructor hop: a model built by copying explicit
fields will drop it even when the serializer is correct.

## Judge an owner-facing UI against the owner's standard, not your own

A functional-but-unstyled interface is not a neutral starting point for an owner
who asked for a product; "it works" and "it looks finished" are different bars
and only the second one ships. Before reporting UI work done:

- **Load the render and look at it** (screenshot, then the vision tool) at the
  viewport the owner will use. Reading the DOM text confirms structure, not
  appearance — a page can pass every text assertion and still be a wireframe.
  A headless screenshot request that fails to paint CSS/JS (static assets served
  under the wrong Content-Type so the browser MIME-blocks them, or handlers that
  return `text/html` for `.css`/`.js`) produces a "styled-coded but unstyled-
  rendered" page; the render you then ship is a bare wireframe wearing a CSS
  file. **Serve static assets with the correct `Content-Type` per route**
  (`text/css`, `application/javascript`, `image/jpeg` etc. — not a blanket HTML
  response) and verify the type with a probe before the screenshot counts as
  visual evidence. A page that renders in a browser but never in a screenshot
  has not been reviewed at all.

### Render in a full browser at an OS-native viewport — never a downscaled window

A headless/browser viewport that is narrower than the real window (for example
390px in a 2400px-wide desktop frame, or any windowed-preview downscale) yields
mobile-or-small-screen layout rules that do not match the owner's device. The
render must match the viewport the user will actually use — full-bleed desktop
at desktop width, phone at phone width — not a miniature preview inside a
bigger frame. Measure against the owner's natural window size, then crop.

### Full-bleed background art is a layout contract, not decoration

When the owner asks for a server-picker-style fullscreen background, the image
is the page: fixed, cover-fit, full viewport, with a dark wash for text
legibility overlaid above it. The card, HUD chrome and cursor must all sit
above the art, never clipped by it, and the art must tile/fit the user's window
without letterboxing. Do not ship a gradient-only page as a substitute for a
requested background image, and do not let the art push the card below the
fold on any viewport you claim to have reviewed.

### A control that fires is not a control that changed anything

Clicking a filter, range selector, or tabs strip proves the handler ran. It does not
prove the data behind it refetched. A loader called once at boot paints correctly and
then ignores every subsequent interaction: the button gains its active class, the panel
stays on the same series, and the screen is indistinguishable from a working control.

- **Assert the rendered OUTPUT changed**, not the control's state. Compare the actual
  data-bearing text between selections — values, series counts, axis labels, a
  provenance caption. `active === '24h'` is a claim about the button; `labels` and
  `samples` are claims about the feature.
- **A control with no effect is invisible to every gate that only renders once.** Boot,
  screenshot, and "the tab is not empty" all pass on a dead selector. Functional
  verification of an interactive control requires driving at least two states and
  diffing the result.
- **Count the loaders.** One loader per data source, invoked from the control's handler.
  A chart whose fetch lives only in `boot()` is the bug, and it is a wiring defect, not a
  rendering one.

### A surface that displays numbers owes the reader their provenance

An operator who cannot tell measured data from a mock will assume the worse option, and
he is usually right to. Any dashboard figure needs the facts that distinguish live data
from a placeholder beside it:

- **Span, granularity, and sample count** ("30 min buckets · 96 samples"), not just a
title. A caption that omits these reads as decoration.
- **Label an axis from the span, never from the clock.** A multi-day series labelled
  `04:00` reads as a single day, which is exactly how a correct chart gets called fake.
- **A range longer than the data's retention is not a defect — say so.** Showing 30 days
  under a 90-day selector is data age. Reporting it as a query bug sends the next
  session hunting a non-existent fault.

### Horizontal overflow is a layout defect, not a cosmetic detail

A rendered page that overflows horizontally at 390px (page scrolls sideways,
content clipped at the edge) has failed the responsive contract even when every
element is present. Check `document.documentElement.scrollWidth <= innerWidth`
and `document.body.scrollWidth <= innerWidth` in the browser at each claimed
viewport before claiming the layout holds — overflow is the single easiest
class of responsive failure to miss on a desktop pass and the single most
visible on a phone.
- Check for the specific defects a bare UI reliably has: empty placeholder boxes
  where artwork should be, dark-on-dark unreadable inputs, controls visible in
  contexts where they have no meaning (a game-only button on a lobby screen),
  unexplained abbreviations, and unused screen area.
- **A partial revert that leaves a test green does not mean the behaviour is unfixed — it means the assertion is not pinned to it.** When a suite test passes both before and after you undo the change, do not conclude the change was unnecessary. Two readings are possible and they need different responses: the fix was redundant (rare), or the test asserts something adjacent to the mechanism. Re-capture the real artifact and diff it — in one case a stripped-ANSI byte stream made a correct layout read as broken and a broken one read as fine, so neither the "bug" nor the "fix" was ever observed. Strengthen the assertion until it goes red on the unfixed tree, or delete it and say the behaviour is unverified. A permanently-green guard is worse than none: it reports safety it never checked.
- **For a TUI, review every screen at a width matrix, not only the screenshot the owner supplied.** Exercise wide, normal, and narrow PTY sizes; assert visible line widths, wrapped footer/help text, responsive tables, and exact border edge alignment. A single attractive screen does not prove the application is visually sound.
- **When a render looks malformed, inspect geometry rather than guessing from text.** Strip ANSI for visible-cell measurements, compare top/side/bottom border coordinates, and account for cursor-movement sequences in PTY captures; a line-width-only check can miss a displaced multiline border.
- **Report the presentation verdict honestly in the same message as the
  functional one.** "Tests pass, and the interface is a bare wireframe" is the
  useful report. Handing over a preview with "visuals are unverified" as a
  footnote tells the owner you knew and shipped anyway.

## Cleanup is part of "done", not an optional epilogue

**Owner standing rule: every workflow ends with a cleanup pass.** Work that leaves its
own debris behind is not finished, and the cleanup is reported alongside the result —
not narrated, just listed with what was removed, what was freed, and what was kept.

- **Sweep what you created**: scratch dirs, harness/probe copies, restore targets,
  superseded worktrees, intermediate exports, killed-job leftovers.
- **Deleting a staging/migration copy requires proving BOTH halves:** the destination is
  the live, wired-up system (check its service state, its logs, its running identity —
  not merely that a directory exists), and the source still holds the data. A stage that
  the live profile does not yet contain is not redundant; it is the only copy.
- **Check per-set, not per-tree.** In one migration the `work/` set had landed live while
  `workflows/`, `workspaces/`, `release-candidates/` and `permission-audit/` existed ONLY
  in staging — a tree-level "it's migrated" check would have destroyed four of five sets.
  Enumerate every subset and compare live vs staging before deleting either.
- **Killing a job does not clean it up.** Orphaned children survive a killed parent
  (`du`, `tee`, and pipe members persist), so verify the process tree is actually gone by
  name/PID after any kill — and when the process-manager kill itself hangs, fall back to
  terminating by PID through the OS directly.
- **State what you deliberately kept and why** (undo backups, verified-irreplaceable
  copies, anything awaiting an owner decision). "I cleaned up" without the kept-list is
  not auditable.

## Fix what you find, in the turn you found it

**Owner standing rule: a defect discovered during verification is repaired before the turn
ends, and named in the summary.** Reporting "I noticed X is broken" and stopping is a
warrant on the owner's time, not a deliverable. When your own probe surfaces a fault:

- repair it in the same turn if it is inside the current authorized scope, then re-verify;
- list it in the report as found-and-fixed, with the mechanism, so the owner learns what the
  system was doing rather than only that it now works;
- if it is genuinely out of scope or needs authority, say which decision is needed — but
  never leave a self-discovered, in-scope defect for a later turn by default.

This applies to the boring ones. In one pass, reading a live payload against the fields the
UI bound revealed both a wrong JSON path (counters nested under `activity.*`, not top level,
so every rail row rendered an em-dash) and a poll against an endpoint that 404s on that
build. Both were fixed in the turn they were found. **A field that renders empty because you
read the wrong path is indistinguishable on screen from a field the server never sends** —
so when a bound value is blank, fetch the raw payload and compare key paths before concluding
the data is absent, and never emit a fabricated zero to fill the gap.

## After the second failed fix, print the value — stop patching blind

A test that fails after two speculative edits is not asking for a third edit. It is telling
you that your mental model of the data is wrong, and more guessing spends cycles confirming
that. Measured: five successive patches to a text-scanning routine, each a plausible
hypothesis (`apostrophes break the split`, `the span is too short`, `line endings`), and the
actual cause — a prose *mention* of a tag swallowing 2,874 characters — only appeared when
the intermediate value was printed.

The discipline, in order:

1. **First failure** — read the assertion message, fix the obvious thing.
2. **Second failure** — stop editing the logic. Add a temporary probe that prints the
   ACTUAL intermediate values (the parsed set, the extracted list, the computed span
   lengths), plus a small known-good input and a small known-bad one.
3. **Compare printout to expectation.** The diff between what you printed and what you
   believed is the bug. Assert on the printed quantity, never on the verdict alone.
4. **Delete the probe** once the logic is right, and replace it with a permanent assertion
   on the quantity you just learned to print.

**Measure the reach of a removal, not just its effect.** Any excision/filter/strip step
should print how much it removed. A block whose real size is ~120 characters that removes
~3,000 is matching the wrong span — and that failure is silent, because the code still runs
and detection merely gets weaker. A filter you cannot measure the blast radius of is a
filter you cannot check.

**A negative control that fails may be the test's fault, not the code's.** A control built
from a paraphrased version of the rule it checks asserts nothing: the detector matches
verbatim 8-grams, an invented paraphrase never matches, and the control goes red against
correct code. Quote the real shipped string, or read it from the source file.

## A fix that compiles is not a fix that fires

Before writing a remediation branch, find out **which layer is actually missing**. A guard
added above a layer that already handles the case is dead code: it compiles, it reads as a
fix in the diff, the suite stays green, and the behaviour is unchanged. That is worse than
no change, because the report says "fixed".

Measured: an attribution bug was "fixed" by adding rider resolution at the call site. The
resolver it delegated to already checked the controlling passenger first, so the new branch
could never matter — the real defect was one line earlier, where the source entity was read
from a getter that returns null for non-living causes, so the resolver was never invoked at
all.

Check, in this order:

1. **Read the whole call chain** from the input to the layer you intend to change.
2. **Confirm your branch is reachable at all** — print or assert the value it keys on
   arrives non-null/non-default. A guard behind a null input is unreachable by construction.
3. **Confirm the layer below does not already handle it.** If it does, the defect is
   upstream of both and you are patching the wrong place.
4. **State the direction of the fix in the report** — "the resolver was never called" and
   "the resolver returned unknown" are different bugs with different evidence.

Same family as a mutation that passes clean: a change nobody can observe having an effect
is not verified, whatever the build says.

### A stylesheet edit is unverified until the browser computes it

CSS is the layer where "the change is in the file" and "the change is in effect" diverge
most often, and a rebuild proves neither. Before claiming a visual fix landed, read the
computed value out of a real render:

```js
(() => { const e = document.querySelector('.target'); const s = getComputedStyle(e);
  return {radius: s.borderRadius, border: s.border, bg: s.backgroundColor,
          size: s.fontSize, weight: s.fontWeight};
})()
```

Compare that against the value you wrote. Three mechanisms produce a silent no-op, and all
three read as "the fix did not apply":

- **The selector matches nothing.** A theme authored against an invented class vocabulary
  styles no element, because the template uses different class names. Confirm the class
exists in the markup before blaming the rule.
- **A later stylesheet wins.** Load order is decisive at equal specificity; a vendored sheet
  linked after yours overrides every rule it also defines. Check the page's actual `<link>`
  order and which file the browser lists in `document.styleSheets`.
- **A more specific existing rule wins.** The same property set on `.wrapper .item` beats
  `.item`. Read the winning rule from the devtools-equivalent computed value rather than
  re-writing your declaration with `!important`.

A repo that ships a completeness gate for this class of bug (a script that inventories
classes from the markup and fails on unstyled ones) turns "looks unchanged" into an exact
list of missing selectors — run it instead of guessing.

## Reference material

- `references/browser-probe-recipes.md` — copy-paste Playwright probes, plus
  two-player flow driving, serving a WSL build to a Windows browser, and
  confirming data reaches the client rather than only the source file.
