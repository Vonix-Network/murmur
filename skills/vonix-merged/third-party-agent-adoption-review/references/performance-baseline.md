# Measured performance baseline against a reference implementation

Companion to the performance-baseline step in SKILL.md. Use when an owner names an external
project as a performance baseline ("make ours as good as") and expects RAM, CPU and latency
work rather than a feature comparison.

## Order of operations

The order is the whole value of the exercise. Reading the reference first anchors you on its
architecture and every number afterwards gets fitted to that story.

1. Measure the target's current cost.
2. Read the reference's mechanism, with file:line.
3. Compute the delta.
4. Rank by benefit ÷ effort and publish the not-worth-copying list.
5. Implement only the top few, each with before/after numbers.

## Harness

Single-pass, foreground-safe, median + p95:

```python
import subprocess, time, statistics

def bench(cmd, n=50):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ts.append((time.perf_counter() - t0) * 1e9)
    ts.sort()
    return statistics.median(ts), ts[int(len(ts) * 0.95)]

for cmd in (["/usr/bin/ls", "-la", "/tmp"], ["/usr/bin/cat", "/etc/hostname"]):
    med, p95 = bench(cmd)
    print(f"{' '.join(cmd[:1]):20s} median {med/1e6:7.3f} ms  p95 {p95/1e6:7.3f} ms")
```

Rules that keep the run honest:

- **Cap the iteration count.** A few hundred `subprocess.run` calls with a recursive target can
  exceed a foreground timeout and return nothing at all. 50 per command is enough for a median
  on a quiet host.
- **State the host and the load.** A median taken while a release build is running is not the
  median. Quiesce other lanes or say the box was busy.
- **Report units per operation, not a total.** `6.860 ms per spawn` is actionable;
  "200 spawns took 1.4 s" is not.

## The recurring costs worth measuring in an agent harness

| Cost | How | Why it matters |
|---|---|---|
| Process spawn | `bench(["/usr/bin/ls", ...])` | Paid by every tool call that shells out instead of running in-process |
| Binary size | `stat -c %s <bin>` | Download, cold-start page-in, container image |
| Startup | `bench([<bin>, "--version"], n=10)` | CLI responsiveness; the floor under every invocation |
| Transcript load | time a 60+ message session fetch | Grows with session length, hits the UI first paint |
| Handler latency | curl a live route with `-w '%{time_total}'` | What the operator actually feels |

A worked set from a real review: `ls` 6.860 ms, `cat` 0.860 ms, `date` 0.909 ms per
fork+exec; a 71.8 MB binary starting in 2.6 ms. That pairing is the finding — startup is
cheap, so the binary's size is a distribution problem rather than a latency one, while tool
spawn cost dominates per-call overhead.

## Reading the reference

- The crate/module doc header states intent; the implementation states the mechanism. Quote
  both, cite `path:line`.
- Size the alternative honestly. A reference that solved a problem with a 330k-line embedded
  POSIX shell is evidence the problem is expensive, not a template to port. Put it in the
  not-worth-copying list with its line count so no future lane re-opens it.
- Distinguish the technique from the product. In-process builtins, a single parallel directory
  walker serving glob+grep+find, an injectable filesystem facade, and a no-FFI diff are
  transferable techniques. A bespoke word-completion engine is usually not.
- **Workflow features often outrank microbenchmarks for adoption.** Compaction fallback
  chains (provider-native → image archival → structured handoff → bulk elision with no model
  call → summarisation), branchable session trees, and description-matched skill playbooks
  are what users cite as the reason a tool feels good. A baseline report that ignores them
  answers a narrower question than the owner asked.

## Verifying negative claims

Architectural negatives ("no subprocess", "no FFI", "no allocation per frame") need
qualified greps, not token counts:

```bash
grep -rn 'std::process::Command\|process::Command::new' <src>/ | wc -l   # real spawns
grep -rn 'clap::Command' <src>/ | wc -l                                  # arg-parser builders
```

Exclude test/conformance files, then report the measured form and the exclusions. If an
earlier statement in the same report was too strong, restate it rather than appending a
correction — two contradictory claims in one document get quoted unequally by whoever reads
the summary next.

## Lane isolation

The baseline lane rebuilds parts of the product, so it needs its own tree:

```bash
git worktree add -b <topic>-baseline ../<repo>-<topic>-baseline <current-head>
```

Reason: a concurrent `cargo build` in a shared tree embeds the other lane's uncommitted
assets, so the binary hash no longer corresponds to the committed source, and two writers
sharing `target/` produce contending runs that look like hangs. Never deploy from this
branch; it exists to merge later.

## Report shape

Per finding: what the reference does (file:line) · what the target does now · measured delta ·
effort S/M/L · risk. Then a separate explicit **not worth copying** section. Then, for each
implemented item, before/after numbers from the harness in this file — not estimates.
