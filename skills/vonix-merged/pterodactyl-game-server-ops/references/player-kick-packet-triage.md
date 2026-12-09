# Player-kick packet and entity-NBT triage

Use this branch when a player joins successfully and is then kicked with `Internal Exception`, `EncoderException`, or a Netty packet-encoding error.

## Procedure

1. Pin the live server identity and read a fresh snapshot before interpreting the log. Record server state, resource telemetry, and the observation time; `running` is only context, not a health verdict.
2. Read **both** `/logs/latest.log` and `/logs/debug.log`. `latest.log` carries the one-line kick; `debug.log` carries the **full stack trace** — the encoder frame chain, the map implementation, and which mixin was in the path exist only there. A diagnosis built from `latest.log` alone is a guess.
   - Know the read effector's window. A line-filtered read matches only inside the bytes it actually fetched, so a multi-megabyte log returns `matched_lines: 0` for a string that occurs hundreds of times in the tail. Treat `matched_lines: 0` on a large file as "not in the fetched window", never as "absent". For anything past the head window, fetch the whole file through the signed `files/download` route and grep locally.
   - `lost connection`
   - `EncoderException`
   - `Error receiving packet`
   - `PacketEncoder`
   - `ClientboundSetEquipmentPacket`
   - `Packet data`
   - `CompoundTag`, `NullPointerException`, `ArrayIndexOutOfBoundsException`
   - `Neruina caught an exception`
   - `Can't keep up`
3. Correlate timestamps to the same player and event. **Establish the server log's timezone before matching a player-reported time** — game servers often log wall-clock local time, not UTC, and a player's own client log uses their local time. Match the server line to the client line to prove the offset instead of assuming it. Confirm whether the player reached `joined the game`; a post-join kick is a different branch from authentication or configuration-phase timeout.
4. When filters identify a candidate event, request one bounded unfiltered log window (`max_bytes` no greater than the effector limit and `max_lines` within its limit) and inspect the stack and nearby packet-data lines. If the tool persists a large JSON result, parse its `content` field locally instead of re-requesting the same remote file.
5. Classify the direct failure from the packet path, not from a generic warning. An equipment packet that fails in `FriendlyByteBuf.writeItemStack` → `CompoundTag` points to an item/entity NBT serialization problem. A packet-data record containing an entity ID and held item identifies the broadcast payload to inspect. When a malformed-traffic guard mod is installed, it is the cheapest way to name the packet: its `Packet:<class> caused an error above, printing name & data` line plus the JSON blob gives the packet class, entity ID field, and the held item in one record — read that before theorising about which packet failed.
6. Correlate the server-thread or tick-side stack with the entity implementation. Treat a named mob and held item as the affected payload, not proof that the mob mutated the tag. Nearby reader stacks do not establish the same map object's identity or identify its writer. Treat concurrent mutation as a hypothesis until ownership, the writer, and timing are demonstrated. **Tabulate entity IDs and affected recipients before proposing removal.** Different IDs establish that the failure is not confined to one runtime entity ID; they do not prove respawning, ownership, or that every tracking player disconnected without a tracking roster.
7. Separate secondary load evidence from the kick cause. `Can't keep up!` may explain latency or timing, but it does not replace a packet-encoder/NBT stack as the direct diagnosis.
8. Re-read the latest log after the investigation. Report whether the signature is still recurring, absent from the current window, or unresolved; absence after reconnect is not proof that the world entity was fixed.

## Inspect overlapping JARs before choosing a fix

1. Match suspect mod names, versions, sizes and loader metadata against the current server inventory; compute hashes of the actual live JARs through an approved read route. If only a local copy is available, hash it and state that matching filename and size do not prove byte identity.
2. Inspect packaged mixin configuration and target classes using `javap -c -p -v -classpath <jar> <fully.qualified.MixinClass>`; read annotations, method bodies and exception tables, not class names alone. Reconcile runtime-generated handler names against the actual packaged handler and the incident stack.
3. Compare the thrown exception with the exact existing guard's catch table using `javap -c -p -v`. A `ConcurrentModificationException` catch does not catch `NullPointerException`. Inspect what was already written before the catch: appending `TAG_End` cannot generally repair a partially written NBT value, and even a parseable shortened compound can lose fields. Do not widen the catch or call that fallback benign without exact decode and semantic-value checks. Do not rely on switching to `HashMap` for correctness; its fail-fast detection is best-effort, not synchronization.
4. Trace every packet-construction path → equipment list ownership → `ItemStack` copy → loader share-tag/capability hooks → encoder, then trace mutation separately. Do not infer thread ownership for all packets from the entity-pairing constructor site alone. Inspect hooks such as `getShareTag` from exact bytecode: a getter can mutate NBT during serialization, and multiple recipient encoders may share one packet instance even when its item was copied from the world. Verify whether vanilla and installed mixins already copy and where mutable aliases survive; an eager copy can still race while traversing the source. Inspect co-installed NBT and item-stack mixins before adding an injector. A safe snapshot needs a demonstrated ownership or synchronization boundary shared by the writers, not a lock used only by the serializer.
5. Describe an optimization toggle as a reversible configuration workaround, not a mixin JAR or proven repair. A `.patch` is a text diff; a standalone mixin fix is a compiled, loader-compatible JAR. State when neither has been built or runtime-tested.
6. Before implementation, execute and retain a failing regression against the unpatched packet path. Prefer deterministic mutation-after-capture or barriers over sleep-based stress alone. Against the candidate, round-trip the actual equipment packet through encode/decode and assert entity ID, slots, counts, item identity, nested compounds/lists/arrays, and relevant share-tag/capability values. Mutate the source after capture, encode repeatedly for multiple recipients, and verify the authoritative source remains unchanged by the patch. Check that genuine failures still surface with useful diagnostics. Report synthetic mechanism proof, packaged minimal-stack proof with overlapping mixins, full matching-pack reproduction, and production-JAR hash parity as distinct gates; an unrun gate is not covered by another passing level. Apply production changes only after acceptance and separate effect authority.

## Safe disposition

Do not restart blindly, delete the entity, alter player data, or swap a mod during read-only diagnosis. A targeted entity removal or mod/config change is a separate player-impacting effect: require owner authority, a fresh player check, an explicit rollback scope, and post-effect log/readiness verification. Preserve the pre-effect log evidence before changing the world. Before cleanup, retain the complete causal stack and packet-payload windows, source-log hashes, exact input-JAR hashes, and regression commands/results in the scoped evidence store. Sanitize protected content through the approved route; do not delete all reproducibility evidence as temporary-download cleanup.

## Sweep the log for other failure signatures while you are in it

Enumerate every `lost connection: Internal Exception` line by timestamp, player, and exception class; group additional signatures separately for investigation. Missing `PacketEncoder` frames or packet-data dumps means attribution is unproven, not that a second signature is necessarily unrelated or impossible on the same path. Keep a reported rejoin socket disconnect unclassified until its own client/server event is correlated; do not inherit the preceding kick's diagnosis from proximity alone.

## Reporting

Report the exact player-facing symptom, timestamped signature, packet/entity/item correlation, direct versus secondary causes, current recurrence status, and the smallest owner-authorized remediation candidate. State plainly when no effect was performed.
