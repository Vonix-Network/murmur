---
name: browser-game-one-shot-benchmark
description: Use when building or verifying a browser game.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/browser-game-one-shot-benchmark sha256:ddddff8b1416f839; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Browser Game One-Shot Benchmark

Proven end-to-end on a 3D rhythm runner (Vite + TypeScript + Three.js + Web Audio):
73 unit tests, 38 real-browser checks, shipped in one session. Use this for any
one-shot game build, and as the rubric when scoring someone else's.

## When to Use

- "Build a game from this one-shot prompt" / benchmark a model on a game build.
- A browser game where timing, fairness or audio sync matters.
- Any build that must be scored on evidence rather than screenshots.

## Architecture that makes the gates possible

Split so the parts that must be **correct** are testable without a browser:

```
src/core/    pure: constants, timing, generation, sim, solver. No DOM, no Three.js, no Web Audio.
src/render/  Three.js world. Positions derived from sim state, never its internals.
src/audio/   Web Audio sequencer; AudioContext.currentTime is the master clock.
src/game/    input map, storage, app state machine.
tests/       vitest over src/core only.
scripts/     Playwright probes; each writes a JSON report and exits non-zero on failure.
```

The simulation is a fixed-step pure function of `(state, inputs, dt)`. That single
decision is what makes seeded reproduction, headless solving and honest testing
possible.

## Non-negotiable rules

1. **One clock anchor, one conversion boundary.** Pin simulation time 0 to beat 0
   of the music. Convert master-clock time into sim time at exactly one place —
   where inputs enter. Passing master-clock times into a sim that counts from 0
   silently judges every input off-beat. Unit tests will not catch this; only a
   live browser run will.
2. **Derive steps from elapsed clock time, not accumulated frame deltas.**
   `pending = (clockNow - anchor) - sim.timeSeconds`, then step while
   `pending >= FIXED_DT`. A slow frame then costs frames, never seconds.
3. **Freeze the sequencer through the count-in.** Start music and simulation on
   the same instant, or the downbeat sits N beats off the hazard grid.
4. **Every hazard on a beat shares one kind.** Otherwise a beat can demand a jump
   *and* a slide: unwinnable. Validate it.
5. **Min gaps come from real pose durations.** A 1.75-beat jump arc cannot be
   re-demanded at 1.5 beats. Derive the constants from the physics.
6. **No hazard on a gate beat.** Gates own their beats; the player must never read
   a hazard and a timing cue in the same instant.
7. **Prove solvability by replay.** An expert policy emits an input script; replay
   it through the real sim. Survival is the proof, not the generator's intentions.
8. **Validate structurally, return strings.** `validateSegments()` returns
   human-readable violations, not a boolean — a failing test must say what broke.

## Server-authoritative multiplayer builds

When the game has an authoritative Rust/Node server and a browser client, the
correctness surface moves off the renderer and onto the wire contract. Full
depth in `references/server-authoritative-multiplayer.md`; the rules that must
hold in every such build:

1. **Pin the unit of work on the actor, never re-derive it per stage.** A
   multi-stage pipeline (claim → build → bake → cut → box → deliver) over a
   shared order list will cross wires the moment two tickets exist, because each
   station independently picks "the first matching order". Store
   `working_order: Option<u64>` on the player at claim time and have every later
   stage read that pin. Symptom of getting this wrong: a stage scores 0 despite
   perfect input, and the scorecard grades an order the player never touched.
2. **Adjacent-tagged serde unit variants silently drop a `payload: {}`.** With
   `#[serde(tag="type", content="payload")]`, a variant declared `UseSkill`
   expects *no* content key, so a client that always sends
   `{type, payload:{}}` has that message rejected by `from_str` and the handler
   never runs — no error surfaces, the feature just does nothing. Declare
   argument-less messages as empty struct variants (`UseSkill {}`) so both shapes
   deserialize. Verify by asserting the effect, not by reading the enum.
3. **Backfill bots must yield on explicit station claim, not on role equality.**
   A newly joined player carries the default role, so counting `role == Cook`
   makes the bot stand down before the human has chosen anything and the kitchen
   silently stalls. Add a `role_selected` flag set only by `SelectRole` and count
   staffed stations from that.
4. **Emit the debug handle as data, and grade through the real UI.** Expose a
   read-only `window.__SS_DEBUG__` (scene, snapshot, me, teleport) for probes,
   but prove every station by dispatching real key/mouse events at the real
   controls — a debug-API suite passing while the overlays never open is the
   classic failure.
