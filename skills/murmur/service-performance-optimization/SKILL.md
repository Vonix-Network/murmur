---
name: service-performance-optimization
description: Use when making a service faster or lighter.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/service-performance-optimization sha256:00ededf38d274590; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Service Performance Optimization

Measure the split first, attribute the cost, and prefer deleting or consolidating work over
building new machinery.

## When to use

- "make it faster", "reduce RAM/CPU", "optimize the system", "it feels slow".
- A standing owner constraint such as *"everything is being built for fastest response as
  well as minimal RAM and CPU"* — then this skill governs any architecture change to that
  service, not only an explicit optimization request.
- Before proposing an architectural change whose justification is performance (merge
  processes, add a cache, change a format, rewrite a component in a faster language).

## Iron rule: no optimization proposal without a measurement

State where the time or memory actually goes before proposing a change. A proposal built
on the premise "this component is slow because it is in the wrong language/process/format"
is wrong often enough that proposing it unmeasured spends the owner's trust.

### Step 1 — split wall clock into model time and tool time

For an LLM-backed service, the only two consumers that matter are the rounds of model calls
and the tool/integration calls inside them. Compute both from the turn log before touching
code. In-process CPU is almost always irrelevant:

```bash
# in-process hot paths, e.g. classification, hygiene, splitting
<binary> bench            # 200k iterations/case; expect ns–µs
```

Microsecond-scale hot paths cannot be improved in a way a user perceives. If bench output
is ns–µs, say so plainly and move to the real consumers. Do not spend a build cycle shaving
3 µs off a 3 s request.

### Step 2 — attribute the resource with an isolation test

To answer "what is this process actually spending its RAM on", run the process with the
suspect component disabled and diff RSS. Guessing from source size is not measurement.

```bash
# run the same unit with the component pointed at nothing
systemd-run --unit=<probe> --uid=<svc> \
  --property=EnvironmentFile=<env> \
  --property=Environment=<COMPONENT_PATH>=/nonexistent \
  <binary> <subcommand>

# read RSS of both, then stop and reset the probe unit
systemctl show <probe> -p MainPID --value | xargs -r ps -o rss= -p
```

Report the result as a share ("the corpus is 24.9 MB of the process's 37.1 MB — 67%"),
because a share tells the owner whether it is worth engineering at all.

### Step 3 — check whether the same work is done more than once

Before optimizing *how* something is computed, check whether it is computed *repeatedly*.
Two processes serving the same data often each build their own copy of the same index, so
the cheapest win is removing the duplication, not speeding up one copy. Ask: how many
processes/workers/threads independently do this work?

### Step 4 — validate the instrument before trusting any number from it

A probe quantifies a system only if the probe itself works. Two shapes produce confident,
wrong measurements:

- **A probe that returns nothing measured its own failure.** An empty response, a zero-byte
  read, a connection that completes and then goes silent — each is the instrument failing,
  not the target being fast or slow. Recording the elapsed time of a rejected request as
  "the wire floor" reports the cost of your bug as a property of the system.
- **A probe that reimplements the code under test confirms nothing.** If the probe repeats
  the same encoding, header, path, or port logic, a shared mistake makes both agree on the
  same wrong answer, and agreement reads as verification. Independent means *independently
  derived*, not merely a second file.

Require a **positive control** before reporting any figure: one known-good result from the
same probe against a live, unaffected endpoint. A status probe must return a real payload; a
query probe must return real rows; a timing probe must produce a completed exchange. No
positive control, no number.

When a later deeper measurement contradicts a figure you already reported, retract it by
name and say what it changes. "That measurement was timing my own failed request" is a
complete, acceptable report; leaving the number standing is not.

## Prefer deleting or consolidating over building machinery

Rank candidate fixes by **saving per unit of complexity**, and put the boring ones first:

| Candidate | Typical saving | Complexity |
|---|---|---|
| Merge duplicate processes / delete a redundant unit | full duplicate copy | delete a file |
| Share one instance instead of N copies | (N−1)/N of the component | small |
| Cache one expensive call | that call's latency | small, needs invalidation |
| Custom on-disk format / mmap cache / new binary layout | same as sharing, no better | large: format version, invalidation, corruption handling, two tests per failure mode |
| Rewrite a component in a faster language | removes a loopback hop only | large, plus a second runtime |

**The trap: engineering more than the problem is worth.** Writing a versioned on-disk format
with header magic, staleness stamps, corruption refusal and six tests — to save less RAM than
deleting one systemd unit — is a real failure mode that reads as thoroughness while it is
happening. Before building any cache or format, compute what the simplest structural change
would save. If it saves as much or more, do that instead and stop.

