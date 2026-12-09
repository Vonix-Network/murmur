---
name: playable-catalog-prototype
description: Use for exact-count catalogs plus a playable prototype.
license: MIT
author: Hermes Agent
version: 1.0.0
category: creative
---

<!-- provenance: hermes-oro:creative/playable-catalog-prototype sha256:9b382d1a4f47402b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Playable Catalog Prototype

## When to Use

Trigger when a request bundles an exact-count content set (cards, units,
creatures, items) **with** a playable or interactive deliverable — "N creatures
with stats and moves, plus a prototype I can test".

Do not use for a list-only catalog: that is `structured-content-catalog-publishing`.
This skill is the superset that adds the playable layer and the simulation
evidence proving the engine works.

Sections are cumulative: generation discipline, then the engine, then the
authoritarian server, then networked verification. Build in that order — each
stage's evidence gates the next.

Support files: `references/engine-simulation-harness.md` (headless match sim,
the four metrics, advertised-vs-implemented audit),
`references/native-engine-port.md` (rung-5 engine port: architecture, lane
split, headless-render limits, asset hygiene), `templates/ui-shot-harness.js`
(ready-to-copy screenshot + zero-scroll gate).

## Audience-size ladder — pick the stage the request actually asks for

Requests arrive at wildly different scales. Identify which rung you are on
BEFORE building, because a single-player prototype and a networked game share
code but not structure:

| Rung | Deliverable | Extra infrastructure |
|---|---|---|
| 1 | Data set only (JSON/CSV + prompts) | none |
| 2 | Local playable prototype, one file | none |
| 3 | Networked multiplayer, server-authoritative | HTTP + WebSocket server, matchmaking |
| 4 | Persistent product (accounts, collections, ladder) | database, auth, match lifecycle |

Do not build rung 3 because rung 2 worked. Confirm the rung; a user saying
"add multiplayer" has moved from 2 to 3 and expects the engine to become
authoritative — not the local prototype with a socket bolted on.

**A "what is missing for a real product?" question is a gap-analysis request,
not a build request.** Answer it as an honest inventory: what works, what is
absent, in priority order, with a rough sizing. Do not start implementing.

## Two artifacts, one source of truth

1. **Data artifact** — JSON + CSV, schema-versioned, one stable primary key per
   row (`aB-001`). Everything else joins on that key.
2. **Playable artifact** — a single self-contained HTML file with the data
   embedded. No build step, no server, no dependencies.

Generate the data first, then build the playable layer FROM the data file. Never
hand-maintain the two. A rebuild script that reads the JSON and emits the HTML
keeps them from drifting.

## Generation discipline

- Deterministic generation: hash-derived jitter, not `random`. The same source
  must reproduce byte-identical output so diffs are meaningful.
- Exact count is a hard gate, asserted in the generator (`assert len == N`) and
  re-checked in the validator. Do not pad to reach the number.
- Separate the generator (`generate_*.py`), the validator (`validate.py`), and
  the builder (`build_prototype.py`). Run all three in that order.
- Every generated gate you had to fix once becomes a permanent validator check.
  Gates exist to prevent regressions, so add one per bug class you hit.

## Rendering evidence: a prototype is not delivered until you have LOOKED at it

A green simulation proves the engine. It proves nothing about whether the thing
is usable, and a worker that never opened the UI will report success anyway.
**Never hand over a playable artifact on logic evidence alone.** Screenshot it,
look at the screenshot, and fix what you see before it reaches the owner.

A rendered UI that reads as a **dashboard rather than a game** is the default
failure mode of a hand-rolled web client. The tells: two bordered panels side by
side (opponent left, player right) like a spreadsheet, a dead vertical gap where
a battlefield should be, generic HTML buttons, and a labelled top bar. Fix the
layout, not the colors — opposing horizontal rows on one continuous surface
reads as a game; two columns never will.

### Turn the owner's aesthetic complaint into a measurable gate

"It looks like a website" and "there should be 0 reason to scroll" are testable.
Convert the complaint to numbers, run them against the CURRENT build to prove the
defect is real, then make the worker pass the same check:

```js
// zero-scroll gate — the whole match must fit one viewport
for (const [w, h] of [[1500,1050],[1366,768],[1280,800]]) {
  await page.setViewportSize({ width: w, height: h });
  const m = await page.evaluate(() => ({
    docOverflow: document.documentElement.scrollHeight - window.innerHeight,
    handOverflow: (() => { const el = document.querySelector('.hand');
      return el ? Math.max(0, el.scrollWidth - el.clientWidth) : 0; })(),
  }));
  // fail on either > ~2px
}
```

