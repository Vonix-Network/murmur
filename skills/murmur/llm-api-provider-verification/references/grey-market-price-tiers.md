# Grey-Market LLM Price Tiers: Why "95% Off Claude" Exists

Companion to `reseller-price-audit.md`. That file says how to find and rank vendors. This one
says what the prices *are*, so a quote is never repeated without the mechanism behind it.

## The tier model

Grey-market Claude prices cluster into discrete tiers. The tier, not the vendor's marketing,
predicts what you are actually buying. Discount percentages are downstream of tier.

| Tier | Typical Opus in/out per 1M | What it physically is |
|---|---|---|
| **Official list** | $4-5 / $20-25 | Anthropic API. Discounts only via Batch API + prompt caching. |
| **Wholesale / pooled capacity** | $0.40-$2.50 | Genuine Anthropic keys bought at committed volume and resold thin. Tracks list price; moves within a day of Anthropic repricing. |
| **IDE-quota (`kiro` and similar)** | $0.03-$0.30 | Coding-assistant subscription capacity (AWS Kiro and equivalents) scraped into an OpenAI-compatible relay. **Not** the Anthropic API and **not** Claude Code. |
| **Implausible** | under 1% of list | No mechanism that survives arithmetic. Treat as unverified marketing. |

Anything at 94-97% below official is almost always IDE quota. That is the floor's cause, and it
means the floor is a *policy* variable owned by the IDE vendor - it disappears when the quota
terms tighten, not when competitors undercut.

## Identifying a group's tier

Vendor price sheets label the mechanism in the group name; read it before the price:

- `kiro`, `claude-kiro`, `Kiro-Claude` - IDE quota. Cheapest, least reliable.
- `first-topup`, `tmp-cheap`, `cc-cheap`, `cheap` - promotional/unlocked tiers, often
  uptime-gated behind a minimum deposit.
- `award`, `stable`, `premium`, `official`, `guan`/official-lineage markers - usually higher
  price, real lineage claim.
- `max`, `plus`, `pro` - subscription-account pools rather than API keys.

## What IDE-quota capacity cannot promise

State these whenever a sub-$0.30 quote is on the table:

- **Model identity is unverified.** Vendors' own trackers warn that newer models may silently
  route to an older one on reverse-engineered channels. A model ID is not the model.
- **Context and behaviour differ.** IDE quota caps context well below the API maximum and may
  reject extended-thinking or tool-call patterns the real API accepts.
- **Per-group reliability swings wildly within one vendor.** The same provider routinely shows
  99% on its `max`/`stable` group and 0-51% on its `kiro` group. Query uptime **per group** and
  attribute it to the group, never to the vendor as a whole - a "99.7% uptime" badge beside a
  `kiro` price is measuring a different group.
- **Published rate is not the entry rate.** The cheapest tier is frequently gated (`$50 top-up
  unlocks`, `Y10 plan`, `3 req/min`). Report the minimum spend needed to reach the headline price.

## Reporting rule

Never present an IDE-quota price as an Anthropic API price. Say which tier the number sits in,
what the mechanism is, and what it cannot promise - then let the owner decide. A $0.12 Opus quote
without "this is IDE quota, not the API" is a misleading answer even though the number is real.

When the owner sets an aggressive target (e.g. "Opus at $0.30"), answer in two statements:
first that the target is reachable and at which tier, then the structural floor for genuine
API lineage. Do not let the achievable number imply the API is that cheap.

## Verification before trusting any tier

Rates are read, not proven. Before relying on a specific vendor: buy the smallest top-up,
probe a prompt only the real model answers correctly, and reconcile the `usage` token counts
against the claimed rate. Identity and price are separate findings - a vendor can serve the
real model at a bad rate, or a cheap rate on a different model.
