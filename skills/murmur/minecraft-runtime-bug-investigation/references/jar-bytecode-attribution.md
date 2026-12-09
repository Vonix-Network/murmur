# Attributing a modded-Minecraft runtime symptom to (or away from) a mod

Use when asked "which mod spawns / duplicates / respawns X", "this mod throws error
E whenever the chunks load", or "config key K should stop this but the behaviour
persists". The shipped jar is the authority; wiki pages, issue threads, and the
error's logger name are not.

## Method

### 1. Prove or disprove the accused mod from the constant pool

Before reading any of the accused mod's code, test whether the literal it is
blamed for exists in its jar at all. Scan `.class` entries with `zipfile` and
search for a short distinctive prefix of the message.

- **A logger name is not an origin.** The `LOGGER` that emits a line belongs to
the mod that *called* the failing code. Vanilla `DynamicOps` / codec / serializer
messages are routinely routed through a mod's logger, which makes the stack-trace
class look like the cause. Once the string is absent from the accused jar, scan
the vanilla server jar before concluding anything.
- **Error text is often interpolated at runtime** (`"Not a list: " + value`), so
  a full-message search misses. Search the prefix, then print a printable window
  around the hit.
- **`grep -r --binary-files=without-match` finds nothing inside jars.** Use
  `zipfile` over `.class` entries; bound by suffix or a 200k-entry pack takes
  minutes.

Run `scripts/jar_string_scan.py <mods-dir> [<server-jar>] --needle 'Not a list'`
for this step instead of hand-writing the scanner: it prints jar / entry /
printable window per hit, and exits non-zero when the literal is absent
everywhere, so "absent from the accused jar, present in the vanilla jar" is a
result you can quote rather than re-derive.

### 2. Enumerate every construction path, then diff the persisted fields

For "what is creating X", find every `EntityType.create`, `addFreshEntity`,
`spawn`, and `new <ConcreteEntity>` in the mod, then tabulate which persisted NBT
fields each path sets — home / restrict centre, age, ageing-disabled, tame,
owner, variant, hunger, inventory.

Classify the observed save data against that table. The path whose field-set
matches exactly is the producer; any path that differs on a single discriminating
field is excluded. The discriminator is usually a field one path stamps and the
others leave at default, e.g. worldgen pieces set a home position and grow the
entity, while a hatch path leaves age 0 and no home.

**State uniqueness as "the only *automatic* path", never "the only path".**
`/summon` and spawn eggs also construct entities outside mod code and produce the
same default-field signature. The defensible claim is that no *automatic*
source other than the named branch exists in the jar.

**A field-signature match is necessary, not sufficient — test the trigger against
when the phenomenon *repeats*.** A path whose stamped fields match the save data
is only a candidate until you show its own preconditions can fire at the observed
rate. Trace the trigger to its gate and check the gate's inputs.

Measured counter-example: a hatch path matched the save signature exactly (age 0,
no home) and was announced as the mechanism for a population that had grown ~34x
in one load window. The path was real, but its trigger was unreachable at that
rate — the breeding goal required `isInLove()`, `setInLove` is called only from
`mobInteract`, the required food item had no recipe in the mod or the pack, and
every successful mating called `resetLove()` on both parents, so each pairing
needed a fresh manual trigger. The signature was correct and the conclusion was
still wrong.

Checklist before promoting a candidate path to mechanism:
- Find the call site that *starts* the path, not just the path's body.
- Enumerate its gate conditions and prove each is satisfiable at the observed rate.
- If the gate depends on a player action, check the action is actually available
  (an item with no recipe grants no action) and whether the path resets its own
  precondition (a `resetLove`/cooldown/consumed-input step means one trigger, one event).
- If the rate cannot be reproduced from the named path, say **the throughput is
  unidentified** and keep the proven state facts. Containment can still proceed on
  the proven facts; do not ship a remedy aimed at a source you cannot name.

### 3. Read the vanilla base class before blaming a mod override

Never assert "the mod sets flag F, therefore vanilla behaviour B is disabled"
from the mod's disassembly alone. `javap` the vanilla superclass and read the
actual call site.

- A plausible override and the real gate are often two different mechanisms that
  produce the same observed outcome. Measured example of this error: assuming
  taming suppresses despawn, when `Animal.removeWhenFarAway` already returns
  `false` and the actual gate is `requiresCustomPersistence()` returning `true`
  unconditionally for the whole entity class. Both stories explain the data; only
  the vanilla disassembly distinguishes them, and only one survives a pack that
  turns the config off.
- Locate the server jar under
  `<instance>/libraries/net/minecraft/server/`. A plain
  `server-<version>.jar` may be a near-empty stub (single-digit class count) —
  use the timestamped `server-<version>-<stamp>-srg.jar`, which carries real
  class names.

### 4. A config key is not a fix until you prove the code reads it

Trace the key from its config entry to the branch that acts on it and confirm the
branch is reachable. A toggle that only gates `super.checkDespawn()` is inert when
the parent returns early on a hardcoded flag — shipping that key as advice sends
the owner to a setting that cannot change the outcome.

### 5. Treat logged codec failures as counters, not causes

`DataResult.resultOrPartial(LOGGER::warn).orElse(fallback)` logs and continues.
The read never throws and the object loads with the fallback value.

Therefore:
- The line's volume tracks how many objects are being **deserialised**, not how
  many are being created — which is why it appears "whenever those chunks load".