A measured overflow figure (hundreds of px at every viewport) is worth far more
than an adjective when briefing a worker, and it is the only way to know the
constraint was actually met rather than approximated.

### Ship a working screenshot harness with the brief

Do not ask a worker to "check it renders" — give it the harness, and **verify
the harness yourself** (a broken selector in your own script wastes the whole
run). A harness worth having: register two throwaway accounts, pair them, and
capture lobby + in-match board at three viewports, plus the measured
no-overflow assertions above. Write it once under `scripts/`, keep it in the
repo, and require the shots to be committed. For visual work, state explicitly
that a run without real board screenshots is **incomplete** however good the
code looks.

A ready-to-copy harness — including the `playwright-core` setup, the unique
account-name rule, the zero-scroll gate, and the selector pitfalls — is in
`templates/ui-shot-harness.js`. Adapt the selectors; keep the gates.

### Style the artifact to the owner's target, not to "clean"

This applies to every UI Hermes produces, not only delegated work. For a game
that means cards as physical objects (perspective transforms, real shadows, a
table surface), a hand that fans and lifts rather than a flat scrolling strip,
moves surfaced on the selected card instead of a permanent row, short
(120–220ms) transitions on placement/damage/turn change, and a distinct
focused-creature treatment. Legibility outranks the effect — reduce a transform
angle rather than let text muddy.

Distinguish the two failure kinds when art or assets are involved:
**a rendering/wiring bug is not an asset shortage.** Art that exists on disk and
serves 200 while the client shows placeholders is a code defect — fix it before
commissioning more assets.

## Engine correctness: simulate before claiming it works

A prototype that renders is not a prototype that works. Load the game script in
a headless DOM shim and run 300–400 full matches, then report **action rate,
win rate, stall count, median match length, and damage per action**. Treat a
suspicious number as a bug in the game rather than the sim — a sub-95% action
rate almost always hides a real defect.

Before building anything interactive on a generated data set, measure how much
of the advertised behaviour the engine actually performs; generated text easily
outruns the engine, and a move that parses but applies to the **wrong duration**
is the subtler version of the same bug.

Runnable shim, the four metrics with their diagnoses, and the
advertised-vs-implemented audit are in
`references/engine-simulation-harness.md`.

## Rung 3: server-authoritative multiplayer

Networked play changes the architecture, not just the delivery:

- **One rules module, imported by the server.** The client never re-implements
  the rules; it sends intents (`{play, hand, move}`, `{endTurn}`) and renders the
  state it receives. Duplicated engines silently diverge — retire any earlier
  single-file prototype's engine rather than leaving two authoritative copies.
- **Filter state per player.** `viewFor(playerId)` must return the opponent's
  hand and deck as *counts only*. Assert this directly in the test: the payload
  should not contain the fields at all, not merely render them hidden.
- **Reject, don't trust.** Out-of-turn plays, unaffordable moves, negative or
  out-of-range indices, and oversized frames all get rejected server-side. Test
  the rejection, since a permissive server is invisible until someone cheats.
- **Two real sockets for the end-to-end test**, driven through the public
  protocol: queue both, play to a definite winner, and assert both clients
  agree on the final board. A single-client or in-process test cannot catch a
  state-broadcast bug.
- Serving: bind `0.0.0.0` and serve the client from an explicit path. A static
  server rooted at the repo will 404 a client placed in `public/` unless the
  route is mapped — check `GET /` returns the client before declaring it live.

### Reaching the owner's browser from WSL

Check `/mnt/c/Users/<user>/.wslconfig` for `networkingMode=mirrored`. Under
mirrored networking WSL shares the Windows network stack, so **`http://localhost:<port>`
works directly** from the Windows browser with no port forwarding. Otherwise give
the LAN IP from `hostname -I`. Confirm before handing over the link: the socket
is bound on `0.0.0.0`, the page returns 200, and a WebSocket upgrade returns
**101** — a 200 on the HTML alone does not prove the socket path works.

Test a two-player flow by opening the client in two windows (one incognito);
that is the fastest way for the owner to exercise matchmaking without a second
machine.

## Parallel workstreams: split by file ownership, not by task name

Long waits on this class of work come from running everything serially, not from
any one worker being slow. When two streams of work are both pending, dispatch
them at once under **disjoint file ownership** — that is the only thing that
makes concurrency safe.

Before dispatching a second lane, identify which single file the first lane will
edit and forbid the second lane from touching it. A web-client rewrite touches
exactly one file (`public/<client>.html`); server hardening, tests, and docs
touch none of it. That is a real seam. Verifying it takes one `git status` and
one grep — declaring lanes "separate" by topic does not make them separate, and
shared registries/routers/config files will collide every time.

