# Mixin port runtime gates

A mixin port that compiles clean can still be **completely dead at runtime**. Compilation only proves the handler's own parameter types are self-consistent; it proves nothing about whether the injection will bind to the real target class. Every defect class below survives a green build and is found only by booting a server.

## Boot every ported cell — a green build is not a gate

Treat "compile + package succeeded" as necessary but not sufficient. Before accepting a ported loader cell, boot the real server with the exact built artifact and read the readiness lines from the log. A cell that has never been booted has unverified mixin bindings, and an unverified binding can be a total loss of that audit feature with no error anywhere.

Minimum evidentiary bar for a cell:

```bash
# readiness markers in the boot log
grep -E 'Done \(|online\.|bootstrap complete' logs/boot.log
# fatal transform / startup failures
grep -E 'MixinApplyError|InvalidInjectionException|Invalid descriptor|FatalStartupException' logs/boot.log
```

Also verify the mod's own initialization lines and that the database/schema initialized. An artifact that loads but never initializes its storage is not a pass.

## Defect class 1: callback type follows the TARGET's return, not the handler's

A non-void target method requires a `CallbackInfoReturnable<T>` callback regardless of whether the handler itself returns anything. Only a `void` target takes `CallbackInfo`. Retargeting an injection to a method that returns a value without also swapping the callback type produces:

```
InvalidInjectionException: Invalid descriptor on <Mixin>->@Inject::<handler>(...)V!
  CallbackInfoReturnable is required!
```

**`require = 0` does not legalise an invalid callback descriptor** — `require` controls whether the *target method* must be found, not whether the callback signature is legal. Soft-require is no defence against this class.

Rule: when you retarget `@Inject` from a void method to a value-returning one, change the callback AND its generic type in the same edit.

## Defect class 2: descriptor arity/order drift

The parameter list of a target method moves across MC versions — parameters get inserted, reordered, and retyped. Keeping a prior version's signature produces a mismatch naming both the expected and found descriptors:

```
Invalid descriptor on <Mixin>->@Inject::<handler>
! Expected (BlockState, LevelReader, ScheduledTickAccess, BlockPos, Direction, BlockPos, BlockState, RandomSource, CallbackInfoReturnable)V
  but found (BlockState, Direction, BlockState, LevelAccessor, BlockPos, BlockPos, CallbackInfoReturnable)V
```

Read the *expected* descriptor in that message — it is the authoritative current signature and tells you the exact new parameter types and order. Do not guess from the old source.

## Defect class 3 (silent): `require = 0` hides a dead injection

The dangerous class. With `require = 0`, a target that no longer exists produces **no error, no warning, and no log** — the injection simply never applies. The server boots clean, looks healthy, and silently fails to record the events that mixin was written to capture. For an audit/rollback tool this means unlogged changes and failed rollbacks on a live server, which is worse than a crash because nothing surfaces it.

Concrete shape: a mixin targeting `TntBlock.explode(Level, BlockPos, LivingEntity)V` in a version where only `prime(Level, BlockPos, LivingEntity)Z` exists. The build was green and the lane had shipped. The attribution never ran.

## Verify every injection against real bytecode

Do not trust the mixin JSON, the prior lane's source, or a same-named method. Dump the actual target class and compare:

```bash
# extract the real Minecraft class from the server jar and list its methods
unzip -o server.jar 'net/minecraft/world/level/block/TntBlock.class'
javap -p net/minecraft/world/level/block/TntBlock.class | grep -iE 'prime|explode|wasExploded'
```

Checklist per injection site: the target class exists, the named method exists with the exact descriptor, the callback type matches the target's return, and the injection kind (`@Inject` vs `@Redirect`) still matches the call shape.

**Beware a Minecraft server jar that is a bundler wrapper.** Modern server jars may contain the real classes nested inside `META-INF/versions/<version>/server-<version>.jar`. A `javap` against the outer jar finds nothing, and a script testing `if javap ... grep -q <method>` will report "method does not exist" for a **false** reason — a missing extraction, not a missing method. Always confirm the `.class` file exists before trusting a negative result:

```bash
unzip -o server.jar 'META-INF/versions/<ver>/server-<ver>.jar'
unzip -o META-INF/versions/<ver>/server-<ver>.jar 'net/minecraft/.../Target.class'
ls -la net/minecraft/.../Target.class        # must exist before concluding anything
```

A negative conclusion drawn from a failed extraction is an invalid test, not evidence. Re-run it properly before reporting a defect.

## Raise `require` to 1 where the target genuinely exists

Once a target is confirmed present, set `require = 1` so a future mapping change fails **loudly at boot** instead of silently disabling the feature. Convert `require = 0` to `require = 1` on every site you have bytecode-verified.

Keep `require = 0` only where a target legitimately varies across mapping variants AND you have an explicit, tested fallback path — and document which variants it covers. Burn down the soft-require inventory as a tracked backlog, because the count of `require = 0` sites is a direct proxy for unverified audit coverage. Audit these across **shipped stable lanes too**, not only the new cell: a lane that shipped before boot-testing existed can carry dead injections in production.

## Audit the whole cell, not just the reported failure

When a boot fails on one mixin, other mixins in the cell are unvalidated — the crash aborted startup before they were transformed. Fixing only the reported defect reveals the next crash on the following boot. Audit **every** `@Inject`/`@Redirect` in the cell in one pass against real bytecode, and report a table of mixin / target / method / descriptor-OK / callback-type-OK / action taken.

## Boot harness notes

- Run boot tests from a **local disk** path. A slow network filesystem can time out the loader's own server-bundling step (a `TimeoutException` from the bundler, not from your code) and produce a failure that looks like a defect in the port.
- A Fabric mod declaring a hard `fabric-api` dependency will refuse to start without the API jar present — stage the matching Fabric API build into `mods/` alongside the candidate.
- Use a throwaway world name, a non-production port, `online-mode=false`, and a bounded heap. Verify the port is released and the exact PID is dead after the test.
- Cross-loader parity is checkable cheaply: compare the initialized schema version and table set in each cell's database. Identical schema across loaders on the same MC version is real parity evidence.

## Reporting

Report a cell as `BOOT_VERIFIED` only when you personally ran the boot against the exact artifact hash and can quote the readiness lines. Distinguish `BUILD_VERIFIED` (compiles/packages) from `BOOT_VERIFIED` (loads and initializes). Never let a worker's boot log stand in for the parent's own re-run on a repaired artifact — a repair invalidates all prior boot evidence for that cell.
