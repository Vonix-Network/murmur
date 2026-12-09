<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Contract

- Pin board/tenant/workspace, owner, task scope, dependencies, retry policy, and effect authority. Keep secrets/private payloads out of task text.
- Tasks are bounded contracts with acceptance evidence and forbidden scope. Workers produce candidates; orchestrator/parent verifies artifacts and gates before completion.
- Separate local board proof from live board proof. A production CLI/system harness and channel double can prove local parsing, persistence, permissions, transitions, and one-message logic, but cannot prove that a live Discord message was created, edited in place, stayed in the intended thread, or carried the required task transitions. Require an authorized live transcript/message identity for those claims; if the route, credentials, portal authority, or transcript is unavailable, mark live proof BLOCKED/UNAVAILABLE rather than inferring it from offline tests, and keep Hermes acceptance/effect authority separate.
- When a product candidate contains its own runtime Kanban board, explicitly distinguish that board and its fixture trial from Hermes's live orchestration board. Inspect the live Hermes board before creating cards, avoid duplicating an existing or unrelated task, and report product-board evidence as offline/runtime proof unless a real Hermes task ID, worker run, artifact read-back, and independent checkoff exist.
- Never mark complete from a worker summary alone. Read back requested artifact, diff, tests, and candidate identity. Block on missing/stale/conflicting evidence.
- Reclaim stale claims only after inspecting heartbeat/run state. Do not duplicate active work or silently widen scope. For a coding task whose parent gate is hung, record the exact task/run identity, last log marker, process-tree evidence, and dirty-tree state; move the task to a blocked/recovery state rather than repeatedly polling it. After the owned process is conclusively stopped, create or route one successor recovery task in an isolated worktree with a bounded gate timeout, and keep commit/review children dependency-gated until fresh evidence exists.
- External effects, publication, deployment, credentials, billing, messaging, or destruction require separate owner authority.
- Treat worker/provider capacity as an operational dependency, not completion evidence:
  read the actual run result and artifact before retrying or reporting health. When a
  required lane is rate-limited, preserve the exact task contract, retry with a
  bounded smaller wave or lower concurrency, and record any authorized provider
  change; never infer success from a queued task, model label, or live claim alone.
- When the owner asks to finish a product's Kanban program, retain its full feature and integration scope alongside new bug reports; a current bugfix or UI pass does not replace the program. Reconcile overlapping board waves and existing candidate branches against source and executed user paths; a done card is a lead, not proof, and a blocked card is not permission to recreate it.
- For cross-surface product programs, make the shared protocol/runtime contract a
  parent dependency. Keep website, desktop, mobile, voice, and connector tasks
  disjoint until that contract is pinned, then gate the combined tree rather than
  accepting each client in isolation.
- Inspect the live board with `kanban_list` and `kanban_show` before creating or
  retrying anything. Validate that every assignee is a spawnable profile; do not
  assign work to a display label, stale alias, or non-spawnable role. When the
  owner selects one profile, route the whole graph through that profile rather
  than silently substituting manager or specialist identities.
- Encode stage order with real `kanban_link` parent edges, not titles, priorities,
  or prose. A foundation card must complete before consumers unlock; a fan-in
  card must depend on every candidate it integrates; verification must depend on
  the exact integrated candidate and any asset subcards.
- Treat automatic completion, timeout, and retry notifications as board signals,
  not instructions to create work. Inspect the existing task, run history, and
  filesystem before retrying or routing anything. If a retry is already claimed,
  leave it running and perform read-only inspection only; do not reset, clean,
  overwrite, force-close, or recreate the task or graph. If the requested artifact
  exists, read and verify it, annotate the existing card, and let the active retry
  close that card. Never force-close a card while a live worker claim owns it. If
  routing is corrected, block the superseded card with the owner's reason and keep
  its children gated.
- For generated asset packs, verify the actual artifact tree—not only the worker
  summary or manifest—including provenance, exact path set, dimensions, byte sizes,
  hashes, responsive variants, and rendered QA. Keep asset-candidate acceptance
  separate from product integration: record integration defects on the existing
  downstream card and do not mutate the canonical candidate during inspection.

For mixed-model task effort, live-vs-next-dispatch settings, finite-worker steering refusals, and dispatcher-cap interpretation, load `references/task-effort-and-finite-worker-observation.md` after checking the installed source.

Use the live `hermes kanban` CLI/tool schema and board state as authority; report task IDs and evidence, not orchestration prose.

### Per-task effort and finite worker observation

Use for mixed-model Kanban waves. This is a tested operational procedure, not authority to increase concurrency or alter routing. Recheck the installed source because the tool schema, CLI help and installed core can differ.

1. Discover with `terminal(command="hermes kanban dispatch --help; hermes kanban edit --help", timeout=20)` and `search_files(path="<Hermes source>/hermes_cli/kanban_db.py", pattern="def create_task|def set_reasoning_effort")`. Inspect the definitions before using them.
2. If the native tool/CLI lacks per-task effort but the installed public API supports it, use `kanban_db.create_task(..., model_override=<exact model>, provider_override=<exact provider>, reasoning_effort="medium")` through `kanban_db_connect.connect_closing()`. Read the task back and assert all three fields. Do not write raw SQL or change the whole profile merely to set one task's effort. This API path was executed successfully; it is not a proposed flag.
3. `kanban_db.set_reasoning_effort(conn, task_id, "medium")` applies to the NEXT dispatch only. A running attempt retains its committed session policy. Never report a live worker as medium based only on the new task field. Inspect sanitized selected policy fields or session-info effort, without dumping credential-bearing configuration.
4. Verify actual responding model/provider from session-model-usage metadata and actual edits from Git status/diff/HEAD. PID, heartbeats and configured model labels are not proof of a provider response. Count untracked new source files as well as tracked diffs.
5. Inspect `_tick_spawn_budget` in `hermes_cli/kanban_db_dispatch.py` before interpreting `max_spawn`. The tested implementation treats it as an active-worker ceiling as well as a spawn budget; a pass with max_spawn=10 did not admit the eleventh and twelfth tasks despite max_in_progress=12. Set any per-pass cap only within separately owner-authorized capacity, preserve memory-pressure guards, and do not permanently alter shared limits to run one wave.
6. Finite Kanban workers can refuse `prompt.steer_queued` with `unsupported_control`. If a probe submitted a temporary queued input first, cancel that exact still-queued admission with `prompt.cancel` and read back terminal/cancelled. Do not leave an unintended follow-up behind, inject via raw state writes, or claim a durable board comment was delivered into a live turn.
7. Read the actual worker error before classifying failure. The dispatcher can label an HTTP 529 overload as rate_limited/quota wall. That label does not prove exhausted billing/quota. Preserve candidate and exact route; use one fresh bounded same-route probe, and record HTTP 503/529 as availability evidence rather than silently switching model.

A task ending at review is a candidate, not acceptance. These observations do not relax independent verification, effect authority, scope or protected-data boundaries.
