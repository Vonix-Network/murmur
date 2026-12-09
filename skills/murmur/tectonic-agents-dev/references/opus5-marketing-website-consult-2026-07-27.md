# Tectonic Agents — Marketing & Site Consult

## 1. Ranked redesign improvements

**P0 — do before any new traffic**

1. **Collapse the pricing grid to four cards.** Free is not a tier under Rule 2; it's an account *state*. Remove the Free column, remove the $0.025 top-up row entirely (it prices a state that has no runtime). Grid becomes Starter / Community / Operator / Pro.
2. **Purge BYOK from every public surface.** Nav, pricing FAQ, docs index, dashboard Settings → Keys. Hide behind a flag, don't delete the code paths. Any copy reading "bring your own key or use ours" becomes "managed keys included." Rationale to internalize: BYOK visibility invites a support surface you can't SLA yet.
3. **Rewrite the hero to lead with *learning operators*.** Today the feature soup ("8 specialists + orchestrator, Discord, moderation, backups…") makes it read as a bot pack. The differentiator is that the agents *accumulate operator judgment about your server*. One promise, one proof, one CTA.
4. **Ship a Storage module on the pricing page.** The "unlimited worlds" misread comes from `Servers: ∞` on Pro with no storage row adjacent. Storage and server count must be visually coupled in the same spec block.
5. **Market Inactive as a feature, not a failure.** "Cancel without losing your history" is a genuine trust asset and reduces churn anxiety at the $9 entry point. Needs a marketing paragraph *and* a dashboard banner.

**P1**

6. **Add an "effective cost per action" column** to a secondary ladder table. The multiplier is currently an unexplained number that reads like a penalty; shown as a descending cost curve it reads as a volume discount.
7. **Card hierarchy pass.** One elevated card (Community), one "scale" card (Operator) with a lighter emphasis treatment, Starter and Pro as flanks. Never two badges.
8. **Reframe top-ups as overflow, not gating.** "Agents never stop mid-incident; overflow bills at your tier rate."
9. **Split spec rows into three groups per card:** Runtime (credits, mult), Footprint (servers, NVMe, HDD), Support.

**P2**

10. **Agent roster as an org chart**, orchestrator at the apex, 8 specialists as reports with one-line scopes. Reinforces "operators," kills "feature list."
11. **Aurora motion budget.** Cap to one slow background gradient, prefers-reduced-motion honored, no aurora behind body copy.
12. **A short "what agents can and can't touch" trust page.** Sells harder than any feature at the Operator/Pro decision point.

## 2. Token-optimal decision

**Brief-only now.** Every P0 above is copy, ordering, and one flag flip — you don't need me holding your codebase context to produce it, and a code pass would burn tokens re-deriving structure you already know. *Exception: if BYOK is rendered from a pricing config object rather than hardcoded markup, have me do that one edit, because a stale config field will leak BYOK back into the grid on the next deploy.*

## 3. Ready-to-paste copy

**H1:** Learning operators for your Minecraft server.

**Sub:** Nine agents — one orchestrator and eight specialists — that watch your world and your Discord, learn how your community actually runs, and handle the operations you're tired of doing at 2 a.m. Managed keys included. No plugin sprawl.

**CTA (primary):** Start at $9/mo · **CTA (secondary):** See what the agents learn

**Pricing footnote:**
> Credits are fixed at $0.01 of agent work. Your tier's multiplier sets how many credits an action draws — heavier plans draw fewer, so the same job costs less as you scale. Unused credits don't roll over. Overflow bills at your tier's top-up rate so agents never stall mid-incident. Server slots are concurrent managed servers, not storage.

**Storage explainer (3 bullets):**
- **Durable home (HDD/NFS):** your profiles, agent memory, configs, and world archives live on external persistent storage. This is what survives cancellation.
- **Temporary NVMe:** every plan from Starter up gets a locked 10 GB fast scratch volume for boot jobs, test servers, and world staging. It's fast because it's temporary — it's wiped between jobs, not a world library.
- **Server slots ≠ unlimited storage.** Pro removes the *concurrency* cap on managed servers. Persistent footprint is still metered and funded by your subscription; large archives are an add-on, not an implication.

**Inactive banner (dashboard):**
> **Account inactive.** Your agent memory, profiles, and world archives are safely retained on durable storage. Runtime, NVMe scratch, and Discord actions are paused until a plan is active. Reactivate and your agents pick up where they left off — nothing to re-teach.

## 4. Visual system notes

Dark aurora is a **backdrop**, not a texture. Push it behind an 8–12% opacity ceiling and keep it out of the top 200px where H1 lives; contrast failures there are what make dark cyberpunk sites feel amateur. Cyan is **one job only: action.** Primary CTA, active nav, credit meter fill. Every non-actionable cyan accent devalues the CTA. Spacing: 8px base, 96–128px section rhythm, 24px card padding, cards on a single 4-up grid that collapses 2-up then 1-up — never 3-up-plus-orphan. Card hierarchy via elevation + 1px cyan border on the popular card, *not* scale transforms (they break grid alignment on hover). **Don't:** glassmorphism over aurora, neon glow on text, monospace body copy, animated number counters, terminal-green anywhere, or an aurora video loop. Composed cyberpunk = high contrast, restrained accent, generous negative space.

## 5. Fairness + margin messaging

Frame the ladder as **efficiency you buy into, not a tax you escape.** Language: "Every plan pays the same $0.01 per credit. What changes is how many credits an action draws — from 4.0× on Starter down to 2.5× on Pro. Bigger commitments mean we can schedule your jobs on warmer capacity, so we charge fewer credits for the same work."

Then be explicit about where the spread goes — this is the anti-extractive move: **"Your subscription funds four things: managed model usage, your server upgrades, persistent HDD storage, and the temporary NVMe scratch tier. The credit margin is what pays for storage you don't get billed for separately."** People forgive margin they can see the shape of.

Internally: verify the 2.5× floor still clears your 2.5–4× target *after* NVMe and HDD amortization at Pro-tier action volumes — Pro is where the ladder and the storage COGS squeeze from the same side. Don't publish any margin multiple.

## 6. Community as "most popular" — still valid?

**Yes, and it's stronger without BYOK.** BYOK previously gave the mid-tier a competing rationale ("Community if you want our keys, Starter if you have your own"), which split the story. Now Community is the clean recommendation: 3 servers covers a main + creative + test loop, 4800 credits is the first genuinely unattended-feeling allowance, and 3.5× is the first step off the entry multiplier. Badge it "Most communities land here" rather than "Most popular" — it's a fit claim rather than an unverifiable metric claim, which matters since you shouldn't publish live counts.
