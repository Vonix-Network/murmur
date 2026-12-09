# Entity NBT and dragon attribute triage

Reusable evidence pattern for Forge 1.18.2 servers that emit repeated entity-load warnings alongside dragon/mod errors.

## Signature split

### Blank `Skipping Entity with id`

In the 1.18.2 `EntityType` load path, the warning value is read from the serialized compound's `id` field before registry lookup. A blank value therefore points to a missing, empty, or wrong-typed `id`; it is not enough evidence to name a dragon entity. Nested passengers or stored entities can fail while the visible parent object is valid.

Treat repeated output as a retrying producer or persisted-data problem. Preserve the complete warning line, the nearest stack/caller context, timestamps, and whether the spam follows a chunk, player, or interaction. Search the exact world copy's entity region files and relevant block-entity payloads only after taking a backup.

Carry On beehives and bee nests are a known Forge 1.18.x cause of this exact blank-ID symptom. When Carry On is installed, inspect `<world>/serverconfig/carryon-server.toml`; adding `minecraft:beehive` and `minecraft:bee_nest` to the existing `[blacklist].forbiddenTiles` array prevents future pickup-generated records. It does not repair an already malformed saved record. Remove/rebuild only the identified block or NBT record in a backup-derived candidate, then reload the same chunk and verify the warning count.

Do not use `/kill @e` as a first response: an entity that fails before construction cannot be selected, and the malformed source may be retried. Do not globally lower the Minecraft logger or suppress all `EntityType` warnings.

### `Entity ... has no attributes`

Keep this separate from entity deserialization. Inspect the exact loaded mod JAR, not only a source tree or filename. Use `javap -v` or a pinned decompiler to verify:

- the entity class has a `createAttributes()` builder;
- the handler method is annotated with `@SubscribeEvent`;
- the containing subscriber is on the correct bus;
- the entity type is registered before the attribute event fires.

Forge's `EntityAttributeCreationEvent` is a MOD-bus lifecycle event. A subscriber annotated only with `@Mod.EventBusSubscriber(modid="...")` uses the default Forge bus and can silently miss this event. The source/fork repair is normally to specify `bus = Mod.EventBusSubscriber.Bus.MOD`, or to register the handler directly on the mod event bus. A small companion MOD-bus handler is an acceptable fallback when the original dependency cannot be changed.

## Bytecode evidence recipe

For an exact artifact:

```bash
jar tf mods/<exact-mod>.jar | python3 -c 'import sys; print("\\n".join(x.strip() for x in sys.stdin if any(k in x.lower() for k in ("entity", "event", "attribute"))))'
javap -classpath mods/<exact-mod>.jar -c -p <entity-class> <registry-class> <event-class>
javap -classpath mods/<exact-mod>.jar -v -p <event-class>
```

Record the entity registry ID, builder values, event annotation, bus annotation, loaded JAR filename, and SHA-256. Do not infer a fix from a class existing in the archive; verify the runtime discovery line and the actual event path.

## Isle of Berk example

The exact `dragon_fire_variants-1.7.0.jar` inspected during the Isle of Berk investigation contained:

- registry ID `dragon_fire:fire_nation_soldier`;
- `FireNationSoldierEntity.createAttributes()` with the mod's declared base values: max health 30, movement speed 0.3, attack damage 6, and armor 35;
- `ModEvents.registerAttributes(EntityAttributeCreationEvent)` that puts those attributes;
- a class-level `@Mod.EventBusSubscriber(modid="dragon_fire")` annotation without an explicit MOD bus.

The matching disposable runtime emitted repeated `Entity dragon_fire:fire_nation_soldier has no attributes`, which is consistent with the handler being subscribed to the wrong bus. Repair this with normal Forge event registration, not a Mixin into `EntityType`.

## Candidate acceptance gates

1. Capture a complete production log window; if the ID is truncated or blank in the source message, label ownership unresolved.
2. Pin the server ID, Minecraft/Forge/Java versions, mod filenames, config hash, world backup, and candidate hash.
3. Reproduce in a disjoint disposable copy with the exact mod/config stack.
4. Apply only the narrow candidate: Carry On blacklist plus targeted saved-data cleanup, or MOD-bus attribute registration.
5. Verify boot, mod discovery, entity registration, chunk reload, and the affected gameplay path.
6. Scan for remaining `Skipping Entity`, `has no attributes`, crash, and linkage signals.
7. Use an independent read-only verifier against the exact candidate before acceptance. Acceptance does not authorize production deployment or world mutation.

## Research anchors

- FTB issue reports document the blank `EntityType` warning in association with Carry On and beehive handling.
- Forge's `EntityAttributeCreationEvent` source identifies it as an `IModBusEvent` and documents its entity-attribute registration role.

These anchors support the hypothesis; exact ownership still requires the complete live warning context and a reproduction or saved-data attribution.