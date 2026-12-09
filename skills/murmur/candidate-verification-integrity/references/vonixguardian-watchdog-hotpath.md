# VonixGuardian watchdog hot-path verification

Use when a Forge/NeoForge crash report shows a `LivingDestroyBlockEvent` path ending in `FireCauserMemory` eviction or a server-thread watchdog timeout.

## Required evidence

1. Recover the prior VonixGuardian candidate and verifier findings before treating the crash excerpt as a new workstream.
2. Trace the loader event into core and identify every operation executed on the server thread.
3. Search the affected hot-path class for unbounded operations such as `entrySet().removeIf`, full-map iteration, blocking queue operations, synchronous database/file work, or unbounded executor submission.
4. Replace the unbounded operation with a bounded strategy that still enforces the configured functional limit. For cache eviction, a bounded FIFO/ring of insertion candidates can inspect at most a fixed number per pass; stale candidates must be identity-checked so overwritten keys are not removed incorrectly.
5. Add a focused regression test that drives over-cap insertion and asserts both bounded hard-eviction invocation behavior and the configured cache bound.
6. Run focused tests, the full core suite, every affected loader build, and packaging/parity checks before freezing a successor candidate pin.
7. Require a fresh independent verifier against the successor pin. Any source/test/docs change invalidates prior acceptance evidence.

## Anti-pattern

A comment saying an operation is amortized or “mirrors” another cache is not proof. `ConcurrentHashMap.entrySet().removeIf(...)` still scans the complete map in one call even if the caller invokes it only every N inserts; verify the operation itself is bounded.

## Scope boundary

This closes the server-thread eviction stall. It does not by itself prove deployment, runtime health, absence of other modpack causes, or release readiness. Those require their own gates and owner-authorized effects.
