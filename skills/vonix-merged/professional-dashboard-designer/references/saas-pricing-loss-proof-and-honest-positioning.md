# SaaS pricing: loss-proof-but-fair, and market only what you've built

Two product-level corrections from the Tectonic Agents launch that generalize to any
SaaS with usage-metered tiers. These are seller-side concerns (setting YOUR prices +
YOUR marketing claims), distinct from buyer-side vendor comparison.

## 1. Positioning honesty — market only capabilities that actually exist
The owner caught the site marketing "Discord and **game servers** / any game server"
when only **Minecraft** was actually built (Forge/Fabric crash-diff, CurseForge/Modrinth
modpacks, Pterodactyl ops — no skills/memory for other games). Overpromising breadth you
can't deliver burns trust.
- Before writing marketing copy, list what the product CAN actually do today (real skills,
  real integrations) vs. roadmap. Copy describes the former.
- Sweep EVERY surface for the overclaim, not just the hero: hero, subhead, proof points,
  pricing blurbs, auth-page pitch, onboarding, empty states, legal/terms, meta title +
  OG description, footer tagline. `grep -rniE "game server|any game|multi-.*game"` etc.
- Keep claims that ARE real (here: the Discord bot works) — narrow only the false breadth.

## 2. Loss-proof-but-fair tier pricing (the margin model)
Owner's rule: "take profit without being assholes." Concretely = every tier profits even
at worst-case usage, but typical margins stay reasonable (not gouging), and heavy users
pay cost-plus for overage rather than eating a surprise bill or forcing you to throttle.

**The math (run it per tier, don't eyeball):**
```
per-action model cost: warm/cached ≈ $0.0027, cold/uncached ≈ $0.009  (verify live per model)
NetWarm = price − stripe_fee(price) − cap*COST_WARM − infra_per_tenant
NetCold = price − stripe_fee(price) − cap*COST_COLD − infra_per_tenant   # worst case
stripe_fee(p) = p*0.029 + 0.30
```
A tier is **loss-proof only if NetCold >= ~0** — i.e. even if the customer maxes their
included action cap at worst-case uncached rates, you don't lose money. This is the check
that matters; NetWarm (typical) just tells you the healthy-case margin (~65–74% is fair).

**What it caught here:** Starter/Community/Operator were fine, but **Pro $199 / 33k cap
lost $108/mo at worst case** — the most expensive tier was the least loss-proof because its
cap was too generous for its price. Fix options: trim the cap (33k→18k kept it loss-proof,
still clearly above the tier below), OR raise price, OR earlier PAYG. Chose cap trim +
**fair PAYG beyond cap** (~$0.013/action = cold cost + modest margin, hard-stop default) so
included volume is the loss-proof ceiling and overage is honest cost-plus.
- BYOK tiers: customer pays their own model bill, so your model cost = 0; the fee just
  covers platform/infra. Naturally loss-proof; give it a BYOK discount as the incentive.

## 3. Sync the cap in ALL THREE places or billing lies
A tier's action cap appears in (at least) three spots that MUST agree, or the UI promises
one thing and enforcement does another:
1. **Backend enforcement** — the entitlement/cap map the control-plane actually meters
   against (e.g. Rust `pricing.rs::monthly_action_cap()`), PLUS its unit tests (they will
   fail loudly on a cap change — update the asserted value, that's the guardrail working).
2. **Dashboard/pricing UI** — the pricing-page tier cards + any landing pricing teaser.
3. **Brand narrative / marketing source of truth** (the doc the copy derives from).
After changing any cap: `grep -rniE "33k|33,000|33000"` (old value) across the repo to find
stragglers, then re-run backend tests + `tsc`/build to confirm consistency.

## Why this lives under professional-dashboard-designer
The pricing page is a dashboard/SaaS-console surface this skill already owns (pricing-card
UX is in the visual-QA tells). The margin math + positioning-honesty are the product logic
BEHIND that surface — capture them together so a future SaaS build gets both the card UX and
the "is this actually profitable and honest" gate.
