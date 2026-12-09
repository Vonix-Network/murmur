# Removed-mod worldgen orphans (unbound registry value)

## Signature

```
Description: Exception in server tick loop
java.lang.IllegalStateException: Trying to access unbound value
'ResourceKey[minecraft:worldgen/structure / <ns>:<structure>]' from registry Wrapped[...]
  at net.minecraft.core.Holder$Reference.m_203334_(Holder.java:147)
  at net.minecraft.world.level.chunk.ChunkGeneratorStructureState.m_255018_(...:75)
  at ...ServerLevel.<init>
```

This is a **data-completeness** failure, not a code bug and not a JVM/OOM problem. The
world asked the structure registry for a structure that no loaded datapack declares.
`Holder$Reference.m_203334_` is `get()`, and unbound means the id exists as a pointer
somewhere but no provider registered it.

## The tell: check the mod-list diff BEFORE reading the stack

On a mclogs-style upload the diff block names removed jars. A removal that owns a
worldgen namespace strands every reference to that namespace. In one confirmed case
(When Dungeons Arise via IDA):

- `Removed mods: IDA v2.1.1-1.20.1.jar` (`integrated_dungeons_arise`)
- Crash id: `dungeons_arise:ceryneian_hind`

Decisive proof that the removed jar was the provider, and that the remaining
similarly-named jar was not:

```bash
unzip -l IDA_v2.1.1.jar | grep 'data/dungeons_arise/worldgen/structure/' | wc -l   # 21 structs + 2 sets
unzip -l SevenSeas.jar | grep -c 'ceryneian'                                        # 0
# SevenSeas only ships data/dungeons_arise_seven_seas/ - a DIFFERENT namespace
```

So "When Dungeons Arise: Seven Seas" is not a substitute for the base mod, and
"Integrated Dungeons and Structures" (idas) contains zero `dungeons_arise:` strings.
Do not accept a name match as dependency coverage; grep the jars.

## Reading the loader's own warning instead of the crash

A pack guard often logs the orphans before the crash. These three lines are the full
work list:

```
Registry ... worldgen/configured_feature has entries that something points at but nothing registered: [...]
Registry ... worldgen/placed_feature     has entries that something points at but nothing registered: [...]
Registry ... worldgen/structure          has entries that something points at but nothing registered: [...]
```
Plus a `MappedRegistry` WARN naming the surviving `structure_set` tag, e.g.
`Not all defined tags for registry minecraft:worldgen/structure_set are present in
data pack: dungeons_arise:major_avoid`. That orphan tag is what keeps a dangling
reference alive even after the structures are gone — a tag file (`replace: false`)
still pointing into the dead namespace.

## Fix

Re-add the removed jar at the pack's pinned version. Removing a worldgen provider from
a pack that has references to it is not a supported configuration; the mod is
`required` in effect even if no metadata says so. If the removal was deliberate, the
whole namespace must be stripped from every tag/structure_set/quest reference too —
which is pack-author work, not a player workaround.

Note the crash is on the **integrated server** during `ServerLevel.<init>`, so it
fires on entering any world (new or existing) in singleplayer, and on a dedicated
server at boot. It is not per-world corruption.

## Do not confuse with

- `Out of space in CodeCache for adapters` — client JVM code-cache, unrelated.
- A `Missing registry` crash naming a mod still present — that is version skew, not
  removal.
- Multiple orphan namespaces in one log (e.g. `hexerei:` features too) mean several
  removals in the same diff; enumerate all of them, don't fix only the one in the
  crash stack.
