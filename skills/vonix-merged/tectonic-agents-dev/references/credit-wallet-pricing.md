# Tecton credit-wallet PLG pricing (LOCKED — updated 2026-07-12, 4× margin revision)

The owner's design philosophy, decided over several rounds this session. **Customers pay for the agentic workspace itself — not for capability unlocks.** So the full 4-agent team is on EVERY tier; you gate ONLY on usage volume (credits), server count, isolation level, support SLA, and rate limits.

**SOURCE OF TRUTH IS THE CODE, NOT THIS FILE, NOT MEMORY.** The owner corrected: per-project pricing numbers do NOT belong in global Hermes memory (memory is shared across ALL platforms — Vonix, Velt, Kraken, etc.). Pricing lives in `control-plane/src/billing/pricing.rs` (enforced by a 4×-margin test invariant) and the spec doc. This reference is a human-readable summary; when it disagrees with `pricing.rs`, the code wins.

**Owner wants 4× MARGIN** over true model COGS (he pays real VPS money to ServerCheap). Rates below are priced off POST-promo COGS so 4× holds all year, not just during the Sonnet-5 intro window.

## Economics (why the model is what it is)

- **1 credit = 1 action** (one agent turn ≈ 6k cached context + 1.5k fresh in + 500 out).
- **Blended managed COGS ≈ $0.006/action** on PROMO Sonnet 5 pricing ($2/M in · $0.20/M cached · $10/M out), assuming 70% cheap-path (Haiku 4.5) / 30% Sonnet 5, cached static block. NOTE: promo pricing expires ~Aug 31 2026 → post-intro is $3/$15, which roughly doubles COGS. Re-check before projecting past then.
- A big *included-credit bucket* model LOSES money on premium models (8k Sonnet actions for $45 costs ~$59). The fix the owner chose: **credits are the meter, sold above COGS**, with small included buckets and PAYG top-ups. Every credit is profitable at every rate → no negative-margin tier is possible.

## Credit rates (three lanes — 4× margin, priced off post-promo COGS)

