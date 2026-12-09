# Pre-wiring the shared type surface before parallel dispatch

## The pattern

When a parallel wave will have N workers that all need to interact with the
same interface / hook chain / registry / SPI, DO NOT let each worker
introduce that surface independently. Two workers each writing
`public interface EventHook` from scratch will produce two different
signatures, and integration merge cannot reconcile them without ripping up
one worker's implementation.

Instead: **land the shared surface on `main` (or on the integration branch)
in ONE commit BEFORE dispatching the wave**. Each worker then depends on
the surface, not on inventing it.

## When it applies

Trigger conditions (any one is enough):

1. The task list includes ≥2 items whose descriptions include phrases like
   "add a hook for X", "register a Y filter", "emit an event when Z", "add
   a new permission-node child", "publish a public API for W". These all
   share a common bus/registry/enum/interface that must be identical
   across implementations.
2. The wave is CoreProtect-parity / feature-parity / SPI-parity work where
   the shape of the SPI is knowable in advance from the reference
   implementation.
3. The subagent descriptions include the phrase "coordinate with worker N"
   or "make sure your signature matches" — that's the smell. If workers
   have to coordinate, the surface should have been pre-wired.

## The recipe

1. **List the shared surfaces**. For a CoreProtect-parity wave that's
   typically: an event/hook interface + a registry + a permission-node
   enum + a config-shape record. For VG W3, it was:
   - `core/event/EventHook.java` (base tri-state SPI: ALLOW/DENY/PASS)
   - `core/event/PreLogEvent.java` (concrete event type + fields)
   - `core/permission/PermissionNode.java` (enum of child nodes)
   - `core/event/EventGate` (broadened to run the hook chain)

2. **Design each shared type in ONE main-thread session before dispatch**.
   Write the interface, add Javadoc, add ONE tri-state enum, add the
   default result contract. Compile-check on `core`. Commit as
   `chore(core): pre-wire event-hook + permission-node surface for W3`.
   Push to `main` (or to the integration branch's base).

3. **In each subagent's context, INCLUDE the shared surface's file paths
   and the exact contract**. Do not just say "use the EventHook interface";
   say:
   ```
   Use core/event/EventHook (already on main as of commit <SHA>).
   The interface is:
     Result onEvent(PreLogEvent event);
     enum Result { ALLOW, DENY, PASS; }
   Your implementation returns PASS by default. Register via
   EventGate.registerHook(this) in the boot() method of your feature's
   scheduler.
   ```
   The subagent then codes against the surface, not against its imagination
   of what the surface should be.

4. **Do NOT let subagents modify the shared file**. If a subagent's
   implementation reveals the surface is inadequate (e.g. it needs a new
   method), they should STOP and flag it in their summary, not extend
   the interface themselves. Parent-thread resolves the surface, then
   re-dispatches. In practice this rarely happens if the surface was
   designed properly during step 2.

## Worked example: VonixGuardian W3 wave (2026-07-01)

**Pre-wire commit** (main, 07:20 UTC):
- Added `EventHook` tri-state SPI.
- Added `PreLogEvent` with actor / action / world / pos / material fields.
- Extended `EventGate.registerHook(hook)` / `.fireHooks(event)`.
- Added `PermissionNode` enum with 12 child-node names.
- Added `EventHook.Result` javadoc contract.
- 4 files, 220 lines, 1 commit.

**7 subagents dispatched** (07:25 UTC, all against the pre-wired surface):
- B4 autopurge — implements `EventHook` for pre-purge veto
- B6 blacklist — implements `EventHook` for pre-log blacklist rejection
- B7 permission-nodes — reads `PermissionNode` enum to check op-level fallback
- B10 optimize — no hook, but reads `PermissionNode.OPTIMIZE`
- B11 pre-log-event — implements `EventHook`, exposes public registration
- B12+B13 public-API — exposes `EventHook` and `PermissionNode` as public API
- B15 sign-v24 — no hook, unrelated

**Result**: 7 workers all landed clean. No signature drift. B11's public API
and B12+B13's public API described the SAME `EventHook` interface because
there was only one to describe. Zero conflicts on `EventHook.java` because
no worker touched it.

## The anti-pattern (what happens if you skip this)

Two workers independently add:

Worker A:
```java
public interface EventHook {
    boolean onEvent(String eventType, Object context);
}
```

Worker B:
```java
public interface EventHook<E extends Event> {
    Result handle(E event);
    enum Result { ALLOW, DENY }
}
```

At integration merge you have:
- Two different `EventHook.java` files (only one wins the merge)
- Worker A's autopurge veto uses `boolean` return (no PASS state — broken)
- Worker B's blacklist uses generic + Result enum (correct)
- The loser's implementation has to be rewritten from scratch

Cost: 30-90 minutes of rework per collision, plus the risk of subtly
breaking the loser's logic during the rewrite.

## When NOT to pre-wire

- If the shared surface is trivial (a single-arg utility method, a POJO
  with 2 fields) and each worker touches only ~5 lines of it, just accept
  the merge conflict and hand-resolve. Pre-wire has overhead.
- If the wave is small (2-3 workers) AND the surface is small (<30 LOC of
  interface + enum), consider deferring pre-wire and just letting the FIRST
  merged branch define the shape. The 2nd and 3rd land against that shape.
  Only viable if you can control merge order.
- If the shape is genuinely unknown — you're relying on the workers to
  discover the right surface via implementation. Then it's discovery work,
  not a build wave. Do it single-threaded, land it, THEN dispatch parallel
  workers against the discovered surface.

## Verification

After the pre-wire commit and before dispatch:

1. `./gradlew :core:build` — the surface compiles alone with default
   implementations / no-op impls. It should be self-contained.
2. `git log --oneline -5` — the pre-wire commit is at HEAD of main.
3. Each subagent's dispatch context includes the commit SHA of the pre-wire
   commit so they can `git fetch && git log <SHA>` if they need to verify
   the surface exists.
