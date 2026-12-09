# "Out of space in CodeCache for adapters" — diagnosis and fix

## What the error actually is

`java.lang.VirtualMachineError: Out of space in CodeCache for adapters` is thrown by
HotSpot, not by a mod. Chain, read from OpenJDK 21u source:

```
Method::make_adapters (oops/method.cpp)
  -> AdapterHandlerLibrary::get_adapter (runtime/sharedRuntime.cpp)
       returns null when create_adapter -> AdapterBlob::create returns null
  -> AdapterBlob -> BufferBlob::operator new
       -> CodeCache::allocate(size, CodeBlobType::NonNMethod)
```

The throw site is `THROW_MSG_NULL(vmSymbols::java_lang_VirtualMachineError(),
"Out of space in CodeCache for adapters")`; before VM init completes it is
`vm_exit_during_initialization` with the same message.

## Why it is NOT simply the non-nmethods heap

`CodeCache::allocate` has a fallback chain when `SegmentedCodeCache` is on and
`expand_by` fails:

```
NonNMethod -> MethodNonProfiled -> MethodProfiled -> MethodNonProfiled
```

So a full `non-nmethods` heap alone degrades to spilling into method heaps and does
not throw. The error therefore means **all** code heaps are exhausted. Setting only
`-XX:NonNMethodCodeHeapSize` fixes nothing. The governing flag is
`-XX:ReservedCodeCacheSize`.

## Defaults to compare against (JDK 21, ergonomic)

Measured on a normal 8-CPU host:

| Heap | Default | With `-XX:ReservedCodeCacheSize=512m` | With `512m` + `-XX:NonNMethodCodeHeapSize=64m` |
|---|---|---|---|
| total | 240 MiB | 512 MiB | 512 MiB |
| non-nmethods | 5.55 MiB | 5.55 MiB (unchanged) | 64 MiB |
| profiled | 117 MiB | 253 MiB | 224 MiB |
| non-profiled | 117 MiB | 253 MiB | 224 MiB |

Note the trap: raising the total does **not** raise `non-nmethods`. Setting
`NonNMethodCodeHeapSize` alone redistributes the *same* total. Setting two of the
three makes HotSpot rebalance so the sum still equals `ReservedCodeCacheSize`.

## Diagnostic order

1. Read the crash report's `JVM Flags:` line. A pack shipping no
   `-XX:ReservedCodeCacheSize` runs the 240 MiB default.
2. Rule out heap OOM: compare the `Memory:` line used/committed against max.
3. Confirm the allocation that crossed the line from the log — usually an
   async/worker-thread startup phase (JEI tooltip or search-index build).
4. Check whether the pack's version bump changed the amplifying mod, not the
   loader/MC version. Trial-and-error reinstalls do not move this class of bug.

## Fix (client-side, reversible)

In the launcher's per-instance JVM arguments:

```
-XX:ReservedCodeCacheSize=512m -XX:NonNMethodCodeHeapSize=64m
```

`1g` is safe for very large packs (reserved, not committed). Validate any proposed
combination before shipping it:

```bash
java -XX:ReservedCodeCacheSize=512m -XX:NonNMethodCodeHeapSize=64m \
     -XX:+PrintFlagsFinal -version | grep -E 'CodeHeapSize|ReservedCodeCacheSize'
```

A wrong split aborts startup with `NonNMethodCodeHeapSize (...) +
ProfiledCodeHeapSize (...) + NonProfiledCodeHeapSize (...) is greater than
ReservedCodeCacheSize`.

## Amplifiers worth naming (not causes)

- Async/parallel startup work that computes item tooltips for every ingredient: each
  distinct signature needs an adapter blob, and adapter blobs are never swept.
- Packs with 100+ `ItemTooltipEvent` listeners multiply that cost per item.
- Prematurely "fixing" a specific worker-thread mod is usually wrong; the cache is
  a shared budget, and the throw lands on whichever thread allocates last.

## Honesty note

This failure is hard to reproduce synchronously in a bounded local test: it needs a
specific volume of adapter allocation plus a nearly-full cache. Cite the HotSpot
source chain and the measured flag splits as proof of mechanism; do not claim a
local reproduction you did not obtain.
