# Companion for off-thread packet serialization

Use when a network payload is serialized lazily on a thread that does not own the data — a Netty
encoder iterating item/NBT state that entity or game logic mutates — and the symptom is a kick,
`EncoderException`, or a `ConcurrentModificationException` / fastutil iterator failure inside
`PacketEncoder.encode`.

## Establish ownership before choosing a repair

1. **Enumerate every construction site** of the target packet in the loader's own classes, not just
the one in the crash stack. Scan for the constructor invocation across the mapped server jar and
name each caller. A `copy()` in one site does **not** imply the others copy: pairing-style sends
often copy the stack per slot, while an equipment/state-change path can embed live references from
a map it then broadcasts to every tracker. Both sites typically construct on the server thread, so
a construction-time capture covers both, but only if you confirmed both exist.
2. **Trace the lazy writer separately from the mutator.** `FriendlyByteBuf.writeItemStack` calls the
item's share-tag/nbt accessor during encoding. If a mod's accessor writes into the tag before
returning it (`tag.put("cap", handler.serializeNBT())` and similar), the encode path is itself a
writer — and one packet instance encoded once per recipient means several encoder threads mutating
and iterating the same map. Prove that shape from bytecode, not from the mod's name or docs.
3. **Do not assume the map implementation is the defect.** An optimization mod substituting a
non-thread-safe fastutil map changes which exception surfaces (iterator invalidation instead of a
fail-fast `ConcurrentModificationException`); it does not create the race. Disabling that
optimization is a workaround, not a repair, and it can swap a crash for a silently truncated write.

## The repair: capture on the owning thread, replay immutable bytes

- Inject at constructor `RETURN`: run the packet's **own** `write` into a scratch buffer and store
the bytes. At the encode method `HEAD`, copy those bytes into the destination and cancel.
- Replaying the packet's own writer keeps the body byte-identical to vanilla by construction — you
  never re-implement the wire format, so there is no format drift to test for.
- Both injections need `require = 1`. A silently unapplied mixin is worse than a failed boot,
  because it leaves the unsafe path live and the logs clean.
- SRG-literal selectors with `remap = false` (e.g. `m_5779_`) apply in production runtimes only, not
  in a ForgeGradle dev workspace. State that limitation when you report build success.

## Failure policy: never restore the unsafe branch

- The constructor must **not** throw: it runs inside the server tick that owns the entity tracker, so
  throwing aborts unrelated game work. Record the capture failure there and mark the packet
  unreplayable.
- Refuse at encode instead — throw a typed, cause-preserving exception on the encoder thread. Do not
  `catch (RuntimeException)` and fall back to vanilla encoding: that re-enables exactly the live
  serialization the guard exists to remove, and it silently converts a guard into a no-op for the
  one case it was written for.
- Do not widen an existing third-party guard's catch, append terminator bytes to a partially written
  NBT value, or substitute empty tags. Truncated NBT is invalid NBT handed to clients; a broad catch
  hides the defect. The owner's standard is to prevent the unsafe access, not to mute the exception.
- A helper-level test does not prove the injected wrapper propagates — the outer catch you are
  removing is outside the helper. Drive the real transformed packet class in at least one test.

## Server-only delivery metadata

A one-sided companion is not finished by putting the mixin in the `"server"` block alone:

- Set `displayTest = "IGNORE_SERVER_VERSION"` in `mods.toml`. Forge defaults to `MATCH_VERSION`, which
  flags a client that lacks the mod as incompatible — for a server-only mod that is wrong and can
  read as "players cannot join". `IGNORE_ALL_VERSION` is for client-only mods; `NONE` requires you to
  register a `DisplayTest` extension point yourself.
- Declare `side = "SERVER"` on the loader and Minecraft dependencies, and keep every client, GUI,
  render, `DistExecutor` and `@OnlyIn` reference out of the artifact. Verify by scanning the packaged
  classes for `net/minecraft/client`, `gui`, `render`, and dist-marker annotations.
- `displayTest` is a documented-metadata fix, not a runtime proof. Do not claim a client join works
  until one has actually been attempted.

## Keep fixtures out of the shipped artifact

Synthetic items, self-test drivers and server-halt machinery belong in a separate source set and a
separate `-selftest-fixture` JAR. Add a build assertion that fails when fixture or test entries
reappear in the primary JAR, and read the packaged entry list back after every rebuild.

## Baseline-versus-patched on the real pack

- Run both against the **same** scenario, with the real item resolved from the pack rather than a
  synthetic stand-in, and keep the pack's own mixins intact.
- A meaningful baseline failure names the defect (diverging payload bytes, a late NBT key present in
  the encoded output, differing bytes across concurrent encodes). A baseline that errors on imports
  or a missing class is not RED.
- The patched run must show identical bytes across many concurrent encodes, unchanged decoded values,
  and an unmodified authoritative source. One successful encode proves nothing about concurrency.
- Boot plus `Done (` proves the container started; it does not prove the packet path. Report them as
  separate gates.

## Contained full-pack run

Run the JVM inside `unshare --user --map-root-user --net` and assert containment **before** `exec`:
loopback up, no default route, external TCP unreachable. Fail closed with a distinct exit code per
condition rather than continuing, and echo a single `CONTAINMENT_OK` line into the run log so the
containment claim is greppable evidence.

Export `JAVA_HOME`/`PATH` (or call the absolute `java`) in the launcher: a `bash script.sh` invoked
under `unshare` starts a fresh shell and inherits only exported variables, so a bare `exec java`
fails with `java: not found` after containment has already passed.

Extract the verified archive into a throwaway root while keeping the archive itself in a durable,
gitignored input directory, so cleanup never destroys the only copy of a large input.