Put the exclusion in the brief itself, in both directions:

> Another agent is concurrently editing `public/<client>.html`. Do NOT touch
> that file or anything under `public/`. If a client change is required, write
> it up instead of making it.

Then re-check after both land: `git status --porcelain` should show each file
touched by exactly one lane. A shared file is expected, not exceptional — plan
the manual three-way reconciliation rather than being surprised by it.

**Bound the lane count to the box.** Worker CLI processes are heavy (a `--single`
agent holds a model context plus subprocesses). Check `nproc` and free memory and
stay near two concurrent build lanes; more contend for the same resources and get
slower, not faster. Keep integration and acceptance on the parent lane always —
workers produce candidates, the parent verifies and merges.

**Two different agent CLIs are the right shape for a review lane.** A second
provider's CLI gives you a genuinely independent verifier for the first lane's
candidate, which same-provider self-review cannot. Reserve a cross-provider CLI
for verification rather than adding a third builder.

**Say what the parallelism does not cover.** A single one-shot prompt is one
serial turn per agent; nothing makes a single worker faster. Concurrency only
helps when work genuinely splits, and a single-file presentation task does not
split further without two writers corrupting each other. Also name the one slow
stream explicitly when it is throttled by something outside the agents — an
external image-generation quota dominates wall-clock and no amount of lane
splitting touches it. Reporting "the wait is mostly X, and X is externally
throttled" is more useful than a bare status line.

### A resumable external batch should be scheduled, not babysat

When one stream is blocked on an external quota instead of on work, do not hold
the session open or re-poll it. Schedule it (a cron one-shot at the stated reset
time) with a self-contained prompt that names the resumable command, and let the
idempotent batch skip what already exists. Then spend the waiting time on a lane
that is genuinely unblocked. See `antigravity-cli` for the batch driver and its
separate image quota.

## Porting the engine to a native runtime (rung 5)

An owner who dislikes the browser presentation may ask for an engine port. Three
rules decide the outcome:

- **Keep the existing server authoritative; make the new engine a thin client.**
  Re-porting the rules risks a silent divergence that no self-consistent test on
  either side can detect. The data set, rules module, persistence layer and test
  suites all survive; only the presentation layer — the part the owner rejected
  — is thrown away. Quote those counts before committing.
- **Port from the tested implementation, not the design doc**, and prove it with
  a parallel suite in the target language that matches or exceeds the original's
  check count. A clean compile proves nothing. See
  `references/native-engine-port.md` for the lane split, the interface contract
  that keeps lanes joinable, and the asset-hygiene checks that only bite on the
  target platform.
- **A headless engine with a dummy renderer cannot screenshot.** Require
  structural verification (node counts, positions, zero overlap) and state
  plainly that appearance is unverified — the owner must open it in the editor.
  Never report a structural pass as a visual one.

Split a port into **logic / presentation / transport** lanes with a forbidden
list in each brief and every shared file pre-staged before dispatch. The
transport lane is the only one you can verify end to end yourself.

## Rung 4 gaps: check what exists before answering "is it done?"

When the owner asks what is missing for a real product, **grep for each named
feature before answering.** Recalling that you built "packs" does not tell you
whether trading exists at all.

```bash
grep -ci 'trade|gift|send_card' server/*.js public/*.html   # 0 means absent
```

Two rung-4 defects recur and are worth checking by name:

- **A deterministic starter handout.** Seeding every new account from the same
  slice of the catalog (`commons.slice(0,10)`) gives every player an identical
  collection and nothing to open. Prefer unopened booster packs seeded from the
  real rarity weights, and add a test asserting two fresh accounts' card sets
  **differ** — variance is the feature.
- **Keep the player playable immediately.** Replacing the starter deck with
  packs must not block matchmaking. Either deal a provisional legal deck from
  whatever they own, or make the first open instant on login — decide, justify,
  and make sure a fresh account can queue in one action.

**Any player-to-player transfer needs escrow, not a swap.** Cards must leave
availability the moment an offer is made or they can be double-spent; the
accept path must re-validate both sides' ownership *inside* one transaction so a
concurrent move fails cleanly instead of corrupting state. Gate it with: no
self-trade, sufficient copies owned, cannot be offered to two open trades,
cannot be accepted twice, and a per-account rate limit to blunt alt-farming.
Prove it with a concurrency test (two simultaneous accepts — one wins, one
fails clean) and a conservation test (total copies across accounts unchanged by
both a completed and a rejected trade).

