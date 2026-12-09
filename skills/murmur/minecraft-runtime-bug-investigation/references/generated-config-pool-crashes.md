# Crashes caused by a generated config pool that outlived its dependency version

Symptom class: `Ticking entity` or a codec failure whose stack has **no mod frames** — just vanilla collection plumbing, a Guava transform, and a constructor. `NullPointerException: Cannot read field "x" because "p_12345_" is null`, thrown from inside a vanilla record/enum copy-constructor.

That shape means the fault is the *stored value*, created earlier, not the dereference. Look for a producer that feeds an unresolvable id into a codec `load()`.

## Mechanism

Many mods materialise a registry snapshot into config JSON at runtime — effect/mob/item/block pools under `config/<mod>/modular/*/<pool>.json` (Infinite Dimensions: `config/infinity/modular/*/effects.json`). The consumer picks a random key and calls a codec:

```java
customEffects.add(MobEffectInstance.load(compound));   // null when the id is not registered
```

`load()` is `CODEC.parse(...).resultOrPartial(logger).orElse(null)` — it **logs a partial-result error and returns null**, it does not throw. The null is then stored unconditionally into a component/field.

On use, vanilla iterates that store:

```java
// PotionContents.customEffects()
return Lists.transform(this.custom_effects, MobEffectInstance::new);
```

The transform calls the copy constructor with `null`, which reads the field at its first line → NPE on the server thread. This is why the trace blames Guava and a constructor while the actual defect is a stale config entry.

## Diagnose: audit against the INSTALLED registry, not the pack snapshot

This is the step that decides whether the whole diagnosis is right or wrong.

**Build an audit mod that applies the exact call the crashing code applies.** Run it on `FMLLoadCompleteEvent`, not in a `@Mod` constructor — the registry is only final after mod construction, so an early check reports false negatives.

```java
// per pool key, exactly mirroring the producer's call:
ResourceLocation key = ResourceLocation.parse(id);
boolean registered = BuiltInRegistries.MOB_EFFECT.getHolder(key).isPresent();

CompoundTag probe = new CompoundTag();
probe.putString("id", id);
probe.putInt("duration", 200);
boolean producesNull = MobEffectInstance.load(probe) == null;   // the authoritative test
```

Classify three ways, because the handling differs:

| Class | Meaning | Action |
|---|---|---|
| `MALFORMED` | not a valid `ResourceLocation` | fix the typo |
| `UNREGISTERED` | valid id, no registered effect | remove, or correct namespace/path |
| `NOT_AN_EFFECT` | id resolves in a *different* registry (entity/item/block) | remove; the pool categorised it wrong upstream |

Report each id **with the file it lives in**, so the operator edits exact entries instead of guessing. Write a machine-readable report next to the config root and log a one-line `VERDICT=CLEAN|ACTION_REQUIRED` so the console alone answers the question.

### The version-mix trap that invalidates a correct hypothesis

A local pack snapshot is **not** the live server. Auditing the stale pool against the *pack's* dependency version can return `CLEAN` and appear to disprove a true finding, because that older version still registers the removed ids.

Before auditing, establish the live version of **every** mod in the pool's namespace, from the crash report's own ModList (`<jar> |<name> |<modid> |<version> |Manifest:` lines). If the live version differs from the pack, swap the live jar in first, then audit. State explicitly which version mix the audit ran against, or the result is not evidence.

Symptom that you have this problem: the audit says CLEAN but the crash still has a null producer. Do not conclude "config is fine" — conclude "wrong version mix" and re-audit.

## Prove version drift from bytecode

When the hypothesis is "the dependency removed an id", confirm it directly rather than inferring from the audit:

```bash
VF=$(find ~/.gradle -name 'vineflower-*.jar' | head -1)
for jar in old.jar new.jar; do
  rm -rf x && mkdir x && cd x && unzip -q -o ../$jar '<pkg>/ModEffects.class'
  java -jar "$VF" --silent <pkg>/ModEffects.class \
    | grep -oE 'register[A-Za-z]*\("[a-z_]+"' | sed 's/.*("//;s/"//' | sort > /tmp/eff_$jar.txt
  cd ..
done
comm -23 /tmp/eff_old.jar.txt /tmp/eff_new.jar.txt   # removed between versions
```

Then intersect that removed set with the pool keys — the survivors are the null producers. This is the evidence that a pool entry is stale rather than misnamed.

## Fix, in preference order

1. **Delete the stale pool entries.** One JSON file, reversible, no jar, removes the null at its source. This is the production fix. Back up the original beside it.
2. **Regenerate the pool** by deleting it and letting the mod rebuild it, if the mod supports that — verify by diffing against the audited-clean result rather than assuming.
3. **Report upstream**: the missing null-check is that mod's defect regardless.

## Residual hazard: data already on disk

Removing pool entries stops **new** poisoned objects. Anything already saved carries the old value and still faults on use. Decide explicitly:

- wait for it to despawn / be cleaned, or
- sweep the specific entities holding the retired id, or
- install an ingress scrub (see `neoforge-mixin-compat-mod`) as containment while saved data drains.

Say which one you chose and what it does not cover.

## Pitfalls

- **Do not assume the pool is stale because it *looks* stale.** Several ids in such a pool legitimately belong to dynamically-registered effects and resolve fine at runtime. Only the `load()`-based audit settles it.
- An id that belongs to an uninstalled mod is indistinguishable from a removed one by string alone — resolve against the registry, never by grepping jar contents alone.
- If a sibling mod hard-fails on the newer dependency (`InvalidInjectionException: @Inject ... could not find any targets matching '<method>'`), that is a **separate** incompatibility of the test instance, not this crash. Note it, do not widen the fix into it.
- Boot the verification server with the pack's real `config/` copied in, or pool-dependent code paths never execute and the defect does not reproduce.
