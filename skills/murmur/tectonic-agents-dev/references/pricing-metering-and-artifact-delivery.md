# Tecton — commercial model: pricing, metering, artifacts, RBAC, platform-admin

Durable patterns for Tecton's money/access layer. §0 token-priced credit engine
(CANONICAL), §1 flat cost→credit helper (fallback), §2 ephemeral artifact
delivery, §3 the 5-role org RBAC ladder + manage-below rule, §4 platform-admin
control-script-first sequencing. All ADDITIVE, RLS-safe, and matching the existing
hashed/signed-token + credit-wallet patterns.

## The three cost axes — keep them SEPARATE

The single biggest principle: AI reasoning, CI compute, and storage are three
different resources. Metering all three as "credits" is the trap — burning one
must never silently drain another.

| Axis | Cost driver | Meter | Unit |
|---|---|---|---|
| AI reasoning | model tokens | credit wallet | credit ($-denominated) |
| CI builds | Actions/runner compute | build-minutes quota | minute |
| Artifact storage | GB × retention days | storage quota | GB-month |

Full design analysis (with the CI/storage tier matrix and GitHub-App-vs-per-user
recommendation) lives in the repo at `docs/pricing-credits-ci-storage-model.md`.
For the owner's actual narrow ask, only the two patterns below were built.

> **SUPERSEDED for the canonical AI-credit path (2026-07-13):** the owner locked a
> **token-priced, Sonnet-baseline, auto-derived-margin** model — see the new
> "## 0. Token-priced credit engine (CANONICAL)" section below. The flat
> `credits_for_cost(cost_usd, value)` helper in §1 still exists and is a valid
> simple floor, but `pricing::charge_managed_action` is now the real path. §1 is
> kept for context / fallback.

## 0. Token-priced credit engine (CANONICAL, owner-LOCKED 2026-07-13)

The rule the owner wants: **platform-admin enters raw token cost per model; ONE
global profit-margin dial auto-derives all credit rates. Sonnet = 1× baseline.
Every other model's multiplier is DERIVED from its cost ratio — NEVER a hardcoded
number.** Do not reintroduce a `2.5×`/`1.75×` constant.

Module `control-plane/src/pricing/mod.rs` (pure, unit-tested):

```rust
// raw COGS for a usage at per-model $/Mtok rate (in/out/cache-read/cache-write)
pub fn raw_cost_usd(u: &TokenUsage, r: &ModelRate) -> f64;

// credit value pinned to the BASELINE model's blended cost × BASELINE_TOKENS_PER_CREDIT
// (admin can override). margin_factor = 1 + profit_margin.
pub fn credit_value_usd(settings: &PricingSettings, baseline_rate: &ModelRate) -> f64;

// DERIVED per-model multiplier shown to users = model_blended / baseline_blended
// (Sonnet vs Sonnet = 1.0). Computed, never entered.
pub fn model_multiplier(model_rate: &ModelRate, baseline_rate: &ModelRate) -> f64;

// bill the SUMMED token usage of a whole user-message->finish ACTION (accumulate
// turns with TokenUsage::add, bill once): billed = raw × (1+margin) -> credits.
pub fn charge_managed_action(usage, model_rate, settings, baseline_rate) -> Charge;

// BYOK: LLM is the customer's (raw=0 to us) -> flat byok_action_fee_usd/action.
pub fn charge_byok_action(settings, baseline_rate) -> Charge;
```

- **1 ACTION = one full user-message→agent-finish cycle.** Interrupt / new message
  = a NEW action. Internal turns/tool-calls within the cycle are SUMMED
  (`TokenUsage::add`) and billed once — do NOT bill per internal LLM turn.
- **BYOK = flat `$0.0005/action`** (`byok_action_fee_usd`, entitlement knob), for
  server cost only. Managed = token-metered over the whole cycle.
- Migration `0014_model_prices.sql`: admin-tunable `model_prices` (PK `(model,
  agent)`; use `agent='*'` for "any agent" — **a PK column cannot be NULL**, that
  bit this session) + entitlement `billing_multiplier` / `byok_action_fee_usd`.
  Seeded with illustrative Sonnet/Opus/GPT/Grok $/Mtok rates.
- **Sizing gotcha surfaced:** at real Opus $/Mtok with $0.01/credit, a *normal*
  small chat turn already costs ~14 credits (not 1). So "included credits/mo" tier
  numbers must be repriced against the ENGINE, not carried over from the flat
  "1 credit = 1 action" era. Flag tier-number repricing as a separate owner call.
- Tests: PURE — baseline multiplier = 1.0, Opus multiplier derived from cost ratio
  (and MOVES when baseline price changes), credit value pins to baseline×margin,
  override wins, managed action sums turns then bills once, BYOK flat fee floors
  to 1, unconfigured baseline is div-by-zero-safe.

