# Extending an EXISTING control-plane module (new column + new endpoint)

Companion to `adding-control-plane-module.md` (which is for building a MISSING
module). This is the far more common case: the module + route + dashboard client
already exist and you thread a NEW field through the whole stack, and/or add a
NEW read endpoint to the same module. Proven 2026-07-13 replacing agents' abstract
`model_tier` (fast/balanced/deep) with a CONCRETE per-agent `model` pick, plus a
new `GET /me/models` catalog endpoint.

## The full-stack edit checklist (thread ONE new column end-to-end)

Miss any one of these and it compiles but silently no-ops (the classic
"request-body field the DTO ignores" gap from the gap-audit).

1. **Migration** — `ALTER TABLE <t> ADD COLUMN IF NOT EXISTS <col> <type>;` as
   the next lexical number (`00NN_<feature>.sql`). `ADD COLUMN` inherits the
   table's existing RLS policy + grants, so NO new policy/grant is needed. Keep
   the OLD column in place (don't drop) for rollback/back-compat; just stop
   writing it. Migrations run as whole batches on boot → `IF NOT EXISTS`.
2. **Response DTO struct** — add the field with the same
   `#[serde(skip_serializing_if = "Option::is_none")]` treatment as siblings.
   Mark the superseded field `DEPRECATED` in a doc-comment; keep it serialized.
3. **Row tuple type + `row_to_*`** — the `type ConfigRow = ( … )` tuple and its
   destructure/mapper must grow by one. This is where the compiler catches you
   if you forgot — a good thing.
4. **Every SELECT** (list/read) column list AND every **`UPDATE … RETURNING`**
   column list must add the new column. There are usually 2+ query strings.
5. **Update path** — add the field to the request DTO (`Option<T>`), bind it,
   and `SET <col> = COALESCE($n, <col>)` so an omitted field is left unchanged
   (partial-PUT semantics). The dashboard's `save*` usually PUTs the whole
   object, so the field rides along automatically once the DTO accepts it.
6. **Fix the unit tests** — any `row_to_*((… tuple …))` fixtures and any
   struct-literal `AgentConfig { … }` in tests need the new field/element.
   `cargo test` (not just build) surfaces these.

## Dashboard side (mirror the same field)

- `lib/types.ts` — add the field to the interface; mark the old one
  `/** @deprecated … */`. Add any new catalog interfaces here.
- `lib/api.ts` — new endpoints as `async foo(token?)` with the
  `if (useMock()) return mocked(mockFoo);` guard + a typed `request<T>()`. Add
  the mock to BOTH the `import { … } from '@/lib/__fixtures__'` block AND use it.
  Only import a type you actually reference (an unused type import is a lint hit).
- `lib/__fixtures__/index.ts` — update existing mocks to the new field shape and
  add any new mock const. Import new types into its `import type { … }` block.
- The page: load extra data in parallel — `Promise.all([api.agents(t),
  api.getModels(t).catch(() => null)])` so a catalog failure degrades gracefully
  instead of blanking the page. Keep the existing optimistic-update-then-revert
  handler; the new field flows through the same `update(id, { field: v })`.

## Adding a READ endpoint that REUSES the pricing engine (don't recompute)

For a catalog/derived-value endpoint, do NOT hand-roll the math — call the pure
engine + its DB loader so the UI shows the EXACT numbers billing uses:

- `pricing::load::load_settings(pool, tenant)` → `PricingSettings`
  (`.unwrap_or_default()` to fail soft).
- `pricing::load::load_baseline_rate(pool, &settings)` → baseline `ModelRate`.
- Per model: build a `pricing::ModelRate` from the `model_prices` row and call
  `pricing::model_multiplier(&rate, &baseline)` for the DERIVED credit
  multiplier (Sonnet baseline = 1.0×). Never type a per-model multiplier.
- `model_prices` is GLOBAL (no RLS) → plain `pool` query, `WHERE agent = '*'`.
  numeric cols: cast `::float8` in SQL (the sqlx build has no numeric feature),
  read as `f64` — same pattern as `pricing/load.rs` and `metering`.
- Mixing a global-table read with a tenant read in one handler is fine: plain
  `pool` for `model_prices`, `db::tenant_conn` for the RLS table
  (`custom_providers.models` jsonb → `sqlx::types::Json<Vec<…>>`), then merge.

## Concrete-vs-abstract model selection (the design the owner wants)

The tenant picks a CONCRETE model id per agent, resolved:
`agent_configs.model` (tenant choice) → `agent_default_models` (platform default,
migration 0016, already joined into `AgentConfig.default_model`) → global default.
The picker's empty value = "Platform default"; group options built-in
(`model_prices`) vs custom (`custom_providers`), show `Label (N×)` using the
derived multiplier. This mirrors the LOCKED pricing model (Sonnet 1× baseline,
multipliers DERIVED not hardcoded) — keep them consistent.

## Verify

`cd control-plane && cargo build && cargo test` (all pass; live tests are
`#[ignore]`), then `cd dashboard && npx tsc --noEmit`. The
`async fn not permitted in Rust 2015` file-tool lint fires on EVERY edit to an
async-heavy module — it is the documented FALSE POSITIVE (Cargo.toml is edition
2021). Do not chase it; cargo is authoritative. Only `cargo`/`tsc` verdicts count.
