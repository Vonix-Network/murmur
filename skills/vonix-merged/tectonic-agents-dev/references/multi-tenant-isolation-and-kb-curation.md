# Multi-tenant isolation + shared-KB curation (Tecton)

Two architecture decisions made 2026-07-15, grounded in upstream Hermes sources +
implemented in the repo. Read before any "should we share one Hermes home",
"per-agent private knowledge", "dedupe the shared KB", or "verify submissions
before they hit the shared KB" work.

## 1. Multi-tenant isolation model (ADR-0001)

**Decision:** profile/process-per-tenant is the boundary. Do NOT route multiple
untrusted tenants inside a single shared `HERMES_HOME`. Repo doc:
`docs/ADR-0001-multi-tenant-isolation-model.md`.

### Why (upstream primary sources — re-verify if revisiting)
- **Hermes is natively single-agent.** Issue #7517 ("native multi-agent support")
  was **closed as not-planned**. Session keys are hardcoded `agent:main:`,
  `SOUL.md` is a single global path, memory is global `~/.hermes/memories/`.
- **Memory bypasses the hook system.** Issue #34352 ("Solving the Multi-Tenant
  Hermes Problem", OPEN, labeled `sweeper:risk-security-boundary`): *"No hook
  fires before a memory write. No hook fires before a memory read."* → no plugin
  can enforce per-tenant memory isolation inside one home without forking core.
  Documented failure = the exact public risk: an agent shared across a private DM
  and a public group leaks DM data into the group. Real incident in-thread: a
  content agent read competitor-monitoring memory and published it.
- **Profiles are the ONLY native isolation primitive.** Architecture doc:
  *"Each profile (`hermes -p <name>`) gets its own HERMES_HOME, config, memory,
  sessions, and gateway PID. Multiple profiles run concurrently."*

### Where Tecton already is
`provision.py` gives each tenant its own `HERMES_HOME` (`/opt/tecton/tenants/<slug>`)
+ unprivileged OS user (`tectonic_<slug>`) + systemd unit + the two-ring dir jail.
That IS the profile pattern, hardened beyond vanilla profiles (which share one OS
user). You're ahead on the security axis, not behind.

### The real optimization (not collapsing isolation)
Dedupe only READ-ONLY tenant-agnostic layers via RO bind-mounts / hardlinks —
the same link-farm trick `scratch_manager.py` uses for build jars:

| Layer | Today | Optimal | Share? |
|---|---|---|---|
| Hermes binary + venv | per-tenant copy | one RO base, bind-mount | yes (immutable code) |
| trust-gate plugin | copied per home | project `.hermes/plugins/` → RO copy | yes |
| baseline skill templates | DEEP-COPIED per home (`copy_if_missing`) | RO hardlink/bind | yes (canonical) |
| scrubbed global KB | already shared (DB) | keep | yes |
| **memory / sessions / config / secrets** | per-tenant | per-tenant (NEVER share) | **no — the boundary** |

Any dedup of skill templates MUST preserve the offline fallback: a tenant must
still boot if the shared layer is unreachable (that's why they're seeded today).

### Revisit trigger
Only re-evaluate single-home if upstream lands the #34352 memory-hook fix (would
let a plugin enforce per-tenant memory isolation inside one home). Until then,
single-home = an owned fork on a public product.

## 2. Shared-KB curation pipeline (dedup + verify)

Repo doc: `docs/shared-kb-curation-pipeline.md`. Owner ask: "a cheap smart model
that all shared-KB submissions run through so it dedupes + verifies."

**Pipeline order (cheap → smart; safety before judgment):**
```
candidate
  → [1] deterministic privacy scrub   promote.scrub_payload / detect_*   FAIL-CLOSED
  → [2] exact content_hash dedup      ON CONFLICT (content_hash)         free
  → [3] cheap near-dup shortlist      promote.near_dup_score (Jaccard)   free
  → [4] LLM curator                   curator.curate_candidate           judgment
  → insert / merge / duplicate / reject
```
**The LLM is a DECIDER, never the privacy boundary.** By layer 4 the text is
already scrubbed; the model's worst case is a bad dedup/merge call, not a leak.

