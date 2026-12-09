# Keeping a persistent world healthy: idle decay and bot contention

Depth for long-lived authoritative worlds (co-op sims, job/production games) that
must stay healthy while **nobody is playing** and must not deadlock when several
backfill bots share stations. These bugs are invisible in a 60-second test and
obvious after an idle hour: the star rating slides to the floor, the order list
fills with tickets no station can complete, and the shop looks broken even though
the code "works".

Measure with a rating ledger before changing anything — see the last section.

## Rate every world change with a ledger, not by watching

Attribution beats intuition. A tiny client that joins, samples `store_rating` and
`delivered_total`, then tallies every penalty notification by cause over a fixed
window tells you which system is actually draining the world:

```text
rating 5.00 -> 1.86 (delta -0.52)
delivered 20 -> 21
causes: { "VIP failed": 1, "dine-in walkout": 2 }
```

That output redirects the fix from "throughput" to "scheduled challenges" in one
run. Guessing costs whole rounds because several penalties compound.

## Idle decay: adversarial events must not fire into an empty room

A scheduled challenge (critic, inspector, boss gauntlet) is designed to pressure a
*crew*. On a server with `players.is_empty()` it can only ever time out, so each
occurrence subtracts rating from a shop that is running perfectly. A preview left
open overnight is guaranteed to bottom out.

Gate the **adversarial** clocks on crew presence; keep ambient simulation
(customers, tables, ovens, deliveries) running so the world still looks alive:

```rust
if world.players.is_empty() {
    world.vip_cycle_timer = world.vip_cycle_timer.max(45.0);
    world.boss_cycle_timer = world.boss_cycle_timer.max(45.0);
}
```

Then require the flag at the spawn point too (`if timer <= 0.0 && crew_present`),
and let an already-active encounter finish rather than vanishing mid-run.

Caveat that catches people: a test client that joins to sample the world makes
`players` non-empty, so the challenge *will* fire during that measurement. Verify
the idle path with a plain `curl /healthz` poll, not a socket client.

## Every "customer left" path must cancel its ticket

Deleting a customer while leaving their order open creates a ticket no station can
eventually complete. One such ticket is harmless; the leak is unbounded over hours.

Rather than patching each walk-out site, run a **continuous reaper** every tick:

- A dine-in ticket whose table no longer has a seated party is stranded.
- An `InTransit` ticket that nobody holds is stranded.
- Reaping must also free the oven deck and rack slot bound to that ticket.

Two mistakes to avoid:

1. **Match by order id, never a global boolean.** `let bot_has_box = any worker
   holds something` spares *every* in-transit order whenever the bot holds one,
   so genuinely abandoned tickets survive the sweep. Build a `Vec<u64>` of ids
   actually carried (human stacks + bot held boxes) and test membership.
2. **A backstop cap must only drop unclaimed work.** Draining the oldest N orders
   indiscriminately eats a pizza a player or bot is mid-way through. Filter to
   `WaitingAtRegister` before removing anything.

## Bot contention: two bots of the same role collide on shared resources

Scaling a station from one bot to two exposes races that a single bot cannot:

- **Deck reservation.** Both cooks resolve "first free oven" to the same index,
  both walk there, one wins the load and the other loops forever holding a pizza
  while every deck sits empty. Give the resource a `claimed_by: Option<usize>`;
  a claimed resource is not free. Release the claim when the load loses the race
  and when the bot yields.
- **A human replaces ONE bot, not the whole role.** Counting `humans == 0` per
  role stands down every kitchen hand the moment one player takes Cook, halving
  capacity. Keep `already_active + humans < bots_in_role`.
- **A wedged bot must give up.** Any station step that can fail silently needs an
  `else` that resets to step 0 and clears held state, or the bot spins on a task
  it can never complete and stalls the whole line behind it.

## Bot priority must commit to work in hand

A priority function re-evaluated every tick makes bots oscillate: one walks toward
the rack to collect a plated order, sees a *nearer* table that needs an order,
turns around, and never delivers anything.

Rank a held item above every other duty, and rank cooked food above greeting:

```text
carrying a box          -> deliver it, unconditionally
plated box on the rack  -> collect and deliver (food is going cold)
counter customer waiting -> serve the register
seated, no ticket       -> take the order
dirty table             -> bus it
```

After a successful hand-off, clear the local held state and return from the tick so
the next tick picks a fresh duty — otherwise the bot stands at the table it just
served waiting to serve an order that no longer exists.

## The AI loop's clone-and-writeback loses state set mid-branch

Bots are typically cloned out of the worker list, driven, then written back. Any
`held_*` field set through a `self`-level helper during the branch lands on the
**world** copy and is overwritten by the stale clone on write-back — the bot
appears empty-handed while the shared queue empties.

Mirror the change onto the local `w` before the write-back:

```rust
if world.ai_take_dine_in_box() {
    w.held_box = world.ai_held_box().cloned();   // survives the write-back
}
```

Related: address a bot's hands by **worker index**, not by `find(|w| w.role ==
Role::X)`. With two workers of one role the lookup can resolve to a different
worker than the loop is driving.

## Capacity, not tolerance

When demand structurally exceeds throughput, tuning patience timers only hides it.
Four tables plus a counter fed by one kitchen hand is under-capacity: parties time
out, and loosening the walk-out clock just moves the failure later.

The honest fixes, in order:

1. **Add capacity** (a second kitchen hand) — and then solve the contention above.
2. **Apply host backpressure** — do not seat a new party while the kitchen queue is
   already deep.
3. **Start a table's clock when they order**, not when they sit, so waiting to be
   greeted is not punished.

Do not apply backpressure to *pulling a finished pizza*. An oven left past its burn
window ignites, which costs far more than a full warming chute. Always rescue a
baked pizza; the chute can be unbounded.
