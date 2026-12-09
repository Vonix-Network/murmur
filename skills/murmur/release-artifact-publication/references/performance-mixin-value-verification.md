# Verifying that a mixin companion patch is worth shipping

Use when someone hands over a profile or audit claiming "mod X costs N% of tick, patch it".
Applies to Forge/NeoForge mixin companion mods.

## Decompose the number before designing anything

A spark node's inclusive time is **not** the target mod's waste. Attribute by owning code
before accepting a redesign premise.

Fast method that needs no spark-web UI and no account — run
`scripts/spark_profile_decode.py <key> --mods --node Class#method`; it fetches the raw
protobuf, builds the generated modules once, and prints headline stats, top pool nodes, a
per-mod self-time view, and any node's subtree. Fall back to the manual steps below only
when you need something it does not print.

Manual method:

```bash
curl -s https://bytebin.lucko.me/<profile-key> -o p.bin
```

Then decode with `spark_sampler.proto` / `spark.proto` from the spark repository
(`spark-common/src/main/proto/spark/`). Notes that cost time to rediscover:

- `ThreadNode.children` is **not** a nested child list — it is a flat pool, and
  `children_refs` / `StackTraceNode.children_refs` are indices into it. Recursing on
  `.children` throws `AttributeError`.
- The same pool node can be referenced from several parents (synthetic lambdas, shared
  frames). Build a first-parent map via DFS and accept that it is representative.
- Percent = `sum(node.times) / sum(root.times)`, `times` is per time window.
- `@Inject`-generated and mixin-generated frames show up in class/method names. Search for
  `handler$` prefixes on the target class. **This is how you find out another mod already
  patched your target.**

Decompose the suspect node into: (a) the target mod's own code, (b) **other mods' code
running inside it**, (c) pack-specific third-party mixins, (d) genuinely shared framework
cost. In a real 1.20.1 pack, a `CuriosEventHandler#tick` node measured at ~10% was only
~1.0–1.5% Curios' own waste — 4.6% was accessory mods' item code, 2.26% was a third-party
mixin, 1.6% was the change-detection path.

If the only way to reach the advertised number is to change *how often* something runs
(stagger item ticks, lengthen a cadence), it is a gameplay change, not a performance patch.
Say so instead of shipping it.

## Inclusive time tells you WHERE, never HOW OFTEN

Before designing a fix, ask which **branch** the cost sits in. A handler whose expensive block
is guarded (`if (!a.equals(b)) { remove modifiers; post event; send packet; copy stacks; }`) can
cost double digits two ways: the block is genuinely expensive when it runs, or it runs every
tick when it should run rarely. Those need opposite fixes, and a profile cannot tell them apart
— it has time, not counts.

So the gate before any code is a **read-only counter probe**, not a patch:

1. Run it at low frequency (once a second), not on every tick — a per-tick probe perturbs what
   it measures and floods the log.
2. Sample the **exact comparison the hot code makes** (same `ItemStack.matches(...)`, same
   guard), so the reported rate is about that branch and nothing else.
3. Log a rate per identity (slot + item id), ignoring rows below a minimum sample count.
4. Gate it behind a system property and register it conditionally, so the shipped jar is inert
   by default.

A high rate on one identity confirms the branch is thrashing → the fix is cheap and large.
A low rate everywhere says the block is not mis-firing and **the theory is dead** — report
"no cheap win here" instead of building something. That outcome is a successful finding, not a
failed session.

## Verify the churn hypothesis against the callee, not its name

When the probe (or a profile) points at a per-tick mutation, decompile the **callee** before
building on it. A method named like a writer is frequently an idempotent *normaliser*: the
real one seen in the wild creates a missing NBT key and clamps a value into range, writing the
same bytes back on every call. That cannot break an equality check, so blaming it is wrong.

Two cheap discriminators, applied in this order:

- **Can the item write NBT at all?** Inside the tick subtree, an item stack can only acquire a
  tag via `ItemStack.getOrCreateTag` (`m_41784_`). Scan for that. Zero hits across every
  `curioTick`/`inventoryTick` subtree is a **clean negative** that refutes the whole theory in
  one pass — do it before downloading anything.
- **Does it write a changing value?** `javap -p -c` the callee and read the bytecode. Idempotent
  normalisation vs. a fresh counter/timer looks different immediately.

### Trap: a mixin hook on tag access fires on reads too

