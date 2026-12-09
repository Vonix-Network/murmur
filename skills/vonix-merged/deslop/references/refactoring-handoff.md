### Refactoring handoff

**You own the contract. The structure changes. The behavior does not.** Each step opens with the
outcome that must hold before the next step starts. This is the focused-to-medium structural change
that `deslop` rule 16 and `no-comments` step 3 hand off; it is not a place to add behavior. Distinct
from a feature, which adds behavior, and a bug fix, which corrects it. If the cleanup reveals a
missing feature or a real bug, split it out and ship the structural change first against the pinned
contract. A redesign is allowed, but name it and treat it as a feature.

This reference is self-contained. It names no sibling skill that may not be installed; where pstack
would call one, the step states the judgment to make directly.

1. **Pinned.** A test, snapshot, or equivalence harness captures the current behavior, is committed
   as a file later steps never edit, and runs green before any structure moves. Record that commit
   as the start commit. Trace the affected subsystem to learn the contract. Reuse existing tests as
   the pin when they exercise that contract and would fail if it broke: name them, and record the
   commit that holds them. Otherwise write a characterization test, snapshot, or equivalence harness
   that captures current behavior. If the area has no coverage, write the pin before touching
   structure. Type check and lint are not a pin.
2. **Shaped.** Name the structure the code is missing in one sentence, and make the reshape delete
   branches or invalid states rather than add indirection. If the sentence needs "and also", the
   scope is too wide: split it.
3. **Targeted.** Write down the module layout, types, and call graph the code should have if built
   today. If the target crosses two or more source files and admits several plausible shapes,
   compare those shapes in a table and pick one before the move; record why the others lost.
4. **Subtracted.** Dead code, one-caller wrappers, redundant validators, and orphan references are
   gone, with the pin still green, before the new shape arrives. Ship the simplest adequate design
   that reaches the target shape. A speculative cleanup that "might help" gets reverted.
5. **Moved.** The new shape lands in small steps, each keeping the pin green, with every caller
   migrated and the old API gone. For API reshapes, migrate every caller and delete the old API in
   the same wave. No compatibility shims, no parallel old-and-new paths.
   - Spot-check every rename against the actual files. Renames silently miss usages in strings,
     prose, and back-references.
   - Off the lightweight route, delegate the mechanical edits to a subagent with a specific scope:
     the file paths, the names being moved, and the behavior to hold.
6. **Proven.** The real artifact behaves as the pin says, not "it compiles", and the start commit's
   tests pass unedited against the new structure. No failure is allowed here: a failing earlier test
   means the behavior changed, so revert the move or route the change to a feature. For larger
   reshapes, run an equivalence check: a script that diffs old-vs-new outputs, a recorded baseline
   replayed against the new code, or a smoke run on the matching surface. Then give the pin to an
   independent read-only reviewer (`read-only-code-review`).
7. **Worth it.** The diff lowers reader load somewhere, or it is reverted. A reshape that only
   relocates the same complexity has not paid for itself.
8. **Landed.** The change sits in small ordered commits: a subtraction commit, then the reshape,
   then any follow-on cleanup, each green on its own. Each unit ends in a check that runs before the
   next unit starts, and the order reads as an argument a reviewer can replay. Then open the PR
   through `github-pr-workflow`.

**Reply:** the structure that changed, the pin you held it against, the equivalence proof, the
reader-load delta, what shipped and what got reverted. No new behavior.