## Pitfalls that cost real debugging time

1. **Top-level `const` is invisible to CDP.** `const CARDS = [...]` at script
   top level does not attach to `window`, so `js('CARDS.length')` throws
   `ReferenceError`. Add `window.CARDS = CARDS;` and expose a state getter
   (`window.state = () => S;`) for testability. Useful for humans extending the
   prototype too.

2. **Shared mutable state between the two sides.** One `S.energy` that both
   player and opponent decrement silently throttles whichever side acts second.
   Give each side its own pool (`S.energy`, `S.tEnergy`). Same for any counter
   that only one side increments.

3. **The interactive entity excluded from the clickable collection.** If the
   active/equipped/focused entity is dealt straight out of the deck and never
   placed in the hand, any UI path that resolves through `hand.indexOf(active)`
   returns `-1` and every action silently no-ops. Let the action dispatch accept
   the entity directly (`playMove('active', i)`) instead of requiring collection
   membership. This class of bug produces no errors — only a game nobody can play.

4. **Action cost exceeding the starting resource.** If early-game resource is 3
   and every generated action costs 3–4, most turns are dead. Guarantee at least
   one affordable action per entity at generation time, and gate it in the
   validator so it cannot regress.

5. **Template placeholders resolving to zero on support moves.** A `{P}` power
   substitution fills `0` for non-damaging moves, producing "Heal this creature
   0 HP". Write literal numbers in support-move templates and add a validator
   regex for `\b0 (HP|damage)\b`.

6. **`file://` in a sandboxed browser.** A Chromium reached through a remote
   harness cannot read the WSL/Linux filesystem and lands on
   `chrome-error://chromewebdata/`. Use a headless DOM shim for logic (fast, no
   server) and only serve over HTTP when you genuinely need rendering.

7. **Looping `pick()`-style helpers returning scalar vs list.** A helper that
   returns a bare item when `n == 1` and a list otherwise will fail tuple
   unpacking at exactly one call site. Return a list consistently, or wrap the
   call in `[ ... ]`.

8. **Sim damage accounting after a kill.** Reading the target's HP after an
   attack gives the *replacement* creature's HP when the target died, so damage
   reads as ~1. Parse the authoritative log text instead, or capture HP before
   the move and detect replacement.

9. **`npm install` is not implied by `node` being present.** A WebSocket server
   that requires `ws` fails at startup with `MODULE_NOT_FOUND` and the client
   gets HTTP 000. Commit a `package.json` with the dependency and run the
   install as part of bringing the server up; make `npm test` the single command
   that runs every suite so the run is reproducible.

10. **A test that waits on a message already delivered hangs forever.** A
    matchmaking server pushes state in the same tick as the `matched` message,
    so a waiter registered afterwards never fires. Resolve from a captured
    history, or poll the stored state, instead of racing a fresh listener.

11. **A per-player state filter silently drops any field you add later.** A
    `strip()`/`viewFor()` that whitelists fields for the client is the right
    design — but it becomes a trap the moment you add a property to the card
    model. Art paths, rarity labels, and any new display field will be dropped
    server-side, so the client renders a placeholder while the data is correct
    on disk and the asset serves 200. Before debugging a "missing" field in the
    UI, check whether it survives the server's whitelist; whitelists are
    all-or-nothing and fail silently by design. When you ADD a field, you must
    widen the whitelist in **two** places — the object constructor that builds
    the instance *and* the per-player view filter. Adding it to only one leaves
    the value `undefined` on the wire with no error anywhere.

12. **A `--single`-style one-shot prompt cannot be edited mid-run.** The prompt
    is read once at launch, so appending to the brief file while the worker runs
    has no effect — it will spend the whole run building the superseded version.
    Check elapsed time and whether the tree has changed yet: if the worker is
    still reading and nothing is committed, kill and relaunch with the amended
    brief. If it is deep into implementation, let it finish and issue the
    correction as a successor run; a mid-flight prompt edit is always a no-op.

## Evidence standard

Report the win rate, action rate, stall count, median match length, and average
damage per action from a run of 300+ matches. A prototype with no simulation
numbers is unverified — say so rather than implying it works.

When the art or assets need an external generator, deliver the prompt pack plus
a naming contract (stable ID → deterministic filename) so any generator can
consume it: positive prompt, negative prompt, aspect ratio, palette, and a
deterministic output filename per row. Image generation is usually reachable
from the CLI — see `antigravity-cli` for driving `agy` at scale, including the
resumable batch driver and its separate quota. Never ship placeholder art
labelled as final; if the images were not rendered, say so plainly and report
the count that exists against the target.
