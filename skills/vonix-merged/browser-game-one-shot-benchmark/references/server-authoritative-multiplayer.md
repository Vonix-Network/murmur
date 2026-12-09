# Server-authoritative multiplayer: contract, pipeline, verification

Depth for builds where a Rust (or Node) server owns the world and a browser
client only renders snapshots. Applies to co-op sims, restaurant/tycoon games,
anything with jobs, orders, or staged production.

## Wire contract

- One enum per direction, adjacently tagged so JSON is deterministic:
  `#[serde(tag = "type", content = "payload")]` on both `ClientMessage` and
  `ServerMessage`.
- **Argument-less variants must be empty struct variants** — `Ping {}`, not
  `Ping`. A client that unconditionally sends `payload: {}` gets a hard serde
  rejection on a bare unit variant, the socket handler logs at debug level, and
  the feature is simply dead with no visible error. This cost a whole debugging
  cycle on a class skill that "did nothing".
- Snapshot DTOs are separate structs, rebuilt every tick from authoritative
  state. Never serialize internal entities directly: it couples the wire format
  to private fields and leaks data the client has no business seeing.
- Send directed messages (paychecks, scorecards) over the same broadcast channel
  with a routing prefix, or keep a per-connection `mpsc`; do not add a second
  protocol for them.

## Staged pipeline: pin the work unit

Every multi-stage flow needs one owner. The failure mode is subtle and produces
wrong *scores*, not crashes:

```text
claim_ticket  → stores working_order on the player          (pin created)
submit_build  → requires working_order, stage == InQueue
insert_oven   → binds working_order to a specific deck
remove_oven   → attaches gauge to working_order's build
submit_cuts   → writes chords onto working_order's build
seal_box      → stamps destination on working_order
pickup        → moves working_order into the carry stack
deliver       → grades working_order's spec vs its build, clears the pin
```

Each stage validating "the first order matching this status" instead of the pin
means stage N can act on a different order than stage N-1. With one player the
bug hides; with two tickets it grades the wrong pizza and the cut score reads 0
while the drawn geometry was perfect.

Rules that follow from this:

- A stage that cannot find its pinned order must **refuse with a reason**, never
  fall back to another order.
- Clear the pin only on completion or explicit abandon.
- Keep the claim-time truth (`spec`) and the player's assertion (`claimed_spec`)
  separately on the order. Grading uses the truth; the scorecard can then show
  the mistake instead of blocking it at the register.

## Deterministic reference builds for tests

A "perfect" fixture must actually score 100, or every threshold assertion is
measuring your generator instead of the grader. When a spatial metric penalises
clumping, generate the fixture on the documented legal radii (`[0.34, 0.56,
0.72, 0.84]` inside a `[0.20, 0.86]` band) rather than at random — a first
attempt scored 98.6 and looked like a grader bug.

## AI backfill that never stalls the chain

- One bot per job, each a waypoint state machine over the *same* world
  coordinates humans use. Not timers on a spreadsheet: positions must be
  observable in snapshots or the "physicalized" claim is false.
- Bots take work through the same server-side capabilities as players, so they
  cannot invent stock or skip an oven.
- Yield on `role_selected`, not role equality (see SKILL.md). On yield, return any
  held ticket to the shared queue rather than deleting it.
- Route work to the bot that owns the station: beverage tickets to the fountain
  handler, not into the oven queue — a ticket no producer can complete deadlocks
  the line. Give every order kind a named producer and assert it.

## Station presentation

Follow the brief's interaction surface. If it allows a 2D overlay for a precision gesture, keep the canvas at a fixed logical size and scale with CSS so pointer normalization stays stable. If it requires embodied play, put controls and outcome on the station itself; test from the normal approach and interaction camera, not by opening it through a hidden test hook. In both cases, the client collects inputs and renders feedback; the server decides the outcome.

For an existing server-settled game moving into the scene, keep rules and pricing unchanged unless the brief changes them. Bind pending visual state to the exact station and action, not the current selection: a snapshot can rebuild the mesh before the receipt arrives. Drive one real action in an isolated save, capture its request and receipt from the browser, and reconcile the reported player, owner and fee deltas with fresh authoritative balances. Compare the rendered result with that same receipt. A successful keyboard path proves the server round trip, not the pointer path, multiplayer sync, or an owner's dashboard.

## Verification harness shape

Three layers, each cheap and independent:

1. **Unit tests on the pure math** — the grading engine, XP curve, geometry. No
   socket, no browser. This is where thresholds live.
2. **A WebSocket harness** driving the real protocol through a full pipeline,
   asserting each stage's effect on the snapshot and finally the scorecard and
   RPG rewards. Print the server's own error notifications so a rejection names
   its cause.
3. **A returned scorecard sanity check**: mean == average of the four pillars,
   payout and XP non-zero, and a high mean awards the star. That catches column
   swaps a per-pillar range check cannot.

Poll for state changes rather than sleeping a fixed time; assert on the table's
or order's own state field, not on a count read before the mutation settled.

## Process supervision

- Launch the server with the terminal tool's own background mode; a
  `setsid`/`nohup` wrapper is refused and `pkill -f <binary>` matches your own
  command line and kills the shell. Kill by PID from
  `ss -ltnp | grep :PORT`.
- A harness run against a server that previous runs already drained reports
  nonsense (no free ovens, negative vault, no plots). Restart with a cleared save
  file before believing a failure.