- Absent field → `null` → `"<type> is not a list: null"`-style message, emitted
  once per object per load.
- A non-crashing symptom of this shape is a population/state **counter**. Do not
  promote it to a cause because its volume correlates with the problem.

## Recurrent spell/item exception with player state

Use this branch when a server-tick crash repeatedly names a spell class, cast-data class, item, or player.

1. Correlate the exact crash timestamp with the preceding historical-log window. Record the last cast, attack, entity death, player action, and event/listener context; do not promote a nearby `Suspected Mods` list to attribution.
2. If a player or item is implicated, resolve the player UUID from `usercache.json`, then fetch `world/playerdata/<uuid>.dat` read-only. Parse NBT and inspect selected/equipped items, Curios slots, spell-container IDs, levels, assignment flags, and `mustEquip`. Treat the playerdata as evidence, never as a test fixture to mutate.
3. Separate the trigger surface from the faulty writer. An item may provide a spell while a companion mod supplies incompatible `MagicData`; the item provider is not automatically the setter. Search all inspected JARs for the failing data class, `setAdditionalCastData`, the failing spell class, and direct `onCast` calls.
4. Disassemble the exact loaded artifact with `javap -classpath <jar> -c -p -l <fqcn>` and cite the failing cast plus the setter/caller. Scan `.class` entries with `zipfile` rather than recursive text grep, because class constants and nested JARs are otherwise easy to miss.
5. Test one variable at a time in a retained-world staging copy: keep the trigger item/action, disable only the suspected writer, then perform a real join and the exact cast/attack interaction. A clean boot without the interaction does not verify the fix.

For a cast-data mismatch, report three tiers separately: the failing class cast is **proven**; a setter identified by bytecode is **strong attribution**; only a successful isolated reproduction is **confirmed causality**.

Pitfalls:

- Do not blame a companion mod merely because it shares an API or appears in the player inventory; shared API use proves opportunity, not data provenance.
- Do not clear playerdata, remove an item, or replace the core spellbook JAR before tracing the setter; those actions destroy useful state while leaving the writer untested.
- Do not combine several mod swaps in the first reproduction; a clean boot after multiple changes cannot identify which change removed the failure.
- Treat a newer official artifact as a candidate until its exact loader/version/dependency metadata and a real retained-world interaction test pass.

## Instrument

```bash
javap -classpath mods/<Mod>.jar -p <fqcn>              # signatures only, find the method
javap -classpath mods/<Mod>.jar -c -p -l -constants <fqcn>   # bytecode + real source lines
```

`-l` emits `LineNumberTable` and `LocalVariableTable`, so a claim can cite a
source line and a parameter name rather than "somewhere in the class".

## Output discipline

- Cite class plus bytecode offset or source line for every claim.
- Keep three tiers separate: **proven** from shipped artifacts, **inferred**
  (say so in the sentence), **unread** (name the file that would settle it).
- End with the single decisive probe that would falsify the conclusion, phrased
  as a discriminator the owner can read off the save data.
- Never conclude "no source" from an empty grep. Report `no evidence in inspected
  scope` and say what was scanned.
- **When a later step falsifies your own earlier verdict, lead with the correction
  and withdraw the claim explicitly.** A signature-level explanation that fails the
  rate test is not "mostly right"; it sends the owner to a remedy for the wrong
  cause. State what was wrong, why it failed, and which facts survive — in that
  order, before any recommendation built on the survivors.

## Tool pitfalls

- Long `javap` dumps exceed the tool output budget. Write each class to a scratch
  file and read it with offsets; do not re-run the dump.
- `search_files` in content mode over a multi-megabyte disassembly with many
  alternations can return `? matches`. Narrow the pattern or split it.
- Python scripts that print their result may return only a line count. Write the payload to a scratch
  file and read that file instead of trusting stdout.

## Client render NPE: config versus companion

Use this branch when a client report names a render-thread NPE inside a mod mixin.

1. Read the complete report and record the first exception, thread, mixin owner, failing method, and downstream renderer. A client render stack proves a client-path defect; it does not prove a server tick or network defect.
2. Pin the exact installed host jars from the live instance and record their SHA-256 values before disassembly. Use `javap -classpath <jar> -p -c -l <fqcn>` and cite the dereference and nullable producer by class/method/line or bytecode offset.
3. Download the exact client/common configs and trace candidate keys into the failing branch. An item, armor, or stat setting is not a crash switch unless the shipped code reads it on that path; recommend config only when that branch is reachable and relevant.
4. Compare the installed upstream branch/release source when available. If an unreleased upstream fix is a narrow null guard, prefer a client-only companion mixin or pinned fixed build over changing a shared helper, because other call sites may depend on its existing null contract.
5. Keep the companion redirect/injection narrow: normalize only `null` to `ItemStack.EMPTY`, preserve valid stacks, declare client-only dependencies and side, pin host versions, and verify target descriptor, `remap`, priority, `require`, and packaged metadata against the actual transformed method.
6. Build and inspect the packaged ZIP and metadata, then keep real client boot/render reproduction explicitly `UNVERIFIED` until the exact pack exercises it. Never call source presence, a clean build, or mixin registration proof of runtime activation.

Report proven artifact facts, inferred interaction risks, and unavailable runtime gates separately. Do not mutate the live pack during diagnosis; installing a companion is a separate owner-authorized effect.