5. **A large spec prompt's claims about an existing system are unverified.**
   Read the live source before wiring an integration: one spec demanded salted
   SHA-256 for an app that actually stores bcrypt cost 10 in SQLite behind an
   HttpOnly cookie. Implement against what the code does, and if the owner defers
   the integration, delete the half-built seam rather than shipping uncompiled
   plumbing.
6. **The owner's "review and fix" on a coupled sim is sequential work, not
   parallel.** Isolated artifacts (a math audit, a new test file) fan out well to
   other agents; the world state machine does not. Three successive "fixes" to
   throughput each caused the next defect (backpressure caused fires; a second
   cook caused oven contention), and a second writer in that file makes the
   regressions harder to attribute. Keep one mind on the coupled core and hand
   out only genuinely independent work.

## "visually and physically 0 defects" means an auditor, not an opinion

When the owner sets the bar at **zero defects** ("visually and physically 0"),
an eyeball pass and a screenshot review both fail the standard — they sample what
happens to be in frame and cannot count. Build an auditor that walks the live
scene graph in the browser and classifies defects objectively. Render-pipeline
traps that make a scene look broken are in
`references/visual-fidelity-and-scene-audit.md`.

Expose `window.__SS_DEBUG__.audit()` returning per-class findings, then run it
headless so the number is repeatable:

| Class | Test |
|---|---|
| `floating` | object base above the floor with no solid column beneath it |
| `outside` | centre beyond the map's own LAYOUT bounds |
| `untextured` | lit material with no albedo map on a **large** surface |
| `unlitLarge` | `MeshBasicMaterial` on a surface too big for a decal |
| `tiny` | sub-decimetre debris below head height |

Rules that make the audit trustworthy:

1. **Audit the auditor before you trust its count.** The first run reported 224
   floating objects; 104 were resting on the floor. The ground plane sits at
   `y=-0.02`, so a support test bounded at `> 0.1` excluded the only thing
   supporting them. Every defect class needs a known-good control that reads clean.
2. **A child is supported by its parent group.** Oven glow panels and progress
   bars hang inside a housing standing on the floor; judging them against world
   support is a false positive. Skip meshes whose parent group is ground-based.
3. **Deliberate exceptions must be tagged, not excused.** Service markers and
   crate-pad rings are *intentionally* unlit (a marker that dims with the sun is
   useless) and glass panes are intentionally map-free. Tag them
   `material.userData.overlay` and teach the auditor to honour the tag — the
   alternative is drowning in false positives until someone disables the check.
4. **Raise the threshold until only real defects remain.** A flat colour on a
   1×5 m crosswalk stripe is correct art; the same on a 40 m wall is a
   placeholder. Gate `untextured` on minimum dimension AND area, not dimension.
5. **Fix in classes, not one-by-one.** Group findings by shape and colour, map
   each group to a texture preset or surface, re-run. 224 → 27 → 11 → 0 took four
   passes because each pass fixed a whole class.

Pair it with a **physics probe** ordered so it cannot pass vacuously: collider
count matches the map, the capsule rests on the floor while grounded, the
controller actually MOVES in open space, and only then that a wall and a counter
stop it. Without the "actually moves" step, "stopped before the wall" is
indistinguishable from "never moved".

## Delivering a multi-feature spec under time pressure

Build the headline systems the spec is *about* first — the gameplay loop, the
stations, the cinematic — and keep integration plumbing that the owner has not
prioritised for last. Infrastructure built against a store that is mid-migration
is work that gets thrown away, and the owner reads it as "not much new". When a
feature is explicitly deferred, remove the partial module instead of leaving dead
code; hand the contract over as a document with the questions you need answered.

For an explicitly ordered remaster, keep each phase a playable vertical slice. Run lint, build, tests, the real browser path, and the requested pixel review on that candidate before the authorized commit/push and the next phase. Keep the build-state document and changelog current. Report each phase in four buckets: **Playable** (what the player can do), **Verified** (what was exercised and what passed), **Substituted** (what stands in for the requested design or asset), and **Stubbed** (what is incomplete or still a placeholder). Keep unrun gates explicit; a procedural mesh does not count as an authored asset pass.

## Real-browser gates

`readPixels` in a later task returns zeros: the drawing buffer is cleared on
composite. Expose `sample()` on the debug harness that **renders and reads back in
the same JS task**. Sample twice and compare a coarse fingerprint to prove animation.

The harness (`window.__g`) should expose: `state()`, `start(seed?[, emptyTrack])`,
`input(action, atBeat?)`, `skipCountdown()`, `kill()`, `sample()`, `audio()`,
`benchStep(n)`, `forceClock(source)`, `visiblePanels()`, `centreIs(panelId)`.