| Lane | Price | Your COGS | Margin | Notes |
|---|---|---|---|---|
| **BYOK own-key** | **$0.00175 / action** | ~$0 (customer's tokens) | ~100% | $1.75 min buy (=1000 actions); covers infra from first purchase. Owner lowered this from $0.005 — "high for something that's full profit". |
| **Free / PAYG retail** | **$0.040 / credit** | $0.006–0.0074 | ~82-85% (5.4×) | Uncommitted premium |
| **Committed plan** | **$0.030 / credit** | $0.006–0.0074 | 75-80% (4-5×) | Commit = 25% cheaper per credit; 4× holds even post-Aug31 |

$5 minimum MANAGED top-up; $1.75 minimum BYOK top-up. **Stripe fees are passed to the customer** — for one-time top-ups via an added line item at checkout; for subscriptions the fee is baked into the displayed price. Use **inline Stripe (Payment Element)**, NOT hosted Checkout, for a branded in-dashboard payment UI.

## Tiers (full agent team on ALL of them — Option A: keep $9 entry, shrink included buckets to hit 4×)

| Tier | Price/mo | Keys | Included credits | Servers | Isolation |
|---|---|---|---|---|---|
| Free | $0 | BYOK own-key OR retail PAYG | 0 | 1 | shared |
| Starter | $9 | managed (or BYOK) | 500 | 2 | shared (loss-leader entry, ~59% base margin) |
| Community | $29 | managed | 900 | 3 | shared |
| Operator | $79 | managed | 2,600 | 10 | container |
| Pro | $199 | managed | 6,700 | unlimited | microvm |

Annual = 2 months free (pay 10, get 12). Free tier routes to `/signup`, not Stripe checkout. Starter kept at $9 (psychological entry price) even though its bucket is slightly under strict 4× — entry tiers are acquisition, not margin.

## Profitability (MEASURED this session, not estimated)

- Shared platform footprint MEASURED: control-plane ~22 MB + dashboard ~40 MB = ~62 MB — negligible fixed cost.
- Per-tenant bot (Python + discord.py + aiohttp, idle) MEASURED at **~46 MB RSS**; budget 90 MB with agent-turn headroom.
- On a 40 GB / 8-vCPU box: **~307 tenants/box** (RAM-bound). **7 Community subs cover a whole $200 box.**
- Only failure mode is "lots of free users, near-zero conversions" (a PMF problem, not a pricing problem) — fixed by idle-suspension of inactive free tenants (spins them to ~$0). Not yet built.

## Free/BYOK dual mode (owner's exact intent)

Free users power the SAME full team two ways: (1) bring their own provider key (Anthropic/OpenAI/Codex) — thin $0.00175/action platform fee; OR (2) buy retail PAYG credits at $0.040 — no key needed. Paid tiers don't unlock features; they buy a cheaper per-credit rate ($0.030 committed) + included credits + more servers/isolation/SLA.

## BYOK-fallback (resilience selling point)

Opt-in `byok_fallback` pref: if a tenant's own key fails mid-incident (rate-limit / quota / expired / provider outage), the agent auto-fails-over to managed PAYG credits so the server never goes dark. Reliability pitch + converts BYOK users to fund a wallet. Managed credits used ONLY on BYOK error.

## Seamless upgrade (money-safe, promised in UI)

On tier change: **wallet balance is PRESERVED (never reset)**, the new tier's included credits are added on top, the per-credit rate drops to the committed $0.030, Stripe prorates, BYOK key stays as an optional lane. Implemented via `credits::reset_period_and_grant` (zeroes `included_granted` for the new period, then grants the difference so no double-grant).

## Backend shape (single source of truth)

- `control-plane/src/billing/pricing.rs` — the ONLY place tier→(price, included_credits, credit_rate, server_limit, isolation, key_mode) lives. `PriceTier` enum has `Free` + the 4 paid tiers. `entitlement_for_tier()` derives the full `Entitlement`. Constants: `RETAIL_CREDIT_USD=0.040`, `PLAN_CREDIT_USD=0.030`, `BYOK_CREDIT_USD=0.00175`, `MIN_TOPUP_USD=5.0`, `MIN_BYOK_TOPUP_USD=1.75`, `UNLIMITED_SERVERS=i32::MAX`. Free has NO Stripe price (checkout rejects it). A test invariant asserts plan+retail credit rates are ≥4× post-promo COGS ($0.0074) — CI fails if anyone ever prices below 4×.
- `Entitlement` struct: dropped `Eq` derive (has an `f64`); new fields are `#[serde(default)]` so the JSON contract stays additive for older clients.
- Migration `0010_credit_wallet.sql`: `credit_wallets` (balance, included_granted, period_start, payg_auto_topup, byok_active) + `credit_ledger` (append-only, signed amount, balance_after, rate_usd, kind∈grant|purchase|debit|adjust|carryover|refund). Both FORCE RLS + `tecton_app` grants.
- `control-plane/src/credits/mod.rs` — atomic `debit` (hard-stop: fails closed if balance<0 and auto-topup off), `grant_included` (idempotent per period via difference), `purchase`, `reset_period_and_grant` (carryover), `set_auto_topup`, `set_byok_active`. Balance mutation + ledger row in ONE txn so they never diverge.

## Console API (live)

- `GET /me/wallet` → `{balance, included_granted, payg_auto_topup, byok_active, credit_rate_usd, byok_rate_usd, min_topup_usd}`
- `POST /me/wallet/auto-topup {enabled}` → 204
- `GET /me/wallet/ledger` → last 50 entries, RLS-scoped

## Still last-mile (not yet wired as of 2026-07-12)

Stripe top-up purchase flow (Buy-credits is honest "coming soon") — use **inline Payment Element** (branded in-dashboard UI), NOT hosted Checkout; add Stripe fee as a line item so the 4× margin stays net. Webhook grant/carryover on subscription events; metering→debit hookup (draw wallet when real actions run — needs the live agent runtime). Idle-suspension of inactive free tenants (the one thing that de-risks the free tier's infra cost).
