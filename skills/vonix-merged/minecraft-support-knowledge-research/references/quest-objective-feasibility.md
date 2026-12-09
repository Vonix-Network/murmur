# Is a quest objective actually completable?

"A player says the quest can't be done" is a claim about **one task type's** evidence, not about
the quest system. Checking every task the same way produces a large false-positive list that
reads as a broken pack. This is the per-type truth table, the four instrument bugs that inflate
the count, and the shape of the report to produce.

## Per-task-type truth table

| task type | what makes it completable | what does NOT make it impossible |
|---|---|---|
| `item` / `cook` / `smith` | a recipe for the target item exists | output-per-craft being smaller than the amount asked — the quest wants a total over many crafts |
| `mine` / `block` / `farm` | the block/item exists and is obtainable (loot table or a placed block) | having no recipe — you mine a block, you do not craft it |
| `kill` | the entity has **a route a player can use**: natural spawn row, variant chance, own structure, or mod dungeon | the entity being excluded from some *other* system |
| `name` | same as `kill` — you must reach the mob to name it | the mob being hostile or a boss |
| `advancement` / `structure` / `dimension` / `biome` | the referenced id exists on the server | — |
| `player_nbt` / mod-specific gates (`status` field) | the referenced attribute is reachable in progression | the gate field being absent from the generic dispatch |
| `existence_value` / `soul_grade` / level thresholds | the configured thresholds are finite and consistent | a threshold high enough to be a grind |

## The four instrument bugs that inflate "impossible"

Each of these produced a wrong count first. Fix the instrument, then report.

1. **Checking recipe-based types against a table that has no recipes by design.** `mine` tasks
   have no recipe, so a recipe join marks all of them missing. Use the item/loot universe for
   block types.
2. **A route table built from only one task type.** Building the reachability map from `kill`
   targets alone leaves every `name` target falling through as `unknown` → reported impossible.
   Build the classifier so ANY entity id can be asked about it, not just the ids you met first.
3. **Treating a spawn-egg asset as "no route".** A `*_spawn_egg` item proves the entity exists;
   it does not prove the player can get one. Check for an in-pack acquisition mechanic (spirit
   summoning, contract, evolution, ritual) before calling it unreachable — but do not call it
   reachable on the egg alone either.
4. **Matching a spawner or structure by filename.** A spawner block id is not always
   `<entity>_spawner`: `luminous_spawner` spawns `tensura_neb:luminous_valentine`. Substring
   matching reported reachable bosses as having no route. Keep an explicit alias map for the
   exceptions and read the block/BE definition to confirm what it spawns.

## A variant-chance of 0 is not "switched off"

`<mob>Chance = 0` in a special-variant config disables only the *random variant* path. The same
mob may still spawn from its own structure. Evaluate routes in order **structure → natural →
variant → off**, and let a real encounter beat a disabled variant, with the disabling stated as
the reason the random path is gone rather than as the entity's verdict.

## Report shape

Produce a machine-readable row per objective plus a four-line summary. A verdict is only useful
if it names the obstacle:

```json
{"quest": "Kill War Gnome", "creator": "kill", "targets": ["tensura:war_gnome"],
 "amount": 4, "tier": "master", "level": "14",
 "verdict": "unreachable", "why": "no spawn route; spawn-egg item only"}
```

- One row per objective, keyed by the objective's own id and source file, so the count is
  auditable and a single disputed answer can be re-checked.
- Verdicts: `ok`, `unreachable`, `no-recipe`, `missing-block`. Keep it that small — a
  `heavy` bucket based on per-craft yield is a grind note, not a feasibility failure, and
  putting it in the same column makes the summary look like a defect list.
- State the denominator: "N of M required objectives are completable by design; the K others
  are <reason>". A count without its denominator gets re-quoted as a total.
- Distinguish **definition-level** from **player-level** feasibility. Assignment state (which
  objective a specific player currently holds) lives in the mod's per-player data or the server
  console, not in the extracted corpus. Say which one you measured rather than implying you
  checked the player's own list.

## Where the answer usually really is

When objectives are fine but players report a stuck quest, prefer these explanations, all of
which are visible in pack config:

- The pack changed the progression structure for this version and the player is holding an
  objective from the previous structure.
- A reroll mode is `NONE`, so an assigned objective never reshuffles — it must be completed or
  re-assigned server-side.
- Kills of a player's own entities are excluded from counting.
- Duplicate suppression means extra kills on a finished objective do not double-count.

Name the server-side remedy (the mod's own reassign/complete/admin commands) instead of telling
the player it is a client problem.