### Verify through the real UI, never only through the debug API

This is the most expensive lesson here. A suite that drove the debug API passed
38/38 while the shipped UI was **completely broken**: clicking anything did
nothing because every overlay panel was permanently visible and stacked.

Two rules, both mandatory:

1. **Never pass `--autoplay-policy=no-user-gesture-required`.** It bypasses the
   audio-gate panel, which is exactly where overlay-stacking bugs surface. Launch
   with only `--no-sandbox --use-gl=swiftshader --enable-unsafe-swiftshader
   --mute-audio` and drive the audio gate with a real click.
2. **Click the real buttons** (`page.click('#btn-settings')`), then assert the
   overlay invariant: **exactly one panel visible, and it owns the viewport
   centre**. `visiblePanels()` must measure `getBoundingClientRect().height > 0`,
   not just the `hidden` property — a panel can be `hidden` and still painted.

Also assert that the fatal panel is NOT shown on the audio-blocked path: blocked
audio is a degraded-but-playable state, never an app failure.

**For in-world controls, keyboard success does not prove pointer play.** Walk to the station in the built candidate, capture the actual interaction camera, click the labeled 3D controls with real pointer input, assert the action and visible result, then exit and prove movement is restored. Check labels and readouts for angle, occlusion and clipping in the captured pixels; an active raycast target hidden behind geometry is not a usable control. For a modal replacement, verify the old remote entry and gameplay overlay are gone. Use `raw-cdp-ui-inspection` for the browser harness and `references/server-authoritative-multiplayer.md` for transaction read-back.

### The `[hidden]` cascade trap (breaks the whole UI silently)

```css
.overlay { display: grid; }   /* author rule */
[hidden]  { display: none; }  /* user-agent rule — LOSES to the author rule */
```

Setting `element.hidden = true` then does nothing visible, and because the overlay
re-enables `pointer-events`, the phantom panel swallows every click. Always ship:

```css
.layer[hidden] { display: none !important; pointer-events: none !important; }
```

Symptom to recognise: several panels stacked at once, and an error dialog whose
body text is **empty** — blank text proves nothing threw, so suspect the cascade
before suspecting logic.

### Never disable the input listener per phase

Phases are routed inside the input handler, not by detaching the listener. If you
`setEnabled(false)` on the menu, Space cannot start a run; disable it in
calibration and the tap drill can never register a hit. Toggle behaviour in the
handler, keep the listener attached.

The `emptyTrack` flag matters: a probe that measures the clock on a live track
will watch the run die and then read "drift" from a simulation that correctly
stopped. Measure clocks on an empty track.

Assert at minimum: boots with no console/page errors; WebGL renders with
substantial non-background coverage; the image changes over time; real `keydown`
moves the character; a held key does **not** repeat discrete actions; a
beat-precise input is accepted and a mistimed one is not; pause freezes the clock
and resume restores input; blur and tab-hide pause; resize survives; object count
stays bounded.

## Headless Chromium without root

Playwright's Chromium commonly fails on bare Linux with `libnss3.so` /
`libnspr4.so` missing, and `sudo` may be unavailable:

```bash
mkdir -p ~/.local/chrome-libs && cd ~/.local/chrome-libs
apt-get download libnss3 libnspr4
for d in *.deb; do dpkg-deb -x "$d" .; done
export LD_LIBRARY_PATH="$HOME/.local/chrome-libs/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
```

`ldd` keeps printing `not found` because it ignores `LD_LIBRARY_PATH` resolution
the same way; verify by running `chrome --version` instead.

## Reproducing an owner-reported gameplay defect (multiplayer / server-authoritative)

"It lags and the GUI keeps reloading" is two claims that need two different instruments.
Do not theorise; instrument the page and let the numbers convict. Two Playwright clients on
an isolated server port, each page instrumented **before** play, is enough.

Instrument per page:

- `MutationObserver` on `document.body` — count mutations and records.
- `PerformanceObserver({type:'longtask'})` — count and list blocking tasks.
- A wrapper around the app's own `render()` recording call count and duration.
- `resource` timing entries filtered to the asset directory — request count **and
  `transferSize`**, which is how you prove re-downloading.
- A `class` observer on `document.body`, pushing `{t, inMatch}` on every change: the
  cleanest way to catch "it went back to the home screen" without guessing at intent.
- `page.on('pageerror' | 'console' | 'requestfailed' | 'framenavigated')` and a WebSocket
  frame logger recording in/out type and sequence numbers.

