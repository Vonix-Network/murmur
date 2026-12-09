# Probing a route before the plan names it

Use when the owner says a model, CLI or agent can carry out part of the work —
"you can run X through Y" — and the plan is about to cite it. "It is available"
and "it can do the job" are separate claims with separate proofs.

## Three gates, in this order

| Gate | Question | Command shape |
|---|---|---|
| 1. Catalog | Is the exact selector present? | `agy models` / `provider models list` |
| 2. Text | Does it answer at the pinned selector? | one bounded sentinel prompt |
| 3. **Effect** | Can it *do the work unattended*? | the actual mutation, in a scratch dir |

Gate 3 is the one that decides whether the route is usable, and the one people
skip. A model that answers text perfectly may still be unable to write a file
without an interactive approval, which makes it useless for a build lane.

```bash
# exact-selector smoke probe: a sentinel proves you reached the model you named
agy -p "Reply with exactly: ORBIT-SENTINEL-7741" --model <exact-selector>

# effect probe: can it mutate a file with NO permission-bypass flag?
cd /tmp/probe && printf '<div style="width:100px">x</div>' > probe.html
agy -p "Edit probe.html: change width 100px to 250px. Reply DONE when written." \
    --model <exact-selector>
# then read the file back; a prose "DONE" is not the artifact
```

Read the artifact, never the claim. Only the file content proves the write.

## Before promising a route, size the surface it has to change

"Overhaul the UI" is not a task until the surface is counted. Count files and
lines, and check whether they are embedded in the binary:

```bash
find . -maxdepth 1 \( -name '*.html' -o -name '*.js' -o -name '*.css' \) -exec cat {} + | wc -l
search_files pattern='include_str!' path=<crate>/src          # rebuild required after edit
```

Tens of thousands of lines across dozens of files is a decomposition, not one
prompt. A single-context rewrite of that size compiles and silently loses
behaviour nobody enumerated. Propose bounded passes — tokens and shell first,
then each major surface — each with its own before/after read-back.

## A verified route still needs a green baseline

The overhaul cannot be accepted against a suite that was already failing: its own
regressions become indistinguishable from the existing red. Run the suite **before
touching anything** and record it as the baseline:

```
pass=32  flaked=0  failed=6  total=38
```

Run it twice to separate flake from defect — identical results mean deterministic.
Then treat "restore the safety net" as its own tier ahead of the work, with
quarantine as an acceptable outcome **provided the quarantine is explicit and
listed**, never a silent skip.

## Ownership collision is a design question, not a scheduling one

When one party owns the design and another is asked to implement or replace it,
the shapes are:

| Route | When it is right |
|---|---|
| Implement the agreed spec | The spec is authored and frozen; the implementer builds against it |
| Author and implement | The design owner has handed the layer off explicitly |
| Independent candidate in a separate worktree | The layer is still in flight, or two designs should be compared at review |

Recommend the third while the design is still being written — it destroys no
one's work and both land at review. Once the spec is frozen, the first is usually
correct and the third becomes a needless fork with a review queue attached.

## Report the limits as part of the result

A remote verifier can confirm a commit exists and its message matches; it cannot
re-run your build or tests. Say which numbers are your reported evidence and
which were independently verified, rather than letting both read as verified.
