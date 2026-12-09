# Ownership and compatibility triage

Use this reference when a modpack symptom might belong to an upstream mod, a pack configuration, or a Vonix-authored compatibility module.

## Decision table

| Evidence state | Route | Patch posture |
|---|---|---|
| One mod's class/event/config directly violates the expected contract | Upstream mod developer | Prefer upstream fix; temporary shim only with justification |
| Each candidate mod works alone; failure appears only together; stable public event/API boundary exists | Compatibility maintainer | Build the smallest independently authored bridge after A/B proof |
| No interaction proven; symptom depends on player state, claims, difficulty, permissions, or unknown runtime state | Pack maintainer/operator | Reproduce and reduce before naming an upstream owner |
| Only static startup/mixin presence exists | No external routing yet | Treat as unverified; do not publish as a developer issue |

## Required gates before a compatibility mod

1. Fresh controlled reproduction on the exact pack and version set.
2. Health/state or other direct observable measured before and after the symptom.
3. Vanilla or minimal-loader baseline comparison.
4. Candidate mod A alone, candidate mod B alone, and A+B comparison.
5. Exact event, mixin, API, config key, or version boundary identified.
6. Intended gameplay contract confirmed by the pack owner.
7. Patch point is independently authored and does not copy or modify proprietary jars/source/assets.
8. Negative tests show unrelated behavior is unchanged.

A compatibility mod is not justified merely because several mods are installed, a mixin appears in startup logs, or a player report names a mod. Startup registration proves presence, not a user-path defect.

## Reporting discipline

Keep secondary symptoms internal and provisional until they have controlled reproduction. A shareable developer report should state the likely owner only when evidence crosses the ownership gates. Otherwise label the matter `PACK_CONFIG_OR_REPRO` and give the single most discriminating test needed next.

## Example: combat damage symptom

For “illager-type mobs deal no damage,” compare a fresh survival player with no armor, effects, absorption, special attributes, claims, or protection rules against Zombie melee, Pillager crossbow, Vindicator melee, and Vex melee. Repeat with the suspected protection/audit mod disabled, then binary-search gameplay mods. Capture health before/after each hit and the server log. Do not implement a global damage-event cancellation or forced-damage workaround before this matrix isolates a mod-pair interaction.
