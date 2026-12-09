# Brief shape: what the parent owns and what the worker owns

Companion to the enumeration rules in SKILL.md. That discussion covers *what work to
ask for*. This one covers *how much of the answer to prescribe*, which is easier to
get wrong because it feels like being specific rather than being prescriptive.

## The failure

A brief that specifies the sequence of work, the exact wording of the output, and the
filenames of the deliverable has already made every design decision. What returns is
the brief executed, not the problem solved — and the parent learns nothing it did not
already know. Owner phrasing: **"use it as consideration"**, not as a work order.

Symptom in the report: the worker's output matches the parent's mock line for line, and
its "where I disagree" section is empty. Compliance, not judgement.

The opposite signal is decisive. A worker given only the defect and the invariant
(`a rollback must not fail; a partial application with an unexplained counter is a bug`)
returned a recovery semantic — close the batch, mark it finished, do not replay the
world — that the parent had not specified and would not have thought of. That outcome
is only reachable when the brief stops short of the design.

## Partition

| Parent owns | Worker owns |
|---|---|
| The bar, as failure modes ("a stranger is not lied to, loses no work, is not exposed") | The order work is done in |
| Hard constraints: licence, gates stay honest, what must not regress, repo scope, "parent deploys, not you" | New command / file / API names for capabilities the parent only diagnosed |
| The evidence contract: what must be proven and reported | The exact output wording, glyphs, line breaks, sentence shape |
| Permission to delete and to disagree | The report's internal structure |
| Which files are shared and therefore off-limits | Which files inside its own scope to touch, split, or merge |

**Naming is design.** "There is no command that accepts a batch id" is a diagnosis and
the parent's to state. `/vg batch show|close` is a design and the worker's to invent.
Handing over the command name collapses the two.

**A parent-authored UI mock is a ceiling.** Describing "outcome first, then the filter
echo, then only non-zero counts" communicates the *property* the output must satisfy.
Attaching a rendered ideal with exact punctuation transfers the implementation and caps
the result at the parent's imagination.

## How to state a defect without designing its fix

Split every finding into three parts and hand over only the first two:

1. **Symptom the operator sees.** `skipped=309` with 962 rows scanned and no way to
   tell which of five reasons produced the number.
2. **The invariant it violates.** Every scanned row must be accounted for in exactly
   one bucket, and each bucket must be named.
3. *(withheld)* The new result type, its field names, and the rendering.

Part 3 is where the worker earns its place. Withholding it is not vagueness — parts 1
and 2 are precise enough to test against and leave the mechanism open.

## Evidence to include so the brief stays concrete

The bar and the invariant stay abstract; the *numbers* must not. Paste the measured
contradiction — `309+468=777` against `scanned=962`, so 185 rows are unaccounted — and
the arithmetic demonstrates the defect without telling anyone what to build.

## Recovery when you realise you have over-specified

1. Check whether the worker has committed source. If it has, let it land; a mid-refactor
   interruption loses coherent work and the replacement restarts discovery.
2. If nothing is committed, stop it and re-issue a shorter brief. Cost is one turn.
3. Never append a correction to an over-specified brief. Two documents in circulation
   means a worker reading the first builds against the superseded design.
4. Report the over-specification to the owner rather than quietly re-briefing, because it
   changes what the previous run's green result was actually evidence of.