### Layer 3 — deterministic near-dup (`promote.py`, embedding-free)
- `similarity_tokens(text)` — NFC+lowercase+split, drop <2-char tokens, as a SET.
- `jaccard_similarity(a,b)` — |A∩B|/|A∪B|; empty∩empty = 0.0.
- `near_dup_score(ta,ba,tb,bb)` — `0.4*title_sim + 0.6*body_sim`, title terms
  folded into body sets. `is_near_duplicate(...) >= NEAR_DUP_THRESHOLD` (0.70).
- Calibration (real numbers): identical=1.0, reword≈0.75, distinct≈0.04 → 0.70
  sits safely in the gap.
- Wiring: `QueueStore.find_near_duplicate(kind,title,body)->bool` declared
  `find_near_duplicate: Any = None` on the Protocol (so exact-hash-only stores
  still type-check); `drain_queue` probes via `getattr` — absence = exact-hash
  behavior, fully backward compatible. A near-dup is counted as a duplicate
  (promoted queue row, no new global insert), same accounting as a hash collision.

### Layer 4 — LLM curator (`researcher/curator.py`, pure)
`curate_candidate(kind,title,body,shortlist,model_fn)->CuratorDecision`, `model_fn`
INJECTED (no I/O in core; unit-testable with a stub function). Model returns
STRICT JSON `insert|duplicate|merge|reject`. Two mechanical safety rules:

1. **Merge text must be CLEAN ON ARRIVAL.** Re-scrub model-proposed merge text;
   if the scrub CHANGES ANYTHING or any residue/name check trips → REFUSE the
   merge, downgrade to a safe `duplicate`. Why stricter than a normal scrub: a
   hard identifier (IP/path) gets *generalized* so `detect_tenant_data` passes,
   but an inline free-text name in prose ("player Steve") is NOT caught by the
   key-scoped name scrubber. So "cleanable" ≠ safe; model text must arrive clean.
2. **Fail toward the deterministic decision.** Malformed JSON, unknown verdict,
   `duplicate_of` id outside the shortlist, timeout, or ANY exception → discard
   the model opinion, return deterministic fallback (insert if no near-dup, else
   duplicate of top match). `CuratorDecision.source` = "model" | "fallback".

Cost shape: the model runs ONLY on candidates that pass scrub AND have a near-dup
shortlist — not every candidate, not O(N²) vs the whole KB. A pgvector cosine
layer can later sit BEHIND the cheap shortlist as the shortlist generator; the
curator + safety rules stay unchanged.

### Tests (all pass; suite went 88→109)
- `test_promote.py` — near-dup scoring: order/case-insensitive, bounds, reword
  caught, distinct kept, threshold, identical=1.0.
- `test_researcher_pipeline.py` — drain dedup: reword collapses to 1 row; distinct
  both insert; **exact-hash-only store unaffected** (proves the hook is optional).
- `test_curator.py` — every verdict honored; every failure/untrusted path falls
  back; **merge with tenant data is refused**; id outside shortlist rejected.

## 3. Admin control panel (ops) — TWO entry points, FULL operator coverage

- `scripts/tecton-admin.py` = non-interactive subcommands (the reusable primitive
  layer: secure `DB` helper, parameterized queries, confirm gates, numeric
  validation). This is where DB logic lives.
- `scripts/tecton-tui.py` = menu-driven Control Panel. Imports tecton-admin by
  path (hyphenated filename → `importlib.util.spec_from_file_location`, a plain
  `import` fails), REUSES its primitives, and adds interactive menus. Both are
  stdlib-only (no textual/rich/curses — runs anywhere the control-plane runs),
  read `DATABASE_URL` (must be the admin/BYPASSRLS `tecton_admin` role for
  writes), NEVER print the secret; the TUI does a `SELECT 1` startup check.