## 1. Cost-based credit debit (heavy work costs more, no dev SKU)

**Key realization:** `credits::debit(pool, tenant_id, n, note)` already takes an
arbitrary `n`. The "1 credit = 1 action" in `0010_credit_wallet.sql` is only a
CALLER convention. So variable pricing needs NO new table, NO weight table, NO
"development" SKU — just a caller-side cost→credits conversion.

The pure helper (in `control-plane/src/credits/mod.rs`):

```rust
/// $0.006 chat turn -> 1 credit; $0.60 crash-diff -> 60; $2.35 dev loop -> 235.
pub fn credits_for_cost(cost_usd: f64, credit_value_usd: f64) -> i64 {
    if !cost_usd.is_finite() || cost_usd <= 0.0 { return 1; } // floor
    let value = if credit_value_usd.is_finite() && credit_value_usd > 0.0 {
        credit_value_usd
    } else { 0.01 }; // safe default if misconfigured
    ((cost_usd / value).ceil() as i64).max(1)
}
```

- **Floor of 1** so every billable call covers fixed overhead even when model
  cost rounds to ~0.
- **`credit_value_usd`** is a tier/entitlement knob (default $0.01 = 1 credit).
  A tier that sets $0.02 halves the credit cost of the same spend.
- **BYOK path:** the customer pays model COGS directly, so the caller passes the
  thin *platform fee* (e.g. $0.004/action) as `cost_usd`, NOT the model spend →
  BYOK heavy work debits a small fixed amount. This is the incentive that pushes
  cost-heavy dev users toward BYOK, removing your COGS variance.
- The signal already exists: `usage_events` stores `tokens_in/tokens_cached/
  tokens_out/cost_usd` per event. Flat-debiting 1 throws it away.
- **Presentation:** meter the truth internally, but SHOW friendly ranges in the
  UI ("Chat ≈ 1 cr · Crash-diff ≈ 3–8 cr · Modpack build ≈ 20–40 cr") + a live
  running estimate + the existing hard-stop. This is the Cursor/Replit/v0
  pattern: meter real compute, display friendly units.
- **Migration path (if formalizing):** add `metering_mode text CHECK
  IN ('action','cost') DEFAULT 'cost'` + `credit_value_usd numeric` to
  `entitlements`; grandfather live tenants on `action`. Wallet carries over
  unchanged — the mode is flip-able up/down.

Tests: `credits_for_cost` is PURE — cover scaling ($0.006→1, $0.011→2, $0.60→60,
$2.35→235), the floor (0/negative/NaN → 1), misconfigured value fallback, and a
custom credit value.

## 2. Ephemeral artifact delivery (bounded storage by design)

**Don't build a persistent storage tier to ship delivery.** Default every build/
fix output to a short TTL + auto-purge, and hand the user an HMAC-signed expiring
link. Nothing lives forever unless explicitly pinned.

Migration `0013_artifacts.sql` — RLS-scoped like every tenant table (ENABLE +
FORCE RLS + `tenant_isolation` policy + `GRANT ... TO tecton_app`):

```sql
CREATE TABLE IF NOT EXISTS artifacts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    kind text NOT NULL DEFAULT 'build'
        CHECK (kind IN ('build','fix','patch','modpack','backup','other')),
    filename text NOT NULL,        -- display name
    storage_key text NOT NULL,     -- OPAQUE server-assigned object key (never a client path)
    size_bytes bigint NOT NULL DEFAULT 0,
    content_type text NOT NULL DEFAULT 'application/octet-stream',
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL DEFAULT (now() + interval '7 days'), -- ephemeral default
    pinned boolean NOT NULL DEFAULT false,   -- pinned = exempt from purge
    source_ref text                          -- optional link back to a build job
);
-- partial index for the purge scan:
CREATE INDEX ... ON artifacts (expires_at) WHERE pinned = false;
```

Signed-link core (`control-plane/src/artifacts/mod.rs`) — PURE + unit-tested:

```rust
// sig = HMAC-SHA256(secret, "{id}.{exp}"), hex. Computed at REQUEST time, NEVER stored.
pub fn sign_download(secret: &[u8], id: &Uuid, exp_unix: i64) -> String { ... }

pub enum LinkVerdict { Valid, Expired, BadSignature }

// Constant-time compare (subtle::ConstantTimeEq); expiry checked ONLY AFTER the
// signature is confirmed, so a bad sig never reveals whether the link merely expired.
// A tampered `exp` (trying to extend the link) fails as BadSignature, not Expired.
pub fn verify_download(secret, id, exp, presented_sig, now) -> LinkVerdict { ... }

// purge predicate mirrors the SQL scan: expired AND not pinned.
pub fn should_purge(expires_at_unix, pinned, now_unix) -> bool { !pinned && now >= expires_at }
```

