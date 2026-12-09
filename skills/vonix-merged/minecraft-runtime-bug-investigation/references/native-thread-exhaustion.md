# Native-thread exhaustion (`OutOfMemoryError: unable to create native thread`)

Depth for the crash class where the JVM cannot spawn an OS thread. It reads like an
OOM and is not one.

## Classify it before explaining it

The message is `java.lang.OutOfMemoryError: unable to create native thread: possibly
out of memory or process/resource limits reached`. It came from `pthread_create`,
not from heap allocation.

**Read the report's own memory line first.** `Memory: <used> / <committed> up to
<max>`:

- Used far below max (a third is typical) -> the heap had room. Do **not** recommend
  more RAM; the resource that ran out is native (thread stacks, PID/task limits,
  address-space commit).
- Used at or near max -> that is a heap OOM or a kill; different investigation.

Compute the container size from the max: with `-XX:MaxRAMPercentage=95.0`,
`container ~= heap_max / 0.95`. The native budget is the remainder — and it is
routinely smaller than what the pack actually needs:

| Native demand | Typical MiB |
|---|---|
| Metaspace (a 140-mod 1.21 pack measured ~420) | 420 |
| Code cache / JIT | ~250 |
| G1 remembered sets + card table | ~300 |
| Netty direct buffers | ~200 |
| Thread stacks (~1 MiB each) | scales with thread count |
| JNA / native libs | ~80 |

A 16 GiB container at 95% leaves ~820 MiB against ~1360 MiB of demand: over budget
before any burst. Also check the node line — `Virtual memory used` above
`Virtual memory max` is commit pressure, the environment in which a 1 MiB stack
`mmap` gets refused while the heap looks healthy.

## Why a thread shortage kills the whole server

A refused `Thread.start0` inside a worker-pool submission is an `Error`, not an
`Exception`. Call sites that catch `InterruptedException | TimeoutException |
ExecutionException` around `pool.submit(...)` do not catch it, so it propagates to
whatever called the pool — often the server tick loop, which produces
`Exception in server tick loop` and a full shutdown. One failed thread spawn is
unrecoverable on that path; the report points at the innocent caller several frames
above the real fault.

## Two independent defects, two separate fixes

### 1. Thread demand sized for a workstation

`Runtime.getRuntime().availableProcessors()` returns the **node's** logical CPU
count, not anything about the container's memory. On a 32-thread node with a
16 GiB container every pool sizes for the node: one mod was verified at
`Math.max(4, availableProcessors() - 4)` = 28 workers, before c2me (a pack ships
20+ c2me modules, each with an executor), Netty, and vanilla pools.

Lever: `-XX:ActiveProcessorCount=<n>`. It caps what `availableProcessors()`
reports, which shrinks *every* pool at once — the highest-leverage flag for this
class. Choose n from the memory budget (roughly 10 for a 16 GiB container), not
from the core count.

### 2. Heap entitlement eating the native budget

Lever: an explicit `-Xmx` below the container cap. `-Xmx` makes
`-XX:MaxRAMPercentage` ignored, so state both facts when shipping it and never
leave both flags in one line for someone to "tidy" later by deleting the right one.
Ship `-Xms` too when the pack's idle floor is known, to avoid commit churn.

## The mod's own escape hatch is the primary fix

When the trace ends inside a mod, that mod usually ships a config knob that routes
the work back to the main thread or caps its worker count. That is the fix to ship
**first**: it removes the exact code path that died, it is one text file, and it
needs no panel, JVM, or credential access. The JVM flags are the *underlying*
defect fix — they restore headroom but leave the trigger armed. Order it that way
even when the infra fix sounds more fundamental, and when live access is blocked
because it is then the only thing the owner can actually apply.

### Prove the config is read before the failing branch

Do not infer from documentation. `javap -p -c` the shipped class and read the
branch order. A verified example (FastSuite 6.0.7 `AuxRecipeManager.getRecipeFor`):

```
0: numRecipesOf(type)
5: bipush 100                  // MIN_SIZE_REQUIRED_FOR_THREADING
7: if_icmplt 22                // < 100 recipes -> vanilla path
10: getstatic singleThreadedLookups
14: Set.contains(type)          // <- config entry tested HERE
19: ifeq 32                    // not in list -> parallel path
22: invokespecial RecipeManager.getRecipeFor   // main-thread path
```

Config entry tested before the parallel branch -> adding the recipe type removes
the pool submission entirely. If the config were read *after* the branch it would
not help, and that difference is only visible in bytecode. Confirm the pool constant
the same way (`javap -p -c -constants` for `MIN_SIZE_REQUIRED_FOR_THREADING`).

#### Decide which entries are worth listing

The list is a gate applied *before* the parallel branch, so a type only needs an
entry if the mod would otherwise parallelize it. A size threshold (FastSuite: 100
recipes) means small types are already on the vanilla path, and an entry for them is
a no-op — it adds diff noise and implies a fix that did nothing. Check the threshold
constant in bytecode and compare it to real counts.

Count recipes by the JSON `type` field, never by filename suffix. Filenames lie
badly: one pack measured `_smelting.json` at 151 against **396** actual
`minecraft:smelting` recipes, and `_crafting.json` at 2 against **6840**
`crafting_shaped` + `crafting_shapeless`. Walk every mod jar plus on-disk
`kubejs/data`, parse each `/recipe/*.json`, and tally `json["type"]`. Publish the
counts with the recommendation so the owner can see which entries do work and which
are decorative.

#### List the recipe *type*, not the serializer

Recipe registry names are not serializer names. `minecraft:crafting` is one type
covering both `crafting_shaped` and `crafting_shapeless`, so a single entry silences
both — whereas `minecraft:crafting_shaped` is a serializer id that no recipe type
matches and is **silently ignored**. Read the real constants out of the loader jar:

```bash
unzip -o -q <server-...-srg.jar> 'net/minecraft/world/item/crafting/RecipeType.class'
javap -p -c net/minecraft/world/item/crafting/RecipeType.class | grep -oE '// String [a-z_]+'
```

#### Sweep every path that reaches the pool, not just the traced one

The stack names one caller; sibling menus perform the same lookup and are equally
exposed. Enumerate the recipe consumers before recommending entries:

```bash
for c in CraftingMenu StonecutterMenu AbstractFurnaceMenu AbstractFurnaceBlockEntity; do
  unzip -o -q "$SRG" "net/minecraft/world/inventory/$c.class" 2>/dev/null
  printf '%-30s getRecipeFor=%s getRecipesFor=%s\n' "$c" \
    "$(javap -p -c "$c.class" | grep -c getRecipeFor)" \
    "$(javap -p -c "$c.class" | grep -c getRecipesFor)"
done
```

A pack's *second-largest* recipe type can be a path nobody reported. One pack's
stonecutting measured 1487 recipes and `StonecutterMenu` calls `getRecipesFor` from
its slot listener — the same `CachedRecipeList.getRecipesFor` -> `executeUntil` ->
`submit` that crashed the crafting grid. Listing only the type named in the trace
leaves the larger hole open; say so when recommending the list.

#### List-entry placement is significant and fails quietly

In a `<` ... `>` multi-line list, each entry must sit on **its own line** — it cannot
share a line with either bracket. Verified against the mod's own parser:

| Layout | Result |
|---|---|
| entry own line, indented | valid |
| entry own line, column 0 | valid |
| entry own line, tight against `>` | valid |
| entry and `>` on one line | invalid — 0 entries |
| entry on the `<` line | invalid |
| everything on one line | invalid |
| entry after `>` | invalid — 0 entries |

Indentation is irrelevant; bracket sharing is fatal. Test the shapes when shipping a
multi-entry list, because the failing forms fail *silently* — the entry is simply
absent, which is indistinguishable from never having configured it.

### Gate the config file by parsing it with the mod's own reader

Asserting the syntax looks right is not evidence. Compile a tiny reflective harness
against the mod's own config class and run candidate vs control:

- Instantiate the exact class the mod uses. Check `javap` for its real constructor —
  `Configuration(File)` vs `Configuration(String, File)` differ, and guessing costs a
  `NoSuchMethodException`. Build the classpath from the pack's `libraries/*.jar` plus
  the mod jar.
- Read the key and print the parsed entries.
- **Run the shipped unmodified file as a control.** If the control also returns the
  new value, the gate accepts everything and proves nothing. Pass = candidate
  returns the entry AND control returns empty.
- Preserve line endings when editing (`cat -A` to confirm `^M$` on a CRLF file); a
  normalized config is a wider diff than the fix.
- **Build the classpath from every mod jar, not just the target mod.** A partial
  classpath makes the config class fail to link on a class it references — an
  `IncompatibleClassChangeError` was raised from inside the config constructor when
  only `libraries/*.jar` plus the single mod were supplied. That surfaces as a stack
  trace and reads like a parse error, so it would be reported as "config invalid"
  when the file is fine. Use `find <run>/libraries -name '*.jar'` **plus**
  `find <run>/mods -name '*.jar'`.
- **Distinguish a clean zero from a thrown failure.** A variant that returns
  `parsed count = 0` is direct evidence the entry is not recognised; a variant that
  throws is only "not proven valid". Report them as different findings — an exception
  is weak evidence and must not be dressed up as a measured rejection.

Deliver the exact file, an insertion diff (state the line count before/after), a
SHA-256, and both gate outputs. That is credential-independent and the owner can
apply it without you.

## Verification on the live server

- The reading typically happens at a setup event, so it needs a **restart**, not a
  reload.
- Grade by absence of the parallel path, not by presence of the new setting: the
  mod's per-type "recipes are parallelized" line must stop naming that type, and its
  workers (named per mod, e.g. `FastSuite Recipe Lookup Thread: N`) must not appear.
  Those lists build lazily on first use, so a quiet boot proves nothing until the
  trigger is exercised.
- Reproduce the trigger deliberately — the failing path here is an ordinary player
  action, so surviving normal play is meaningful evidence.

## Java major version

A server on an unsupported major (a 1.21.1 NeoForge pack on Java 25, when the loader
and every mod target Java 21) is avoidable production risk, but it is **not** the
cause of a native-thread refusal — the `SharedThreadContainer` frame is just the
Java 21+ thread-start path. Recommend the downgrade as a **separate** change with
its own restart so its effect stays attributable; do not bundle it into the crash fix.

## Unrelated retention artefacts the report hands you

`All The Leaks` summaries name leaked objects. A count far out of proportion to the
online player count (e.g. 21 `ServerPlayer` for 1 player) is a real retention defect
worth a separate ticket — but it is not this crash and must not be presented as its
cause. Same for browser-suffixed operator jars (`... (1).jar`, `... (1) (1).jar`):
they load fine, but flag them for renaming on the next maintenance because the next
update cannot tell which artifact is which.
