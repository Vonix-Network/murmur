# Planning a companion-mod portfolio for a pack

## When to use

Load when a pack plan proposes publishing custom content as **separately published mods** —
"author our glue/gear/structures as their own projects so every pack download pulls them too" — or
when an owner asks whether splitting content across projects is worth it. Not for the pack's mod
list itself (that is the parent skill), and not for a single mod's suitability review
(`minecraft-mod-adoption-review`).

For the "author our custom content as many small separately published mods" plan. This is a
**business-architecture** question sitting on top of a pack build, and the intuitive answer (many
mods = many downloads = more revenue) is wrong in ways that can also breach platform policy.

## 1. Establish what the reward programme actually pays before designing around it

Do not design a split around an assumed revenue model. Two facts dominate:

- **Downloads are not the payout unit.** Reward programmes commonly pay from a **monthly popularity
  pool** with a per-point rate, and each project must clear an internal popularity threshold to earn
  anything at all. There is usually no published download-to-points conversion.
- **The threshold is per project, not aggregated.** Splitting one body of content into ten small
  projects can put all ten *below* the threshold, earning less than one project that clears it. The
  split can be revenue-negative even while total downloads rise.

Consequence for the plan: never present revenue as the justification for splitting. If the split is
right, it is right on engineering grounds.

## 2. The anti-gaming policy is the hard constraint, and it is judged per case

Platform fair-play terms typically prohibit **multiple similar and/or low-effort projects intended to
manipulate the system**, with case-by-case adjudication. The operative question an adjudicator asks is
"does this project exist as a real thing someone would install on its own?" — not "is it technically
distinct".

That yields one design test:

> **Split by SYSTEM, never by content slice.**

- A **system** implements a mechanic that works alone: a species/registry arbitration layer, a gear
  tier, a settlement-claiming mechanic, a boss encounter, a care/feeding subsystem, a cross-mod bridge.
  Each is installable in an unrelated pack and does something there.
- A **content slice** is one pack's data wearing a mod's name: that pack's quest text, its loot-table
  edits, its balance numbers, its specific structures. These fail the test.

So quest definitions, recipes, loot-table tweaks and balance edits stay **in-pack** as KubeJS/config.
Publishing them as "mods" is the pattern that gets rejected. A plausible starter set for a
creature-centric RPG pack is roughly: registry/compat bridge (mandatory), gear, settlements, a loot
mechanic, one boss, a care subsystem, and **one bundled** cross-mod bridge rather than three thin ones.

Bundle thin compat shims. Three separate two-hundred-line compatibility bridges read as padding; one
"frontiers compat" project covering all three reads as a real integration.

## 3. State the architectural reason the split earns its keep

The defensible reasons are all engineering:

- independent update cadence (a bridge can ship without a pack release);
- reuse in other packs;
- smaller per-download footprint for the pack itself.

Rewards are a possible side effect, not the reason. Say it that way in the plan — it keeps the design
honest and it happens to be the standard the policy is judged against.

## 4. Branding and IP posture

Separately published, monetised projects built on a licensed franchise carry a different risk profile
than one fan pack. Keep published titles **generic and descriptive** — no franchise species names, no
franchise place names, no studio art or logos. Franchise naming stays inside the pack, where fan-mod
tolerance is the relevant precedent.

Apply that rule to the *entire* proposed list at once. A portfolio with seven generic names and one
franchise-derived name has not applied the rule; it has an inconsistency to fix before publishing.

## 5. What the plan must contain

- the split list, each entry with the system it implements and why it stands alone;
- an explicit "stays in-pack" list (quests, recipes, loot, balance) with the KubeJS/config home;
- the named architectural reason for splitting;
- generic working titles throughout;
- the acknowledgement that payout is unquantified and threshold-dependent.
