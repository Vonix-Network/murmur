# Hermes runtime metering plugin — integration contract + adversarial review map

How the per-tenant Hermes runtime meters/bills a live agent turn against the
control-plane money-path (`reserve → checkpoint → cancel`). This is the CLIENT
half of the metering story; the SERVER half (credit engine, wallet, RLS) is in
`pricing-metering-and-artifact-delivery.md`. Read this before authoring OR
reviewing the metering plugin, or any change to how `settle_action`/reservations
get a live caller (BL-1 in HANDOFF-TO-SOL.md).

## The money-path (Rust, control-plane/src/metering/mod.rs) — SOLID, keep it

Three idempotent functions, all `SELECT ... FOR UPDATE` on the wallet row (the
serialization point), all through `db::tenant_conn` (RLS `tecton_app`), never
`admin_pool`:

- `reserve_provider_call(pool, tenant, ProviderCallReservation)` — debits a
  conservative UPPER-BOUND estimate (est_input + max_output, cache=0) before the
  provider call. Keyed `UNIQUE(tenant_id, request_id)`. Replay ⇒
  `idempotent_replay:true`, no new row, no double-charge. Also seeds a
  `billing_actions` row (PK `(tenant_id, action_id)`) holding the per-ACTION
  cumulative + one charge.
- `checkpoint_provider_call(pool, tenant, ProviderCallUsage)` — first checkpoint
  per request recomputes the charge on CUMULATIVE action usage and debits only
  the DELTA (`additional = cumulative_charge − previous_action_credits`),
  RELEASING the unused reservation upper-bound as a refund. Upserts ONE
  `usage_events` row per `action_id`. Replay when `status='settled'` returns the
  stored result unchanged.
- `cancel_provider_call(pool, tenant, action_id, request_id)` — full refund of an
  untouched reservation; no-op replay when not `active`.

Schema across migrations **0022** (`billing_reservations`), **0023**
(`usage_events.action_id` + partial unique index + reservation rate/settlement
cols), **0024** (`billing_actions`). All RLS ENABLE+FORCE + `tenant_isolation` +
GRANT to `tecton_app`. Migration count moved past 0022 → next is 0025.

## THE FAIL-OPEN TRAP (the #1 finding — do not build a naive plugin)

The plugin registers `llm_execution` MIDDLEWARE (not a hook) via
`ctx.register_middleware("llm_execution", cb)`. Hermes runs it in
`hermes_cli/middleware.py::_run_execution_chain`. **Middleware is FAIL-OPEN by
contract** (`docs/middleware/README.md:74-77, 247-249`):

- If your callback **raises before calling `next_call`**, Hermes logs a warning
  and does `return call_at(index+1, payload)` → **it calls the provider ANYWAY**
  (`middleware.py:289-300`). So "raise to deny" LEAKS free provider spend.
- **The ONLY way to fail closed is: catch every error inside the callback, and on
  deny / control-plane-unreachable / insufficient-credits, RETURN a synthetic
  response object WITHOUT calling `next_call`** (short-circuit). Never raise to
  deny. Never let a control-plane HTTP timeout propagate.
- `next_call` is SINGLE-USE — calling it twice raises (`middleware.py:268-273`).
  Do not internally retry the provider; retries are the loop's job.

## The synthetic-response assumption is load-bearing and fragile

Because deny = "return a response without `next_call`", the synthetic must satisfy
EVERY downstream consumer in `agent/conversation_loop.py`:

- The response is consumed as a **stream iterator by default** (`_use_streaming=True`,
  `_interruptible_streaming_api_call`, ~L1327) OR a whole object — match whichever
  path is active for that provider/turn.
- Downstream reads `response.usage` (~L2060 → `normalize_usage`), `.model`,
  `.choices`/Responses `.output`, `finish_reason`.
- For `api_mode == "codex_responses"`, a plain object failing `validate_response`
  (~L1373-1390) is treated as a TERMINAL failure and **triggers the fallback/retry
  chain** — a badly-shaped synthetic "denied" response can cause REAL
  fallback-provider calls. Pin the synthetic shape per API mode
  (chat-completions / Anthropic / codex_responses) and TEST all three.