**Language rewrites are the weakest lever.** Moving an integration from one runtime to another
removes a loopback HTTP call (microseconds) and keeps every backend round-trip. It never fixes
an 8-second tool whose cost is a remote API or a database query. Check the p90 of the actual
calls (from the integration's own audit table or the turn log) before proposing a port, and if
the latency lives in Postgres or a remote service, say that a port cannot help.

### A port must carry every branch, not just the happy path

Once you do port something, the primary path is the part you can see working — the branches
you leave behind are invisible until they fire. Before writing the replacement, enumerate the
original's full control flow: fallbacks, retries, timeout variants, alternate encodings,
provider-switch chains, degraded-mode returns. Porting only step one of a four-step chain
turns every case the other steps handled into a wrong *answer* rather than an error.

**The failure mode is a branch that reports absence as data.** A dropped fallback does not
surface as "unimplemented"; it surfaces as `offline`, `0 players`, `no results`, `not found`.
That is indistinguishable from a true negative, so it ships. When a ported feature starts
reporting zeros or empties for things the original handled, suspect a missing branch before
suspecting the backend.

**Verify wire formats against a captured packet, not from memory.** For any network protocol,
byte-for-byte fidelity is required and plausible-looking encodings are often wrong — a value
that is an unsigned big-endian short in the protocol versus a varint in your memory produces a
request the peer silently drops, which then looks like a dead endpoint. Decode one real
request from the working implementation, or read its encoder line directly, and pin the bytes
in a test that states the field widths in its assertions. Keep the reference implementation's
existence noted next to the code so the next person checks it instead of re-deriving.

**Preserve the original's provenance distinctions.** If the old system could answer from more
than one source, carry which source answered into the output. A relayed or inferred answer
presented identically to a directly-observed one is a correctness bug that no latency number
will reveal.

Do not implement reply post-processing as a tool call

A formatter, renderer, or "shape the answer" helper implemented as a TOOL costs a full model
round: the model must call it, then answer again from its result. At 2–3 s and thousands of
tokens per round, formatting a reply that way is the most expensive possible way to improve
formatting — and it is easy to introduce while believing you are only fixing presentation.

Put it in the reply layer instead: a pure function over the finished text runs in
microseconds after the model stops, costs no round, and cannot be skipped by the model.
Reach for a tool only when the shape genuinely needs information the model must supply.

When you have already shipped such a tool, say so plainly as your own regression and name
the measured cost per answer. A formatting fix that adds a round to every list answer is a
latency regression wearing a formatting improvement's clothes.

**A formatter the model can skip is not a guarantee.** Measured: an 11-tool turn never called
`vonix_format`, so the reply shipped with unbilleted bold labels while the tool sat unused.
When a presentation rule matters, implement it in the pure reply pass — that runs on every
reply — and leave the tool for shapes only the model can decide.

### Before building "streaming", measure what fraction is generation

"Add streaming to the chat box" is a request for perceived latency, and the measurement
often says streaming is the wrong mechanism. Split the turn:

| Measured on a real support bot | value |
|---|---|
| first token | 150–450 ms |
| 200-token answer, total | ~1.5 s |
| 1200-token answer, total | ~4.1 s |
| tool-heavy turn p50 / p90 | **11.9 s / 56.8 s** |

Generation is the *small* part; the wait is tool rounds. Token streaming would then animate
the last ~15% of a minute-long wait and show nothing for the other 45 seconds.

- **Stream per ROUND, not per token, when tools dominate.** One self-editing message that
  updates per completed tool round covers the wait the user actually experiences, works
  regardless of model speed, and survives a model swap.
- **Either way, budget the platform's edit rate.** A chat platform allowing ~5 edits per 5 s
  per channel rate-limits a token-rate stream instantly. Coalesce updates inside a minimum
  interval and keep the LATEST text — never queue, which replays stale lines after the work
  moved on.
- **The old surface keeps its one-identity rule:** create once, edit thereafter, and let the
  final answer REPLACE the progress text in the same message; if no message was ever created,
  POST the answer rather than dropping it. Return whether the final edit LANDED — claiming
  success on a failed edit skips delivery and loses the reply.
- **Verify streaming works before designing around it:** the provider must stream, and it must
  still emit tool calls correctly in streamed deltas. A streaming mode that breaks tool calling
  is useless for a tool-driven bot.

## Deferring work off the boot path can move the cost into a request

Lazy-loading a large index makes a process small at startup — and then the FIRST request
pays the whole build inside its own turn. Measured cost can be tens of seconds against a
turn deadline, which is a player-visible stall on the first question after every restart.

**The correct shape is warm-off-the-request-path, not lazy:** construct without loading,
then build on a background thread at startup. The process is small during boot and ready
before the first request arrives. Always measure the first-request latency after a restart,
not just the boot RSS, or this regression ships as a win.

Also keep the "not loaded yet" and "genuinely empty" states distinguishable — a `count()`
that returns 0 for both makes a readiness check report an empty corpus as healthy.

## A turn budget must bound the work AND still produce an answer

Two measured shapes where a budget setting destroys the ANSWER instead of the cost:

- **Request timeout equal to the turn deadline.** One stalled connection consumes the whole
  turn; the fallback receives `budget exhausted` and is never tried (`reason=provider:budget`,
  0 rounds, full deadline elapsed). Budget each attempt at half the deadline or less.
- **A tool-round cap that fires while the model is mid-tool-call.** The cap check runs on a
  completion that ended in tool calls, so its text field is EMPTY — assigning that as the
  answer ships an empty or generic reply after N rounds of gathered evidence is discarded.
  Cap rounds so `cap × measured round cost` leaves ~20% of the deadline, AND on hitting the
  cap issue one final request with tools DISABLED so the model must answer from what it has.
  Never treat a tool-call-only completion as an answer.

Both are pipeline defects, not model failures — the model was working. Log the reason
separately (`empty`, `provider:budget`) so this is diagnosable, and treat a turn ending in one
of them after many rounds as a bug rather than a capability limit. Pin the arithmetic in tests
(`timeout × 2 ≤ deadline`; `cap × measured round < 0.8 × deadline`) so the next config edit
cannot quietly re-break it.

**A reply that announces work instead of doing it is not an answer.** Detectors for this
usually anchor on the reply's START, so a single-line reply that states a claim and THEN
promises ("I have all four variant pages. Let me compile the list into a document.") passes as
real output with nothing behind it. Match the promise phrase anywhere in the reply when the
tail is promise-shaped, and keep a copula check so a real sentence that merely contains the
phrase is not retried.

**Normalise the markup the model actually emits, in the reply layer.** A formatter that only
handles well-formed input fixes the cases that were never broken. Measured: a renderer's
bulletizer looked for `**label**` while the model emitted `****label****` and mid-sentence
`## heading` markers — four asterisks render literally on Discord and also defeated the
detector, which counted `**` pairs. Normalisation (collapse runaway emphasis to one bold
pair, convert a heading marker glued after a sentence) must run BEFORE the structural rule
that depends on it, and both belong in the pure reply pass rather than a tool call. When a
structural rule "does not fire", print the actual bytes the model produced before debugging
the rule — the input shape is the likelier fault.

## A configured interval that nothing calls is not a behaviour

A constant with a unit test asserting its value proves nothing about whether the code
uses it. Measured shape: a `TYPING_INTERVAL` with a passing test that it was under the
platform's clear timeout, while production posted the indicator **once** at turn start
and never re-armed — so every answer longer than the clear window looked frozen, and the
suite was green throughout.

- **Grep for the call site, not the declaration.** `grep -rn "<CONST>" --include=*.rs`
  and require a use outside the declaration and its own test before trusting it.
- **Put the test on the loop, not the number.** A test that drives 3+ intervals and
  asserts the action fired at least 3 times fails when the loop is missing; a test on the
  constant's value passes either way.
- The same shape applies to any cleanup/keepalive/heartbeat timer: the bug is always
  "declared and satisfied, never invoked".

## Per-turn state must not live on a shared service object

A service that handles concurrent requests and keeps per-request state as a field on
itself will cross streams. Measured shape: a progress/status callback stored on the
shared pipeline meant one turn's status could be written into another turn's message.

- **Scope per-request state to the request** (task-local, request context, or an explicit
  handle passed through the call) rather than adding a field to the long-lived object.
- Set it at the boundary that knows the request, before dispatch — not in the
  constructor, which runs once and knows no request.
- This is easy to miss because it only misbehaves under concurrency, which a single-user
  test never produces. If two users can be served at once, assume any new field is shared.

## Before merging processes: check the failure domain

Merging is usually the right call for duplicated memory, but three things decide whether it
is safe.

**First establish the real topology and the real churn.** Two questions produce confident wrong
answers when skipped:

- **Enumerate the units; do not infer the topology from the source tree.** One repository can
  hold several binaries — site, gateway, admin console, bot — each already its own systemd
  unit. Arguing about "merge A into B" while a third and fourth unit already exist produces a
  recommendation for a topology that does not exist, and the owner will correct it. Run
  `systemctl list-units` for the whole family and give each unit's PSS before comparing any two
  of them.
- **Exclude your own restarts before using churn as evidence.** Restart frequency is a strong
  argument against folding a long-lived process into a frequently-deployed one, but a count
  taken during an active build-and-deploy session is mostly *yours* — one session's deploys can
  exceed the baseline by an order of magnitude. Window the count to a period with no work by
  you, or subtract your own deploy timestamps, and state the window in the report. Churn you
  caused this hour is not a property of the service.

1. **Panic strategy.** `panic = "abort"` in the release profile means one panic anywhere kills
   the whole process. Independent units fail independently; a merged unit takes the public
   surface down with an admin error. Either accept that explicitly (with `Restart=always`) or
   put the secondary surface behind its own error boundary so a handler error returns a 5xx.
2. **Key namespacing.** Sessions, rate limiters and caches must already namespace their keys
   per surface (`web:<id>` vs the platform id) before one pipeline serves both, or a web
   visitor can collide with — or exhaust the quota of — a real user.
3. **Telemetry provenance.** A logger that hardcodes one source string will mislabel every
   other surface's turns. Take the source from the request, not from the process — but keep
   the log's own source as a hard floor when it is the non-production value (`unknown`), so a
   probe or test cannot promote one of its records into the production source by asking
   nicely. Broaden the mechanism; keep the guard.

### Executing the merge

Order that works, and the failure each step closes:

1. **Extract the secondary surface's setup into a function that takes an EXISTING pipeline.**
   Pass the pipeline in; do not let the helper build its own. A helper that constructs its
   own corpus reintroduces the whole duplication inside one process, which looks like a merge
   and measures like no change.
2. **Run it on its own task behind its own error boundary.** With `panic = "abort"` you
   cannot contain a panic, so the realistic goal is that a handler *error* returns a 5xx
   instead of unwinding the runtime the public surface shares.
3. **Bind synchronously during startup.** A port clash must refuse to boot. Spawning a task
   that binds in the background lets the public surface come up and then silently lose its
   API — a half-up process is worse than one that did not start.
4. **Retire the old unit with `disable --now`, never deletion**, and back up BOTH the unit
   files and the previous binary. Rollback is then one `enable --now` plus a copy instead of
   a rebuild, which is the difference between a revert and an incident.
5. **Drive one turn through each surface after deploy**, then read the turn log to confirm the
   secondary surface stamped its own provenance. A merged process that logs everything as the
   public surface has quietly poisoned the review lane.

**Expect an existing test to encode the old single-source invariant and fail.** Convert it to
pin the refined rule ("the floor still holds") rather than deleting it — it was guarding
something real, and the guard survives the mechanism change.

## Prove the deploy shipped the NEW binary, not a stale artifact

A deploy that reports success can install the previous artifact. Two shapes bite: a
`cargo build -p <crate>` that exits cleanly without relinking, and a deploy script whose
`SRC_BIN` points at a path the build did not touch. Both print `DEPLOYED … sha256=<hash>`
while the feature is absent, and the post-deploy check then "fails" against code that was never
shipped.

- **Compare hashes across the boundary, never the tool's exit status.** Record the artifact hash
  before the build, rebuild, and require the hash to CHANGE. A build that finishes without
  changing the artifact did not rebuild it.
- **Confirm the installed file matches the built file** (`sha256sum` on both sides of the copy),
  and that the running process IS that file (`/proc/<pid>/exe`, unit `ExecStart` path).
- **A stale artifact plus a passing health check is the most misleading state**, because a health
  check exercises whatever is running. Verify the behaviour you just changed, not liveness.
- When a post-deploy check fails, first ask whether the new code is on the box at all. Otherwise
  you debug the old binary — or worse, report a fix as live that never left the build directory.

## Report CPU honestly

A service that is idle costs ~0 CPU regardless of how many processes it runs. Check
`systemctl show <unit> -p CPUUsageNSec` and per-process `pcpu` before claiming a process
count costs CPU. On a box that is not CPU-saturated, "two processes" is a RAM and complexity
argument — say that, and do not dress it as a CPU win.

Likewise check whether the box is actually short of the resource at all (`free -m`, swap).
Saving 35 MB on a host with 600 MB available is a **simplification** win; reporting it as a
rescue misstates the risk that motivated it.

## Reporting

**A long build is not a reason to go silent.** Release builds with fat LTO routinely take minutes,
and the owner cannot see your terminal. Ending a turn with no output while a compile runs reads as
a hang and invites a "stuck?" — which costs more attention than a one-line status would have. State
what is running, how long it has taken so far, and what you will report when it exits; then end the
turn and let the completion notification wake you. Never sleep-loop or poll on it.

When a build is contended (other processes at high CPU, a second cargo invocation, a stray browser),
say so — "2m40s, box is busy" distinguishes a slow machine from a hung one and pre-empts the question.

- Lead with the measured split, then the ranked fixes with the measured or estimated saving on each.
- Distinguish measured from estimated, and name which is which.
- Own a wrong premise immediately: if a deeper measurement disproves your own earlier claim
  ("the load takes 14 s" when it is 21 s), correct the number and say what it changes.
- Do not ship a structural change without the owner's explicit decision when it trades a
  failure domain (merging processes, removing redundancy). RAM is not authority.

## Measurement recipes

`references/measurement-recipes.md` — turn-log split, per-tool p90 from an audit table,
isolation-test RSS diff, in-process bench, and first-request-after-restart latency.
