# Parallel multi-subagent implementation fan-out (large Minecraft/mod builds)

Reusable recipe for implementing a large, many-module, multi-lane mod fast when the owner
wants max parallelism (raise `delegation.max_concurrent_children` when authorized). Keeps
correctness on economy/money/work (dupe-prone) work while maximizing concurrency.

## Contract-spec-first fan-out (the key trick)

Do NOT serialize feature modules behind the foundation worker. Write a **pinned written
contract spec** up front (interface signatures: e.g. `EconomyService` getBalance/credit/debit/
transfer/set/reset; `Money` as `long` minor units scale 1000; `Storage`; faucet/sink policy), then
dispatch the feature modules in parallel against that spec — NOT against the foundation worker's
live output. The foundation worker implements the same spec in parallel. Parent reconciles any
small drift after all land. Without this, one big module becomes the serial long pole and the
fan-out buys nothing.

## Disjoint ownership on a shared tree

One lane shares one `common/` package tree. Partition subagents by package directory so no two
workers write the same files: foundation owns core/economy/payment; each feature module owns
jobs/, guishop/, signshop/, auction/. Rules:

- The parent owns the shared init file (`Common.init()` / `VecoCommon.java`) — NO worker edits
  it. Each module exposes a `Registrar`/`init()` hook; parent wires them after the wave lands.
- Tell workers: if your brief scopes a file a sibling owns, do not edit it; read its placeholder
  and preserve it.
- When a worker gets a "file modified by sibling" write warning, it must re-read the file before
  writing (never overwrite a sibling's change blind).

## Direct-Grok parallel fan-out with a frozen file contract

When several direct Grok CLI workers (not Hermes children) build one feature, the partition rule is
stronger than "disjoint packages": each worker gets an **exclusive file allowlist** plus a **frozen
signature contract** written to a shared path that every brief must read first. The contract fixes the
types crossing the seams (records, enums, interface methods) so the pieces compile against each other
before they ever meet.

Each worker also gets a "merge-stub" allowance: if it needs a sibling's not-yet-existing type to
compile standalone, it may create a clearly marked stub (`// MERGE-STUB: replaced by <other worker>`).
The parent deletes every stub at merge time and drops the real file in. This keeps three workers
independently green instead of blocking on each other.

The parent then owns two things no worker may touch: the **shared registration/wiring file** (command
dispatcher, module init) and any type whose ID/scheme is a project-wide contract. Workers report the
wiring call they need as `unresolved`; the parent performs it during merge. A live boot of the merged
candidate is the first real proof the pieces compose — budget parent time for it, because it is where
cross-worker seams actually fail.

### Merge procedure that survives stub drift

Workers told to create stubs will sometimes also create stubs for types *outside* their allowlist (e.g.
the pagination worker stubbing the filter and formatter classes it merely references). At merge time:

1. Pick the worker whose tree has the most owned files as the base; rsync it into a fresh merged tree.
2. **Delete every `MERGE-STUB` file named in any worker's `merge_stubs_created` list** before overlaying,
   otherwise a stub silently shadows the real implementation and compiles fine while doing nothing.
3. Overlay each sibling's real source files by their reported `changed_paths`, then wire the parent-owned
   registration file.
4. Read test totals from the merged tree, not from any worker's report — a worker's `tests=N failures=0`
   describes only its own slice.

A merged build can compile and pass every unit test while a cross-worker seam is still broken. The
cheap high-yield check is a **live boot plus driving the new commands from the server console**: it is
the first thing that exercises registration end-to-end, and it catches wiring and permission defects that
no per-worker test can see. Budget for it as part of the merge, not as optional polish.

## Size the fan-out to the seams, not the wish
More workers is not faster. Split only where the file sets are genuinely disjoint; a feature whose
parts all converge on one query/state path cannot be parallelized by adding writers to that path —
you get merge conflicts and duplicated logic instead of speed. When the owner asks for N parallel
agents, prefer the smaller number that maps to real seams (e.g. search/pagination, filters,
formatting) and say why. A single shared interface plus three disjoint owners beats five overlapping
ones every time.

## Lane-parallel builds

Separate MC-version lanes are **disjoint workspace trees** — run them as independent subagents
in parallel. Bundle one lane's modules into one worker (a lane is a unit), don't split a lane's
shared common tree across workers. Cross-cutting tasks (metadata/schema unify, config pack,
README) are independent — dispatch them in the same wave.

## Brief + result contract

- Each brief: scope (exact owned dirs), contracts to implement against, constraints, and an
  output_schema-driven RESULT file. Point at durable `.workflow/<x>-brief.md` + `RESULT.md` on
  the shared workspace rather than embedding huge context inline.
- Tell long-running workers to **write files incrementally**, not all at the end — a turn-budget
  or API-timeout death then yields partial artifacts instead of a 0-file loss.
- On any worker failure, re-dispatch a fresh successor (same brief + the one correction); do not
  retry the identical oversized job that just timed out.

## Pitfall: re-test transient FS slowness before relocating the canonical tree

An NFS/network mount that suddenly reads/writes in tens-of-seconds may be slow because a
**concurrent migration or job the user is running**, not because the mount is broken. Before
copying the whole canonical tree to a local fallback (or declaring the mount dead), stop, ask,
and re-run ONE timing probe (`time` on a tiny write). Relocating canonical location over a
Runs over a transient cause creates a stale duplicate that must later be reconciled and can confuse workers.

## Pitfall: the real Gradle build is the binding gate, not source-inspection

Static javac passes (each module compiling "its slice") and a final one-large-review's read-only inspection are NOT a build. On a multiloader Architectury mod, the first real `:forge:build` at the toolchain's actual MC version surfaces mapping/API errors the static passes could not see: `BlockEntity.getTileData()` does not exist in 1.18.2 official mappings (it is `getPersistentData()`); `HopperBlockEntity.setCooldown(int)` is `private` in 1.18.2 (the common hot path must use a mixin accessor or a platform `@ExpectPlatform` hook, and per-tick automation-guard scanning belongs on the mixin/event, not an O(shops) per-tick pass). Do not claim effect-ready from "source-correct"; run the real build and read the javac errors before declaring a lane buildable. The bigger the fan-out, the more the shared `common/` tree accumulates MC-API calls that only the real mapping/compile gate validates.

## Pitfall: Architectury Loom `loom.platform` is per-project, not global

With Architectury's multi-subproject multiloader shape, `loom.platform=forge` in the ROOT `gradle.properties` forces `:common` and `:fabric` into Forge mode too; they have no forge dep and fail at their configure stage with `IllegalArgumentException: No 'forge' dependency was specified!`. Scope it per-platform: put `loom.platform=forge` in `<platform>/gradle.properties` (e.g. `forge/gradle.properties`), keep `forge "net.minecraftforge:forge:${mc}-${forge}"` in that subproject's `dependencies`, and leave the root file without a global platform. When `:forge` reports "Loom is not running on forge", that is the missing-per-project-platform symptom — add the scoped property, do not reach for a root-wide one.
