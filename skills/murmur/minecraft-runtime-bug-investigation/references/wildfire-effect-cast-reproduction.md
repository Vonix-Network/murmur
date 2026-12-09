# Simply Swords Wildfire cast-regression reproduction

Use this reference when a Minecraft compatibility patch changes an effect or item path that assumes a player-only subject, especially when a non-player mob or custom entity can be the effect *holder*.

## Two distinct cast directions — identify which one you have

The crash `ClassCastException` names two types. Read which is which before choosing a reproduction; the two are mirror images and only one matches a given stack.

1. **Holder is not the player (tick path).** The effect instance is attached to a non-player `LivingEntity`, and `WildfireEffect.applyEffectTick` casts *the effect holder* to `Player` and throws. Stack: `EntityTickList` → `ServerLevel.tickNonPassenger` → `LivingEntity.tick` → `LivingEntity.tickEffects` (`m_21217_`) → `MobEffectInstance.tick` (`m_19552_`/`m_19550_`) → `WildfireEffect.m_6742_`. The `-- Entity being ticked --` section names the non-player entity. This terminates the Server thread from inside the main tick loop.
2. **Attacker is not the player (apply path).** `WildfireEffect` reads `LivingEntity.getLastHurtByMob()` and casts *that attacker* to `Player`. The target may be a player while the attacker is a mob.

The released bytecode contains the player cast on the holder/source path; confirm which frame your stack lands on rather than assuming. A report naming a custom entity class in the `cannot be cast to` clause, with the entity also named under `-- Entity being ticked --`, is direction 1.

**Direction 1 is the higher-severity case and the one that shows up as a pack-wide watchdog crash**, because the throw unwinds out of the main tick loop and exits the server thread; the watchdog then reports a phantom 60-second tick afterwards. If you are handed a `Watching Server` / `ServerHangWatchdog` report, look for a `Ticking entity` companion report one interval earlier before diagnosing the watchdog at all.

## Verified local evidence

The Isle of Berk investigation used Simply Swords Forge `1.40-1.18.2` on Minecraft `1.18.2`.

- Effect registry: `simplyswords:wildfire`.
- `WildfireEffect` reads `LivingEntity.getLastHurtByMob()` and the released bytecode casts that value to `Player` before calling `HelperMethods.checkFriendlyFire`.
- `RunicSwordItem` selects Wildfire when the stack NBT `runic_power` is in the inclusive range `11..20` and then applies the effect using the attacking `LivingEntity` as the source.
- The observed pack configuration used `wildfire_chance: 10.0`, `wildfire_duration: 180.0` ticks, and `wildfire_radius: 10.0` blocks.
- In the inspected Isle of Berk source, the dragon entity IDs include `isleofberk:light_fury` and `isleofberk:night_fury`.

## Deterministic disposable-server test

Do not run the unfixed reproduction on a live world. Use a copied world/mods/config root, pin the exact loader, Java, Minecraft, Simply Swords, and candidate jar hashes, and run the same commands once without the patch and once with it.

### Direction 1 — holder is not the player

This is the faster reproduction because it needs no combat and no proc roll.

1. Clear effects on the test player and confirm no player is within the propagation radius:

   ```mcfunction
   /effect clear @s
   ```

2. Spawn a persistent non-player entity and apply Wildfire directly to it. The effect holder is the entity, so the holder cast is exercised on the next effect tick:

   ```mcfunction
   /summon minecraft:zombie ~2 ~ ~ {PersistenceRequired:1b}
   /effect give @e[type=minecraft:zombie,limit=1,sort=nearest] simplyswords:wildfire 30 0 true
   ```

3. Observe the next few server ticks and capture the server log.

Expect a `ClassCastException` naming `WildfireEffect` and the non-player entity type, unwinding through `LivingEntity.tickEffects` and terminating the server thread. Confirm the entity appears under `-- Entity being ticked --` in the resulting report. In an IoB-style pack, substitute the pack's own non-player entity (for example `archipelagoadditions:dragon_hunter_spearer`) to match the reported trigger exactly.

### Direction 2 — attacker is not the player

Use when the stack lands on the `getLastHurtByMob` cast rather than the holder cast.

1. Clear effects on the test player:

   ```mcfunction
   /effect clear @s
   ```

2. Spawn a persistent hostile non-player attacker:

   ```mcfunction
   /summon minecraft:zombie ~2 ~ ~ {PersistenceRequired:1b}
   ```

3. Let the zombie hit the player once. This establishes a non-player `lastHurtByMob` value.

4. Apply Wildfire directly to remove the normal 10% item-proc probability:

   ```mcfunction
   /effect give @s simplyswords:wildfire 30 0 true
   ```

5. Observe the next few server ticks and capture the server log.

### Unfixed result

The released effect path should fail at the player-only cast, normally with a `ClassCastException` naming `WildfireEffect` and the non-player type. A clean crash report is not guaranteed, so capture the final log tail and process/restart evidence separately. A report with no `Server thread` and a `DestroyJavaVM` entry means the throw already exited the server thread — see the watchdog reference before treating any accompanying watchdog report as a separate incident.

### Patched result

The server remains alive, no player-only cast exception appears, and Wildfire continues through its normal tick logic. If a same-type entity is placed within the configured radius, verify the expected fire propagation separately; absence of a visible nearby target is not a failed cast-repair test.

## Isle of Berk fidelity variant

Replace the zombie with an un-tamed or otherwise hostile dragon when the exact pack makes that behavior reliable:

```mcfunction
/summon isleofberk:light_fury ~3 ~ ~ {PersistenceRequired:1b}
```

Let the dragon damage the player, then apply the same Wildfire command. The dragon variant is closer to the original incident but is less deterministic because custom AI, taming, and targeting can prevent an immediate attack. The zombie test proves the type-confusion mechanism independently of dragon AI.

## Item-path notes and pitfalls

- A player wielding a Wildfire-enabled sword and hitting a target usually does **not** reproduce the non-player-attacker defect: the target's last attacker is the player.
- The item proc is not required for the holder direction. Applying the effect directly to a non-player entity with `/effect give` exercises the defect with no combat, no proc roll, and no player attacker — prefer it for the holder path.
- To exercise the normal runic-power selection, a runic sword can be created with:

  ```mcfunction
  /give @s simplyswords:runic_longsword{runic_power:15}
  ```

  The direct effect test is preferred for the compatibility fix because it isolates the ticking cast from the probabilistic item proc.
- If testing the item proc itself, set `wildfire_chance` to `100.0` only in the disposable test config, restart that test instance, and keep the effect-holder's last attacker non-player.
- Do not infer success from source presence, a successful build, or a `Done` line. Require exact jar discovery, the relevant effect/attacker state, log inspection, and a live server-thread/user-path observation.

## Acceptance evidence

Record, for each A/B run:

- exact mod and dependency filenames plus hashes;
- whether the fix jar was discovered and loaded;
- which cast direction was exercised, and the exact effect holder and attacker entity types;
- the exact entity type under `-- Entity being ticked --` when the report exists;
- commands and timestamps;
- log lines around the effect tick;
- process state after the observation window;
- whether a crash report existed;
- whether an accompanying watchdog report exists, and whether it carried a live server thread;
- any separate fire-propagation observation.

Treat `no crash observed` as insufficient if the Wildfire tick was never proven. Treat a crash without the expected `WildfireEffect` path as a separate candidate, not confirmation of this regression.