A frame named like `<mod>$setTagStoredOwner` appearing inside the tick subtree is **not**
evidence of a write. Hooks that wrap tag access fire on every `getTag()` as well, so they light
up hundreds of read paths and swamp the output with false positives. Filter by the specific
writer API (`getOrCreateTag`, named setters) and by the enclosing item, never by the presence of
an access hook.

## When you cannot obtain the target jar, say so

Reading a third-party mixin's behaviour requires the exact jar. If the file is not present
locally and the public routes will not resolve it (maven coordinates that 400, an API that
needs a key), that is a **hard stop on that sub-question**, not licence to infer. Report which
version you need and why, and let the owner supply it or the panel file route be used. Inferring
what an unread mixin does and shipping a patch against the guess is the failure mode this whole
reference exists to prevent.

## Check for pre-existing patches before writing one

Grep the profile pool for `handler$<prefix>$<modid>$<method>` on the target class, and grep
`spark`'s `sources` map for optimiser mods. On 1.20.1 Curios, two mods already injected into
the exact handler a handoff wanted to rewrite. Consequences:

- Do **not** replace the whole method body — you collide with the others.
- Patch a **shared callee** instead (the static hook every caller funnels through). Same
  win, composes with other patches, and stays valid when they change.
- Report the pre-existing patches as a finding; it changes the honest expected gain.

## Mixin plugin gate: refuse rather than misapply

An `IMixinConfigPlugin.shouldApplyMixin` that compares the loaded mod version to a pin, and
returns `false` with one WARN when it differs, is the correct default for a companion patch.
Put the plugin class in a non-mixin package (e.g. `internal/`) so the mod can reference its
static state, and expose `refusedCuriosPatches()` so the mod can report
"installed but inactive" instead of treating the absence of the patch as corruption.

## Prove application three ways, not one

1. **Reflective self-check at `commonSetup`**: load the target class, scan
   `getDeclaredMethods()` for the injected handler name, throw if absent. A mixin that
   silently failed to apply looks installed while doing nothing — this is the only cheap
   guard. `@Inject` handlers are named `<configname>$<methodname>`; search a fragment.
2. **`runServer` with `-Dmixin.debug` and grep `Mixing <Mixin> from <config> into <target>`.**
3. **Production-jar boot** on a real Forge installer output, not the dev classpath.

## Two defects this gate class catches that compilation does not

- **Wrong loader for the project you are editing.** Before writing a single import, confirm the
target lane's Minecraft version and loader — the same concept moves package between them
(`net.minecraftforge.server.ServerLifecycleHooks` vs
`net.neoforged.neoforge.server.ServerLifecycleHooks`, `LazyOptional` from Forge vs NeoForge
packages, `TickEvent.ServerTickEvent` vs `ClientTickEvent.Post`). A probe written with NeoForge
imports pasted into a Forge lane compiles into a mass of unresolved symbols. Read
`build.gradle`/`gradle.properties` of the lane first; it costs one call and saves a rewrite.
- **Wrong target class.** Injecting `invalidateCaps` into `net.minecraft.world.entity.Entity`
  is a critical injection failure — that method lives on Forge's `CapabilityProvider`.
  `javap` the candidate superclass before choosing the target; `javap -p` on the class you
  think owns it, and follow `extends` until you find the method.
- **Empty refmap declared.** On 1.20.1, if every patched member is `remap=false` and the
  targets are not SRG-mangled, the generated refmap is `{"mappings":{},"data":{}}`. Shipping
  it produces `Reference map '<x>.refmap.json' ... could not be read` at startup, which reads
  like a fault. Drop the `refmap` key from the mixin JSON (keep the `mixin { add ... }` block
  in Gradle harmless) and re-verify.

## Caching safety: invalidate with what you cache from

If you cache a negative capability answer per entity, clear it on
`CapabilityProvider.invalidateCaps()` / `reviveCaps()` — the same event that invalidates the
capabilities it describes. Store the flag as a `@Unique` field on the entity, not in a static
map, so it cannot leak. Also gate on the cheap type-level question
(`getEntitySlots(entity).isEmpty()`) before trusting the cached negative.

Rejected-on-purpose designs worth recording so they are not re-attempted:

- `WeakHashMap<ItemStack, ICurio>` where the value holds the stack: the entry is unreachable
  for collection because the value references its own weak key. Leak, not cache.
- Hoisting a call out of a synthetic lambda (`getRenders()` in a slot loop): any other mod
  injecting a lambda into the class shifts the index and the patch silently misses.
