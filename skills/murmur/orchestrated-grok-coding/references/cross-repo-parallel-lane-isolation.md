# Cross-repo parallel lane isolation (multi-domain builds on production repos)

Reusable recipe when a build spans MULTIPLE separate canonical production repos (e.g. a
Minecraft mod + a backend service + the public website) and the owner wants all phases in
parallel via Hermes subagents with ONE final Grok review afterward.

## One git worktree per lane, from the pinned production base

Before dispatching, create an isolated worktree per lane OFF the exact pinned base commit of its
production repo:

```bash
git -C /var/www/<repo> worktree add -b lane-<x>-<purpose> \
  /path/to/coordination/.../lanes/<x> <pinned-base-sha>
```

Why this beats working in the live tree directly:
- The live production repos are frequently DIRTY with unrelated pending edits that belong to
  other active work (e.g. admin-mui or website islands mid-change). A worktree at HEAD gives
  subagents a clean, disjoint tree so they never carry, overwrite, or even *see* sibling changes.
- Live tree edits by subagents would mix unrelated dirty state back in and muddy the candidate/
  parent-gate read-back. Isolation preserves the owner's/siblings' in-progress work.
- The pin is the immutable base; each lane's commits are reviewable in isolation before any
  merge/apply decision. Parent owns reconciliation and effect authority (NOT the worktree).

Every subagent brief must state explicitly: "The live <repo> tree at /var/www/<repo> is
OFF-LIMITS; you are isolated here." so a worker never mistakes its lane worktree for the
production root.

## Self-contained brief-to-disk per lane

Subagents know nothing of the parent conversation. Write a FULL, self-contained spec to the
lane's `.workflow/BRIEF-<lane>.md` (mission, canonical context facts, scope, hard constraints,
build/test commands, git discipline, required RESULT schema, forbidden effects), then pass ONLY
the file path in the delegation `goal`/`context` — do not inline a giant prompt. This keeps the
parent conversation slim and gives each worker the same durable ground truth it can re-read.

## Route: Hermes subagents implement in parallel, then ONE final Grok review

When the owner picks "all phases in parallel via Hermes subagents, and just Grok reviews after,"
this INVERTS the usual role split (Hermes implementing, Grok as final verifier instead of Grok
as implementer). Enforce the standing VEco-style preference:

- Grok 4.6 does ONE large full-codebase review AFTER all implementation units land. NO
  incremental per-lane Grok reviews.
- Do not dispatch Grok's second eye until all lanes/modules/config-pack land and parent gates
  pass. Launching it early wastes the single full-review shot and risks reviewing a moving tree.
- Keep each lane's candidate, acceptance record, and effect authority separate. Grok's verdict
  inspects the exact frozen candidates; it is a review only, never an implementation or effect.

Parallelize the implementation lanes with `delegate_task` (multiple tasks in one call), not by
serializing them. Each lane is an independent unit because the worktrees are disjoint.

## Recovery: a lane that fails on a transport/API timeout may have delivered nothing

Parallel `delegate_task` subagents aborting with a non-streaming API timeout often still emit a
final `{"status":"candidate_complete"}` line in their transcript — but that status is MEANINGLESS
because the call died mid-flight. One lane in a wave produced that status while its worktree had
NO commits, NO result file, and NO source change; another wrote only the migration before dying.
NEVER re-dispatch or report on a failed lane's claim alone. Before deciding anything, reconcile
the lane's actual state:

1. `git -C <lane> log --oneline -6` and `git -C <lane> status --short` — what commits/changes
   actually landed, if any.
2. Check the durable `RESULT-<lane>.md` exists and is populated, not just claimed.
3. Check the shutdown transcript tail for `final status=failed ... Non-streaming API call timed
   out` to classify transport-abort vs code-failure.

Classify each failed lane as EMPTY (no real work), PARTIAL (usable committed/uncommitted files
survived), or CODE-FAILURE (transcript shows an explicit tool/build error — different handling)
and act accordingly.

### EMPTY lane → re-dispatch with verified anchors, not a blind copy

If a lane returned nothing, do not just resend the same brief. The first failed attempt is itself
diagnostic: the worker spent its budget RE-EXPLORING the large production codebase instead of
writing code. Re-dispatch with a hardened brief that (a) pins the exact verified file anchors
(auth exports, schema line numbers, migration slot, mount wiring, test runner) so it does not
re-explore to reconfirm them, and (b) states an explicit WRITE-CODE-EARLY work order
(migration → module → wiring → tests → run).

### PARTIAL lane → successor inherits the partial state, never restart

If real commits/uncommitted files survived the timeout, dispatch a SUCCESSOR that CONTINUES the
exact state rather than a fresh implanter:

- Enumerate in the successor brief every artifact already delivered (files, commit hash, helper
  added) and mark it "already done — do not redo."
- State precisely what remains (pages never started, an unwritten route module, the
  run-never-executed typecheck/build) and an explicit todo ordering drawn from the dead worker's
  own todo_list if one exists.
- Verify the partial foundation is coherent before building on it (a large typed client or shell
  may be complete and usable even though the worker died before the pages).

### Large backend route modules: split into small single-deliverable units

A production Express/Node route module (auth'd server routes + player routes + security + wiring
+ tests) is big enough to repeatedly blow the per-call window on a timeout-prone model route.
Split it into multiple SMALL fast units (1 create `routes.js` with contracts pre-answered in the
brief; 2 wire into mount + tests; 3 run), each with ONE deliverable and contracts pre-certified
so the worker does not re-explore. Small units that finish in one window succeed where one
monolithic worker fails twice identically.

### Cross-lane client/backend wire contract: reconcile SHAPES, not just paths

When a UI-client lane and a backend lane are built in parallel against each other, they drift on TWO levels: endpoint PATHS and response SHAPES. Reconciling only the paths is not enough — a client whose normalizer expects `player.username` + `state.*` + `homes:[...]` will render "Unavailable" against a backend that returns `{uuid, servers:[{server_id, overview}]}` even when every URL matches. The endpoint-path reconciliation is a necessary but insufficient pass.

Before declaring parallel client+backend candidates complete, adjudicate the wire contract explicitly at both levels:
- **Paths**: does every client call (`panelApi`) target a route the backend actually mounts, with the right auth mode (a client calling a SERVER-KEY bridge route via a session is a real auth contract bug)?
- **Shapes**: map each client normalizer's expected fields (player/uuid/username, state, vitals, and the plural arrays you match on — `homes`, `deaths`, `actions`, `tiles`, `containers`) to what the backend actually returns. Name any mismatch and choose the authoritative side (prefer the minimal coherent change: a single-overview backend response for the one-linked-UUID player beats a fragile client that must unwrap a servers array).
- **Methods & payloads**: client POST vs backend PUT, client field names (`type` vs `action_type`, `home_name` placement) vs backend required params like `server_id`, and any missing sub-route (e.g. a `map/tiles` route the client calls but the backend never mounted).

Prefer to catch this at pin time by declaring the wire contract (both endpoints and response JSON shapes) in each lane's brief up front; if not, treat the endpoint/shape adjudication as a named open item handed to the final reviewer rather than silently accepting the drift.

Confirm each lane owns only its own directory and never reads siblings' live transcripts or
artifact paths as input. A multi-lane build where workers can see each other's partial state
encourages threads to coordinate off unflushed output or to touch a sibling's file. Enforce the
one-lane-one-worktree boundary in the brief and reconcile every changed path only after the
wave completes.
