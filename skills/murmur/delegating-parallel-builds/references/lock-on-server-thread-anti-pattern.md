# Lock-on-server-thread anti-pattern (from an audit-loop fix)

When a wave routes previously-server-thread work onto an off-thread worker for latency reasons, **any monitor that off-thread code acquires must also be acquireable by the server thread without blocking on unbounded IO**. Otherwise the "off-thread win" for one command reintroduces server-thread stalls for another.

## The concrete session pattern (VonixGuardian v1.3.7 DD1 → EE1, 2026-07-03)

Round-6 fix `CC2` did the right thing: routed `/vg config set` (which does `ConfigLoader.save(...)` — unbounded disk IO on slow / NFS storage) onto a shared `WORKER` executor.

Round-7 audit flagged a race: two concurrent `/vg config set` calls on the WORKER could interleave read-old / build-new / persist, clobbering each other's `gate` / `config` / `perWorldStore` / `rollbackEngine` mutations.

Round-7 fix `DD1` added a shared monitor:

```java
public static final Object CONFIG_MUTATION_LOCK = new Object();

public ReloadResult reloadConfig(Path path) {
    synchronized (CONFIG_MUTATION_LOCK) {
        return doReloadConfig(path);  // ← critical section
    }
}
```

And updated the 8 loader cells' `/vg config set` critical section to acquire the same lock before its read-build-persist-reload sequence.

**Round-8 audit caught what DD1 introduced:** `/vg reload` still called `reloadConfig(...)` **on the server thread**. Because `reloadConfig` now enters `CONFIG_MUTATION_LOCK`, a concurrent WORKER-thread `/vg config set` holding the lock **stalls the server tick** until `ConfigLoader.save` returns. The exact bug CC2 was chartered to close — reintroduced by DD1's own lock.

Round-8 fix `EE1` hoisted `/vg reload` off the server thread onto the same WORKER pool, mirroring CC2's pattern:

```java
public static int run(CommandContext<CommandSourceStack> ctx, Guardian g) {
    CommandSourceStack src = ctx.getSource();
    final MinecraftServer server = src.getServer();
    send(src, ChatRenderer.muted(g.theme(),
            "[VonixGuardian] Reloading configuration..."));
    WORKER.submit(() -> {
        try {
            Guardian.ReloadResult r = g.reloadConfig(g.configPath());
            if (server == null) return;
            server.execute(() -> {
                // chat rendering hop back — touches Level state, must be main-thread
                send(src, ChatRenderer.primary(g.theme(), /* ... */));
            });
        } catch (Throwable t) {
            LOG.warn(MARKER, "/vg reload failed off-thread", t);
            if (server != null) {
                server.execute(() -> send(src, ChatRenderer.error(/* ... */)));
            }
        }
    });
    return 1;
}
```

Round-9 audit: 0 P0 / 0 P1 / 0 P2. Shipped.

## The general rule

Whenever you add a shared monitor / lock to serialize state mutation between an off-thread worker and any other entry point, **audit every entry point that acquires that lock**. If any of them still runs on the tick / event-loop / UI thread, either:

1. **Move that entry point off-thread too** (the EE1 fix — canonical when the caller is already async-friendly like a chat command).
2. **Downgrade the lock to a `tryLock` with a fast-fail** (return early with "config busy, try again in a moment") — appropriate when the caller MUST stay on the tick thread for correctness (e.g. a synchronous world-boot callback).
3. **Restructure so the tick-thread path takes a snapshot without acquiring the lock** — appropriate when the tick path is a reader and the write path takes the lock.

**Do NOT** rely on "well, config-set is rare, the lock will usually be free." Adversarial audits will catch the rare-blocking case. Slow-disk operators (NFS, encrypted filesystems, competing filesystem lock from another mod) will hit it in production.

## Sibling pattern: `xxxUnlocked` variant for callers already holding the lock

When the critical section of the write-path calls back into a method that also acquires the same lock (`/vg config set` calls `reloadConfig` after persist), reentrant monitors save you from deadlock — but the intent gets muddied. Add an explicit `Unlocked` variant with an assertion:

```java
public ReloadResult reloadConfigUnlocked(Path path) {
    assert Thread.holdsLock(CONFIG_MUTATION_LOCK)
            : "reloadConfigUnlocked called without CONFIG_MUTATION_LOCK";
    return doReloadConfig(path);
}
```

Cells call `reloadConfigUnlocked` from within their `synchronized (CONFIG_MUTATION_LOCK) { ... }` block. External callers use `reloadConfig`. The `assert` fires under `-ea` test runs; prod runs without `-ea` and the reentrant monitor Just Works. If the assertion is ever needed as prod protection, escalate to `throw new IllegalMonitorStateException(...)`.

## Anti-pattern: public API added "for symmetry" that nobody calls

DD1 added a `public static void withConfigMutationLock(Runnable r)` convenience wrapper. It landed cleanly, docs looked good — and no cell used it. Every cell chose an explicit `synchronized (Guardian.CONFIG_MUTATION_LOCK) { ... }` block because they needed to short-circuit on validation failure with a chat error, which a `Runnable` can't express cleanly.

Round-8 audit called it out as P3 dead API. EE1 removed it before the API surface locked for v1.4.0.

**Rule:** every new public API added in a wave must have at least one concrete caller in the same wave. If no caller emerges, either the API is speculative (drop it) or the abstraction is wrong for the actual callers (redesign before shipping).

The pattern to catch this: after the wave lands, `grep -r <NewApiName>` — if only the definition and its own javadoc reference show up, the API is dead. Remove it now, add it back when a real caller exists.

## Trajectory when this class of defect appears

- Round-N fix does the right thing structurally (off-thread hop, add monitor, cache result)
- Round-N+1 audit catches the sibling entry point that still runs the old way
- Round-N+1 fix mirrors the pattern (off-thread hop the sibling too)
- Round-N+2 audit clean

This is a NORMAL trajectory for lock/thread-safety fixes. Do not treat the N+1 finding as "regression" (implying carelessness). Treat it as "the fix's mirror image that only surfaces under adversarial audit." The right response is the mirror-image fix, not blame.

## Related

- Main `SKILL.md`'s "recurring defect classes the reviewer MUST specifically hunt for" section already documents:
  1. Config-record widening without reload-path plumbing
  2. Coverage illusion — dispatched files that never activate
- This reference adds a THIRD recurring class:
  3. **Server-thread lock reintroduction after an off-thread hop** — every `synchronized` added to serialize worker-thread writes must be audited against every reader/writer entry point. Callers still on the server thread block on unbounded IO the fix moved off-thread.

Add this to the reviewer's hunt-checklist when the wave under review contains:
- New `synchronized` blocks / `ReentrantLock` acquisitions
- New `Executor.submit(...)` / `CompletableFuture.runAsync(...)` calls that touch shared mutable state
- New shared static monitors

Reviewer prompt line: "Grep for every entry point that acquires the new lock. Is any of them on the server thread / event loop / UI thread? If yes, that's a tick-freeze regression."