- Secret from env (`ARTIFACT_SIGNING_KEY`, fail-closed in prod). `hmac`+`sha2`+
  `subtle` are already Cargo deps (billing webhook + admin guard use them).
- Storage stays bounded because the DEFAULT is ephemeral: a purge job runs the
  `expires_at < now() AND pinned = false` scan and deletes rows + backing objects.
- `pinned` + a per-tier GB quota is the OPTIONAL keep path — but ship the
  ephemeral default first; it costs nothing long-term.
- This mirrors the panel-MCP `get_backup_download`/`get_file_download_url`
  one-time-URL primitive conceptually — Tecton just owns the signing.

## Verification (this pattern, this session)

- `credits_for_cost` + `sign/verify/should_purge` are all PURE → 8 unit tests, no
  DB. `cargo test` green (183 total).
- Migration 0013 + artifacts RLS proven live on the loopback-only PG16 recipe:
  tenant A inserts+reads own (1), tenant B cross-read (0), forged cross-tenant
  insert blocked by RLS `WITH CHECK`, and the 7-day default TTL confirmed applied.

## 3. Org RBAC — 5-role ladder + "manage strictly-below-only" (owner-LOCKED)

The current `identity::Role` is 3 levels (`Member<Admin<Owner`, `#[derive(PartialOrd,Ord)]`
with `require_role(actual,min)` = `actual >= min`). The owner wants **5**:

```
Viewer(0) < Speaker(1) < Admin(2) < Manager(3, superadmin) < Owner(4)
```

- **Viewer** read-only · **Speaker** + interact with agents (chat/commands), no config
  · **Admin** + servers/connections/agents config · **Manager** (superadmin) + billing
  + invite/manage users · **Owner** + delete org / transfer ownership.
- **Role-MANAGEMENT rule (the key owner correction):** a caller may act on a target
  ONLY if `caller_rank > target_rank` (strictly greater). So Manager manages Admins &
  below but CANNOT delete/modify the Owner; Admin manages Speakers/Viewers but CANNOT
  touch a Manager or Owner; Owner can delete Manager. Add a pure
  `can_manage(caller: Role, target: Role) -> bool { caller > target }` and gate every
  team mutation (invite role ≤ caller-1, delete/change-role only on strictly-lower).
  The existing `>=` `require_role` still works for capability gates; the NEW rule is a
  SEPARATE strictly-`>` check for acting on *other members*.
- Build: extend the `Role` enum + `Role::from_str` + the `memberships.role` and
  `team_invites.role` CHECK constraints (migration, `IF NOT EXISTS`-guarded) + the
  invite/accept flow + the settings team UI. Preserve `PartialOrd`/`Ord` ordering.

## 4. Platform-admin vs org-admin — control SCRIPT first, dashboard later (owner-LOCKED)

Prices, the profit-margin dial, model enable/disable, tiers = **platform-admin**
(the operator, YOU) config — NOT org admins, and NOT hardcoded. Owner sequencing:
**ship a platform-owner control SCRIPT (CLI against the DB/API) now; defer the admin
DASHBOARD until the core product is proven working ground-up.** Don't build admin UI
on unproven foundations. The control script edits `model_prices`, the margin/credit-value
knobs, tier entitlements, and enabled models — the same rows the future dashboard will.

## 5. Customer-facing pricing model distinction (owner-LOCKED 2026-09-10)

The public pricing page must clearly distinguish two commercial models. This is not an implementation detail — it is the core value proposition communicated to customers.

### Managed agents

**Tagline:** "All-in-one billing"

**Explanation:** Pay for the agent runtime and token usage on the same platform. Tectonic provides the server infrastructure and AI model access under one payment relationship. Customers see a single monthly charge covering both compute and AI tokens.

**Use when:** Customer wants simplicity, predictable costs, and no external provider setup.

### Bring your own provider (BYOP)

**Tagline:** "Keep your AI spend separate"

**Explanation:** Pay only for the Tectonic Agents platform and workspace isolation. Connect your own Anthropic, OpenAI, or other API keys. Your AI token usage stays in your provider account — we never touch those charges.

**Use when:** Customer already has enterprise AI contracts, wants direct provider relationships, or needs to keep AI spend within existing procurement channels.

### Implementation in source code

The distinction lives in the dashboard pricing page (`dashboard/src/app/pricing/page.tsx`). Do not hardcode internal runtime names (Hermes, Letta) in customer-facing copy. Focus on outcomes: "learning agents for Discord + Minecraft operations" rather than implementation details.

**Pitfall:** Previous website wording used "Hermes-powered" and "Hermes runtime" — these are internal implementation details that confuse customers. All marketing copy must describe what the product does, not how it works internally.