## Idempotency + concurrency — safe by construction (rely on this)

- `api_request_id = f"{turn_id}:api:{api_call_count}"` is set OUTSIDE the retry
  loop (`conversation_loop.py:1102`; loop at 1105), so ALL retries of one API call
  share one `request_id` → reserve replays idempotently, retries never
  double-charge (proven by `native_metering_live.rs`).
- `turn_id = f"{session_id}:{task_id}:{uuid4().hex[:8]}"` (`turn_context.py:218`),
  `task_id = uuid4()`. Distinct actions/requests + per-tenant RLS GUC ⇒ concurrent
  turns cannot cross-associate. Use `api_request_id` as the reservation
  `request_id` and a per-turn id as `action_id`.

## Hooks vs middleware — where usage is captured, and the swallow trap

- `pre_api_request` / `post_api_request` are OBSERVER HOOKS wrapped in bare
  `except Exception: pass` (`conversation_loop.py:1260-1261` and the post block).
  If you drive `checkpoint` from `post_api_request`, a thrown error is SILENTLY
  SWALLOWED → provider answered but usage never captured, reservation stuck
  `active` (revenue leak). Drive checkpoint from a path whose failure is
  observable, or write-ahead locally and reconcile.
- Real usage per response: `agent/usage_pricing.py::CanonicalUsage`
  (`input_tokens/output_tokens/cache_read_tokens/cache_write_tokens/reasoning_tokens`)
  via `normalize_usage(response.usage, provider=, api_mode=)`. Map cache_read+write
  into the checkpoint payload.

## Design gaps this review surfaced (fix before shipping BL-1)

1. **No HTTP surface + no plugin yet.** `main.rs` mounts NO
   `/agent/reserve|checkpoint|cancel`; `POST /chat` is a 503 stub. The functions
   are library-only. Author the endpoints behind the `AuthedTenant` extractor
   (tenant from the hashed bearer AGENT token — never client-supplied) and author
   the plugin + `plugin.yaml`, provisioned like `trust_gate_plugin.py`.
2. **No reservation reaper.** Kill between reserve and checkpoint/cancel strands a
   `status='active'` reservation with held credits forever. Add a TTL sweep that
   cancels/releases stale actives (mirror the scratch-reaper discipline).
3. **`ON CONFLICT` vs PARTIAL unique index.** `usage_events` upsert targets
   `(tenant_id, action_id)` but the unique index is
   `... WHERE action_id IS NOT NULL` (0023). Postgres requires the inference
   predicate to match — bare `ON CONFLICT (tenant_id, action_id)` ERRORS; must be
   `ON CONFLICT (tenant_id, action_id) WHERE action_id IS NOT NULL`. Prove with a
   live-PG checkpoint test.
4. **Hard-stop only at reserve time.** Verify checkpoint enforces the balance
   floor on the DELTA debit; a long tool loop whose real cost exceeds the estimate
   can otherwise overrun the reserve-time floor.
5. f64 stored `raw_cost/billed_usd` are display-grade (credits are the integer
   ledger truth) — don't treat stored USD as authoritative revenue.

## Fail-closed test plan (author these)

Client (pytest, mirror `tests/agent/test_plugin_llm.py`): (a) deny ⇒ synthetic
returned, `next_call` NEVER invoked (spy the terminal callback), no provider hit;
(b) control-plane unreachable ⇒ plugin catches internally + short-circuits, does
NOT raise (the fail-open catcher); (c) synthetic shape parametrized over the 3 API
modes × streaming/non-streaming, and does NOT trip codex fallback; (d) 2 SDK
retries ⇒ one debit (idempotent replay); (e) checkpoint failure driven from
`post_api_request` is DETECTED not swallowed.
Server (extend `native_metering_live.rs` on loopback PG16): partial-index upsert;
under-estimate→checkpoint delta+release; crash-orphan reaper; concurrency/RLS;
double-cancel mints no second refund.