Then drive real actions (click real move buttons, click End Turn) and snapshot state
after each one. Reading rate-of-change of the counters is what separates lag from a stall.

Two failure modes this catches that a debug-API suite never will:

- **Every render re-downloads its art.** `cache-control: no-store` on static assets plus a
  render path that re-emits `<img src=...>` makes each state update re-fetch every
  illustration. The tell is tens of megabytes of `transferSize` and ~100 image requests in
  a single short match. Fix at the source (cacheable headers / stable media URLs), not by
  suppressing the symptom.
- **A connection-level event drops the player to the lobby.** Watch the `inMatch` flag
  transitions and correlate each transition against the WebSocket frames and server log
  around that timestamp. "Back to home screen" is often a server-side close or an explicit
  state message, not a client crash — and a page that never navigated proves it.

Cross-check the claim against the code path before fixing: an owner who says "normal
matches, not the guided one" is telling you two code paths exist, so diff them rather than
probing generic reconnect behaviour.

## Reporting performance honestly

State the renderer. If Chromium says `SwiftShader`, that is a **software
rasteriser** — the FPS is a worst case and must not be quoted as desktop
expectation. Report what the run actually proves: e.g. "game clock within ~4% of
wall time even at 9.7 fps; 10,000 sim steps in ~5 ms, so rendering is the
bottleneck, not gameplay". Measure the sim separately (`benchStep`) to make that
claim instead of asserting it.

Audio: a container has no sink, so `--mute-audio` is normal. You can verify the
context runs, notes schedule off a live clock, and the game is clocked by it. You
**cannot** verify it sounds good — say so.

## Keeping a long-lived world healthy

A world that must stay up while nobody plays fails differently from a game played
in a 60-second session: the store rating slides, orders pile up that no station can
complete, and backfill bots deadlock each other. Depth in
`references/persistent-world-health.md`. The load-bearing rules:

1. **Adversarial timed events must not fire with zero players.** A critic/inspector/
boss challenge can only time out into an empty room, bleeding rating from a shop
that is running fine. Gate those clocks on crew presence; keep ambient sim running.
2. **Every walk-out path must cancel its ticket**, and a continuous reaper must
   catch the rest. Match carried work by order id, never by a global "bot holds
   something" boolean, and any backstop cap may only drop unclaimed orders.
3. **Bots sharing a role collide on shared resources.** Reserve the resource
   (`claimed_by`), release on a lost race and on yield; a human replaces one bot,
   not the whole role; a station step that can fail needs an `else` that gives up.
4. **A bot holding work must commit to it.** Re-evaluating priority every tick
   makes it oscillate between the rack and a nearer table and never deliver.
5. **Shortage is capacity, not tolerance.** When demand structurally outruns
   throughput, add a station hand or apply host backpressure — do not loosen the
   patience clock to hide it.

Measure with a rating ledger before touching anything; several penalties compound
and intuition picks the wrong one.

## Verification gates as a script

When a spec names a `scripts/verify_all.sh` with numbered gates, write it and run
it — and expect the gate to be right about your tree before you defend it.

- **A placeholder scan will hit vendored libraries.** `grep -rn 'todo!' static/`
  matches three.js' own comments. Exclude `vendor/` by directory and say why in the
  script; do not delete upstream comments to make a check green, and do not
  disable the gate.
- **The scan cannot scan itself.** A script containing the patterns it greps for
  matches its own source; scope the grep to the product tree.
- **Add fields with the test tree in mind.** Widening a config struct breaks every
  struct literal in hand-written integration tests — grep `tests/` for the type
  before changing it, and re-run the gate rather than assuming it compiles.
- **A gate that fails on a stale port is a harness bug, not a product bug.** Probe
  the port first, report it, and pick the next free one.
- **Verify the served bytes come from the tree you just built.** A leaked server from
  an interrupted run keeps serving the *previous* staged static copy, so every
  browser assertion tests old code while the working tree looks correct. Grep the
  advertised URL for a marker that exists only in the new build before believing any
  failure:

  ```bash
  curl -fsS "http://127.0.0.1:$PORT/" | grep -q '<an id only the new index.html has>'
  ```

  This produced rounds of phantom station failures against a stale process. Any
  isolated-run wrapper should copy `static/` to a scratch dir (so the run cannot
  touch the repo), then assert the served page contains a current marker.