### "100% configurable" = everything an operator SHOULD safely edit — NOT all 37 tables
When the owner asks for "fully configurable through the admin panel," the correct
target is NOT literally every table. The schema has 37 tables; several are
machine-managed and hand-editing them corrupts state or breaks security
invariants. Give the honest coverage map, then build the safe set.

**TUI write menus (G1–G6, built 2026-07-15):**
- **Models** (`model_prices`) — list/upsert/delete raw $/Mtok.
- **Agent default models** (`agent_default_models`) — list/set/delete per agent.
- **Per-tenant agent config** (`agent_configs`) — set enabled/trust/model_tier.
- **Pricing knobs** (`entitlements`) — margin / BYOK fee / credit value, platform-
  wide or per tenant.
- **Tier ladder** (`stripe_price_tiers`) — list/set/delete stripe_price_id↔tier.
- **Tenant lifecycle** (`tenants`) — set tier/status/trust/key_mode, enum-validated
  (tier accepts `free` even though the `tier` ENUM is 4 paid values — `free` is
  stored as plain text), confirm-gated. Column name interpolated from a fixed
  menu-key allowlist (safe); the VALUE is always bound.
- **Custom providers** (`custom_providers`) — list/remove (secrets never shown).
- **Org profile** (`org_profiles`) — timezone / payg toggle.
- **Shared-KB curation** (`kb_promotion_queue`/`kb_entries`/`shared_skills`) — list
  pending queue, reject a candidate, delete a bad entry/skill.

**TUI read views (V1–V7):** game servers, connections, ssh_targets (host/status;
NEVER keys), invoices + credit_ledger, audit_log, users + memberships, and a
diagnostics screen (DB row counts + control-plane `/healthz` `/readyz` via stdlib
`urllib`).

**Deliberately EXCLUDED (footguns — leave machine-managed):** `agent_tokens`,
`provider_keys`, `password_reset_tokens`, `email_verification_tokens`,
`stripe_events`, `stripe_checkout_claims`, `stripe_customer_bindings`,
`billing_reservations`, `sessions`, `chat_messages`. Editing auth/token/stripe-
ledger rows by hand corrupts state.

### Graceful-degrade-on-permission-denied (a FEATURE, keep it)
`_simple_view` wraps every read in try/except and prints
`(unavailable: permission denied)` instead of crashing when the current DB role
can't SELECT a table (e.g. running with the app role, not `tecton_admin`, on
`invoices`). This is correct: the panel degrades gracefully; run with the admin
URL for full coverage. Do NOT "fix" it by widening grants.

### PITFALL: verify column names against migrations BEFORE writing view/write SQL
Cost real rework this session — I GUESSED column names from table purpose and
several were wrong, only surfacing at runtime as `column does not exist`:
`invoices` has `stripe_id/issued_at/url` (NOT `amount_usd/created_at`);
`credit_ledger` has `amount/balance_after/note/ts` (NOT `delta/reason/created_at`);
`audit_log` has `ts/actor/tool/target/decision/detail` (NOT `action/created_at`);
`kb_promotion_queue` has NO `rejected_reason` column (reject just sets `status`).
RULE: before adding any SELECT/UPDATE against a table, grep its `CREATE TABLE` in
`control-plane/migrations/` and read the exact columns — never infer them.

### Extending the panel
Add a `cmd_*` function to `tecton-admin.py` (primitive layer) then a menu entry in
`tecton-tui.py`; never duplicate DB logic. Keep the agent-id list (6 tenant agents:
orchestrator/server_manager/support/moderation/developer/code_reviewer) synced in
both files — the old `devops|modpack|billing|onboarding` list was stale.

### Verify live headlessly (menus need stdin)
Drive the TUI in tests by piping menu selections to stdin from a Python
subprocess that loads the admin `DATABASE_URL` from the env file WITHOUT echoing
it (read the line in Python, pass via the child's `env=`, never `grep`/`cat` it —
the trust-gate blocks grepping a secret file and it risks transcript leak).
