# Concurrency hazards

Audit any new lock, synchronized block, worker pool, event-loop hop, or shared static state across every entrypoint. Never hold a server/tick/UI-thread lock across unbounded disk, network, database, or panel I/O. Ensure shutdown, cancellation, backpressure, and error propagation are explicit.

Registration-dependent files require registry proof; off-thread fixes require caller/thread proof. Prefer assertions or structured evidence for thread assumptions rather than comments.

Detailed branch: `references/lock-on-server-thread-anti-pattern.md`, `references/worker-side-isolated-verification.md`, and `references/wave-integration-hazards.md`.

## Retry re-queue must not target the collection being drained

When adding failure isolation to a drain loop ("process each item; on failure, keep it for a later pass"), never re-add the failed item to the same queue the loop is currently draining.

```java
// HANG: the failed item is still due, so peek() returns it again immediately.
while (!queue.isEmpty() && queue.peek().dueAt() <= now) {
    item = queue.poll();
    try { process(item); }
    catch (RuntimeException e) { queue.add(item); }   // spin forever
}
```

If the item's trigger condition is already satisfied, re-adding it makes the loop condition true again on the very next iteration. On a server tick or event-loop thread this hangs the process rather than failing loudly — no exception, no timeout, just a thread pinned at full CPU. Collect deferred items in a local list and re-queue them **after** the loop, and bound the pass by the queue size sampled before draining so a concurrently-added item cannot extend it:

```java
List<Id> retry = new ArrayList<>();
int attempted = queue.size();
while (attempted-- > 0 && !queue.isEmpty() && queue.peek().dueAt() <= now) {
    item = queue.poll();
    try { process(item); }
    catch (RuntimeException e) { retry.add(item.id()); }
}
for (Id id : retry) { requeue(id); }
```

This also applies to the *element-shape* output of a helper: a check that shifts and re-adds an element to test it, a `shift`/`unshift` pair, or a re-entrant listener that pushes its own event back. Assume any `add` reachable from inside a drain loop is a hang until proven otherwise.

**Detect it when a bounded test never finishes.** A hung pass presents as a test run with no result files, not a failure. Do not keep waiting or re-run blindly: take a thread dump of the running worker (`jstack <pid>`, or look for `GradleWorkerMain`) and read the top frame. A thread state of `RUNNABLE` with a very large `cpu=` value on the test-worker thread — thousands of seconds against a suite that normally runs in under a second — is a spin, not slow work. The frame usually names the helper immediately.

**Prove termination in the test, not just correctness.** A drain loop's retry path needs an explicit bounded-termination assertion, or the suite hangs instead of failing and CI loses the signal:

```java
Future<Integer> f = pool.submit(() -> house.processDue(now));
int expired = f.get(10, TimeUnit.SECONDS);   // TimeoutException -> fail loudly
```

Run the pass on a worker and fail on `TimeoutException`. A hung thread inside the test JVM will otherwise consume the whole test budget and present as infrastructure flakiness.

**Bound a test double's failure window.** An injected failing dependency that throws *forever* is itself a hang risk and hides the defect it is meant to expose: the retry queue never drains, so the loop's termination is never exercised. Fail a fixed number of calls and then succeed, so the test proves both that failures are isolated and that the pass still returns.
