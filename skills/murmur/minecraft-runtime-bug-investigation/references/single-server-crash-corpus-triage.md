# Single-server crash-corpus triage

Use when the owner asks to "pull up all crash reports" for ONE server, or asks which reports already have fixes vs. which could become a new fix.

Scope first, then read. An unpinned "all crashes" request on a long-lived pack returns hundreds of files and floods context. Confirm the window ("last week", "since the last deploy") before enumerating. If the owner narrows the window mid-run, discard the wider enumeration rather than averaging both.

## Read strategy (context is the binding constraint)

A `/crash-reports` listing on a mature pack is 100+ entries and every full report is 90KB-900KB. Never pull whole reports to learn a signature. Two passes:

1. **Pass 1 — description only.** `read_server_file` with `line_contains: "Description"` and a small `max_lines`. This returns one line per file and costs almost nothing. It gives exact per-report timestamps and the vanilla description bucket: `Exception in server tick loop`, `Exception ticking world`, `Watching Server`, `Feature placement`, `Mod loading error has occurred`.
2. **Pass 2 — head of the interesting files only.** `read_server_file` with `max_lines: 30-45` and no filter returns the report header: `Time`, `Description`, the exception line, and the top causal frames. This is where the owning mod and mechanism live.

Batch pass 2 across independent files in one turn; they have no ordering dependency. The description bucket narrows which files need a pass 2, but a bucket is never a cause — `Watching Server` is a timeout symptom and `Exception in server tick loop` covers several unrelated mechanisms, so always read the stack.

`line_contains` is a substring filter, not a regex. `"Description"` matches the header line, but `"Suspected"` returns nothing from many reports — absence of a `Suspected Mods` line is itself an attribution gap to record, not a read failure.

## Group by mechanism, not by exception class or filename

The useful unit is "one defect with one owner, however many reports it produced." Convergent evidence is what makes a fix worth building:

- Same top frame + same owning mod across several reports = one confirmed family; the report count is the confidence signal.
- One mod appearing at two different call sites with two different exception types (e.g. a map-rehash overflow on the chunk-load path AND a 60s watchdog on the player-tick path) is usually ONE root cause, not two fixes. Look for the shared mutable structure both paths touch.
- Note competing injectors. A third mod mixing into the same class/path means the defective structure is reachable from more than one thread, which strengthens the thread-safety reading and widens the fix surface.

## Marry the triage to the live inventory

Cross-check the crash families against the currently loaded mod set, not the offline source tree. Three facts decide whether existing work covers the crashes:

1. Read the active companion/fix JAR names from the live `/mods` inventory (the 6.6.5b complaint-triage style record and the focus-mod list are good sources).
2. Compare crash timestamps against the deploy timestamp. A fix JAR present AND reports dated after its deploy means the fix does NOT cover those families — state that explicitly rather than assuming presence implies coverage.
3. Check whether a rolled-back candidate ever addressed the family. If the same family reproduces on both the pre- and post-change versions, the version bump was never the fix; the regression is in the feature, not the version.

## Fix-candidacy ranking

Rank families for a new fix artifact by: single owning JAR, exact line numbers in the stack, convergence of multiple crash signatures on one root cause, and whether the mod is an aging/lightly-maintained dependency. The strongest candidate is one where every report converges on the same few lines in the same class. Flag families that only reproduce intermittently or lack a full stack as needing a repro before code.

Record for each family: owning mod + exact JAR hash, exact class:line, the shared mutable state, which threads reach it, and the smallest safe repair route. Keep the "already have a fix" list and the "buildable as new fix" list as separate sections in the deliverable — the owner asked for that split explicitly.

## Evidence boundary

Read-only panel inspection. Nothing is built, deployed, or mutated by the triage. A panel download route can return HTTP 500 for individual JAR reads; capture sizes/hashes for what succeeded and mark the rest as not captured rather than guessing. No disposable runtime was run, so no family is accepted on report evidence alone.