- **Screenshots are evidence, not the contract — make them opt-in and non-fatal.**
  Repeated `Page.captureScreenshot` on a shadowed ~780-mesh scene starves software
  GL, and one slow composite aborts a gate whose assertions were all passing. Gate
  captures behind an env flag (`SS_SHOTS=1`), wrap each in a bounded timeout, and
  split a dedicated single-shot-per-state capture script for the deliverable images
  from the assertion gate. Force frames by polling the app's own frame counter with
  layout reads, not by screenshotting.
- Run the smoke gate in a scratch directory so it cannot touch the real save file
  or account DB.

## Pitfalls

- A test helper taking an absolute time while the test intends a duration makes
  physics tests pass vacuously; document the unit in the helper's docstring.
- Comparing an absolute sim time against a window length manufactures fake drift.
  Always compare deltas over the same window.
- `write_file` refuses to overwrite a file it has not read in this task; `rm` then
  write, or use `patch`.
- Long single-line patches can splice a comment into a statement; re-read after
  patching and re-verify with `tsc`.
- Bundling Three.js as one chunk trips Vite's 500 kB warning. Acceptable for a
  prototype; note it as the next step rather than hiding it.
- Never claim legal clearance. Say "provenance statement, not a legal opinion" and
  keep the working title explicitly uncleared.

## Acceptance checklist

- [ ] `tsc --noEmit` clean, `npm test` green, `npm run build` produces `dist/`
- [ ] Browser suite green against the **fresh build**, not a dev server
- [ ] Browser suite **clicks real buttons** and asserts the one-panel overlay invariant
- [ ] Audio gate exercised with a real click (no `--autoplay-policy` bypass)
- [ ] Solvability replayed (not asserted) across several seeds
- [ ] Perf and clock probes run; renderer named; unverified paths listed
- [ ] Candidate digest recorded; limitations section honest
- [ ] Zero binary assets, or each one licensed and attributed

## Vehicle and embodied-interaction slices

For a 3D browser-game feature that puts the player inside a vehicle or other
moving rig, treat interaction as a cross-layer candidate: shared protocol,
server validation/presence, renderer, enter/exit, seating, controls, collision,
HUD state, and safe exit placement must all be exercised before completion.
Use `references/vehicle-interaction-and-visual-gates.md` for the reusable
protocol seam, active-vehicle self-collision guard, bounded browser probe, and
separate pixel gate. Do not claim through-window visibility or no clipping from
source geometry, DOM state, or a functional drive probe; those properties need
pixel-grounded evidence tied to the exact frame. Restore mutable fixtures from
their pre-probe hash and record any unavailable visual gate explicitly.

## Sharing the preview with the owner

Serve the built `dist/` bound to all interfaces, then verify the URL the owner
will actually open — see `live-preview-share` for the delivery lanes.

- `vite preview` **403s any unrecognised Host header**, so a tunnel hostname fails
  with "This host is not allowed" until you set `preview.allowedHosts: true` in
  `vite.config.ts`. Harmless for a preview; it never affects a real deploy.
- On WSL2 with `networkingMode=mirrored`, Windows cannot reach the WSL port at all
  (`localhost` and the LAN IP both time out) because the Hyper-V VM firewall has
  `DefaultInboundAction: Block`. Don't burn the turn on firewall rules — tunnel it.
- In a Playwright script, do **not** name a variable `URL`: it shadows Node's
global `URL` class and `page.goto()` fails with `URL.canParse is not a function`.
- Verify the public link itself with real keystrokes (`scripts/verify-public-link.mjs`),
  not just `curl` returning 200.

### Long-lived LAN preview and visual-review freshness

When the owner asks for a continuously available LAN preview, bind the dev or preview
server to `0.0.0.0` (or the explicitly requested host interface), keep one named
process alive, and report the exact URL and port. Do not treat a localhost-only
listener, a successful startup line, or an HTTP 200 as proof that the owner's path is
usable. Read back the listener, open the exact LAN URL in a real browser, exercise the
initial route, and verify a current source/build marker so a leaked process cannot make
an old candidate look current.

Keep the preview synchronized with the working tree without replacing browser QA:
after every verified visual slice, confirm the served marker or HMR update belongs to
that slice and capture a fresh screenshot from the same URL. If the port or process
changes, report the new URL rather than leaving the owner with a stale link.

For an owner-requested named vision model, prove the route at the launcher or completion
metadata and preserve the actual model/provider identity with the screenshot evidence.
A prompt saying "use model X", a CLI flag accepted by a wrapper, a PID, or a textual
review alone is not model or image-delivery evidence. Require a nonempty pixel-grounded
result tied to the labeled current screenshot; keep visual findings, source findings,
and unverified runtime claims separate.
