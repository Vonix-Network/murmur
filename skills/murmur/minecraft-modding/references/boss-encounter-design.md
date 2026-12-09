# Boss encounter design — making the fight readable before making it hard

Depth for §6 "Boss design" in `full-stack-gameplay-systems.md`. Use when specifying a
boss's attacks, phases and telegraphs (before or alongside the model work, which lives in
`minecraft-asset-candidate-workflow`). This is the design layer: what the player can read,
what the body communicates, and what numbers to aim for.

## The order of operations

1. **Silhouette and species read first**, at three distances: details at close range, pose
   and main mass at medium, one unique outline feature at far. A boss whose shape is
   unreadable at range cannot be fixed by attack variety.
2. **Attack set next**, with non-overlapping telegraphs.
3. **Phases last**, driven by health thresholds, each with a visible body change.
4. **Arena around the fight**, iterated while the boss is prototyped — not designed first
   and frozen. A boss is a set piece tied to a specific space.

## Telegraphs must not overlap — this is the rule that outranks "clean reads"

A windup that is individually legible can still be useless when two attacks share it. The
canonical failure: a crab boss whose attack 1 raises the right claw over the head and
attack 2 brings the right claw back. Each reads fine alone; together the eye senses that
"the right claw is moving" but cannot resolve which attack without shifting focus onto the
limb, and both sound effects (clicking, chittering) are similar enough to not disambiguate.

Design consequence, as a checklist per attack:

- different **limb** (or a different body axis) from every other attack;
- different **motion direction** (up vs back vs across, not two variants of "forward");
- different **sound**, chosen to be distinguishable without looking;
- different **particle/colour** if particles carry the telegraph at all — the strongest
  pattern in shipped mods is a per-appendage particle colour (a smoke puff = projectile
  volley from that head, fire = sustained beam, water = it lowers and charges next).

## Timing numbers that work

- **Anticipation sweet spot is roughly 1–1.5 seconds.** Longer is easier to react to only
  up to about 2 seconds; beyond that players start counting instead of feeling the rhythm,
  which reads as unfair clunk rather than weight.
- **Give the hold at least one full player combo**, plus the travel time to the boss. A
  half-open vulnerability window that closes before the player can cross the arena is the
  most common way a boss feels bad while every number looks reasonable.
- **A large boss must move like a large boss**: more frames of windup, heavier settle, a
  recovery beat after the payoff. Speed of the *animation* is what sells mass.
- **Exaggerate past your own instinct.** If the player has to watch the health bar to know
  how the fight is going, the fight is not communicating.

## The body is the state machine

Shipped modded bosses communicate phase through the model, not through the HUD. Patterns
that are proven in the wild:

- **Damage visibly removes parts**: a segmented serpent that drops segments as it loses
  health and moves faster as it thins — the health bar becomes confirmatory rather than
  primary.
- **Palette and silhouette swap at thresholds**: at ~67% the boss stops, is engulfed by a
  new effect colour and attacks are buffed; at ~33% it slams its weapon down, an explosion
  goes off, and cracked/failed armour is revealed. Two transitions, three states, each
  visually distinct at a glance.
- **A shield/layer as a mechanic, not a number**: a barrier that must be broken before
  damage lands, or an exposed weak point that only opens during a vulnerability window.
- **Arena as a second body**: a floor the boss can destroy so the fight progressively
  becomes more dangerous, or terrain that gates the safe approach.

If the model is being built for a boss, tell the modeller which *parts* change (segments,
armour plates, colours) so the geometry supports the phases rather than the phases being
retro-fitted onto a static mesh.

## Weak points: design them to look hittable

Players avoid a weak point that looks threatening — spikes are the definition of "do not
touch". A used-by-the-player weak point should be soft, bright, recessed, or otherwise
obviously the exception to the armour language. Expose it only during a telegraphed window
if the reward is meant to be timing.

## Minecraft-specific implementation traps

- **`doHurtTarget` deals damage instantly.** If you only play an attack animation, damage
  lands before the windup finishes and the telegraph is a lie. Cancel the normal path, play
  the windup, wait N ticks, then apply damage yourself — re-checking distance and facing at
  the moment of application, so a player who moved out is not hit.
- **Sounds and particles belong on the logical server** for anything other players must
  perceive; client-only effects desync in multiplayer and the second player sees an unfair
  boss.
- **Phase state lives server-side** and is driven by deterministic health thresholds or
  timers, never by what the client is currently animating.
- **Boss bar** must add on engage and remove on death, dimension change, logout, and stop
  tracking; a stale bar is worse than none.
- **Bosses usually need `removeWhenFarAway = false`**, explicit save fields for phase and
  cooldowns, and a clear answer for what happens if the player leaves mid-fight.
- **Do not scale damage purely with the boss's own attack value** if modpack players stack
  max health — a boss whose damage is a fraction of player max HP stays relevant across
  wildly different modpacks, whereas fixed damage trivialises.
- **Gate the arena, not just the door.** If progression is enforced by structure protection
  until a prerequisite boss dies, apply it to blocks, containers, and mob damage so a player
  cannot skip in or cheese the fight from outside the boundary.

## Validation that the fight actually reads

Do not sign off from the design document. Record, with a second player present:

- each attack performed once with its telegraph captured (frame or short clip), confirming
  no two attacks look the same in the first 10 ticks;
- the player dodges on the telegraph alone, with the health bar hidden;
- the hold window timed: can one player land a full combo after crossing from the arena
  edge?
- each phase transition observed, confirming the body change is visible from typical combat
  distance;
- the same fight after a modpack-style max-HP change, to confirm it did not trivialise.
