---
name: test-driven-development
description: TDD: enforce RED-GREEN-REFACTOR, tests before code.
license: MIT
author: Hermes Agent (adapted from obra/superpowers)
version: 1.1.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/test-driven-development sha256:ba73b3be7ee76e33; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Test-Driven Development (TDD)

## Overview

Write the test first. Watch it fail. Write minimal code to pass.

**Core principle:** If you didn't watch the test fail, you don't know if it tests the right thing.

**Violating the letter of the rules is violating the spirit of the rules.**

## When to Use

**Always:**
- New features
- Bug fixes
- Refactoring
- Behavior changes

**Exceptions (ask the user first):**
- Throwaway prototypes
- Generated code
- Configuration files

Thinking "skip TDD just this once"? Stop. That's rationalization.

## The Iron Law

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
```

Write code before the test? Delete it. Start over.

**No exceptions:**
- Don't keep it as "reference"
- Don't "adapt" it while writing tests
- Don't look at it
- Delete means delete

Implement fresh from tests. Period.

### Commit the RED tests before you write the implementation

An uncommitted failing test and its implementation live in the same working tree, so the
natural undo — `git checkout <file>` to discard a wrong implementation — reverts **both**, and
the tests you just watched fail are gone. Rework then starts from a memory of the assertions
rather than the assertions themselves.

```bash
git add <test file> && git commit -q -m "RED: <behaviour under test>"
# now an implementation revert cannot touch the tests
git checkout <impl file>
```

This matters most when the implementation is a refactor of a file that also holds the tests
(a Rust module with an inline `#[cfg(test)] mod`), because there is no path filter that
separates them. Keep a `git stash` of an in-progress implementation if a single file is
unavoidable, and verify with `git status --short` that the test change survived before
resuming.

## Red-Green-Refactor Cycle

### RED — Write Failing Test

Write one minimal test showing what should happen.

**Before writing the assertion, confirm the symbol exists.** A test written against an
imagined API fails with a *compile* error, not a behavioural one — and a compile error is
indistinguishable from "the feature is missing" if you are skimming, so it can look like a
valid RED. Worse, it encodes a design that does not exist: the fix then makes the invented
name real instead of fixing the actual defect.

```bash
# Confirm every symbol the test calls is real, in the tree you are editing.
grep -rn 'fn <symbol>' src/ --include=*.rs
```

A name you half-remember from another project or another stack is not evidence. If the grep
returns nothing, the symbol does not exist: either you are testing the wrong layer, or you
have not yet found the code that actually produces the behaviour. Read the real module before
writing the test.

This bites hardest when the defect is described second-hand (a bug report, a review note, a
user complaint): the described symptom invites you to name a plausible function that handles
it, and that function may be one you just invented. Verify the mechanism exists — grep the
call site, read the function — then write the test against what is actually there.

**Good test:**
```python
def test_retries_failed_operations_3_times():
    attempts = 0
    def operation():
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise Exception('fail')
        return 'success'

    result = retry_operation(operation)

    assert result == 'success'
    assert attempts == 3
```
Clear name, tests real behavior, one thing.

**Bad test:**
```python
def test_retry_works():
    mock = MagicMock()
    mock.side_effect = [Exception(), Exception(), 'success']
    result = retry_operation(mock)
    assert result == 'success'  # What about retry count? Timing?
```
Vague name, tests mock not real code.

**Requirements:**
- One behavior per test
- Clear descriptive name ("and" in name? Split it)
- Real code, not mocks (unless truly unavoidable)
- Name describes behavior, not implementation

### Verify RED — Watch It Fail

**MANDATORY. Never skip.**

```bash
# Use terminal tool to run the specific test
pytest tests/test_feature.py::test_specific_behavior -v
```

Confirm:
- Test fails (not errors from typos)
- Failure message is expected
- Fails because the feature is missing

**Test passes immediately?** You're testing existing behavior. Fix the test.

**Test errors?** Fix the error, re-run until it fails correctly.

**Test fails with your own fixture visible in the output? Read the fixture, not the code.**

An invariant test ("this pair is balanced", "these sums agree", "no span is left open") can be
failing because the INPUT already violates the invariant, making the assertion unsatisfiable by
any implementation. The tell is that the failure message quotes your fixture's own tail —
`part 0 has an unbalanced __ : "...aaaa__bbbbbb"` — and you are about to "fix" a checker that is
already correct.

```python
# WRONG — the input has an opener and no closer, so nothing can balance it
marker = "__"
bad = pad + marker + body            # one opener, zero closers

# RIGHT — a span that STRADDLES the boundary under test
bad = pad + marker + body + marker   # opens before the cut, closes after it
```

Before changing code to satisfy a failing invariant test, assert the fixture is a valid input:
count the markers. A fixture with an odd marker count, an unclosed pair, or a mismatched pair
tests nothing about the boundary you meant to probe. This is the same class of error as the
invented symbol — you are testing an imagined input instead of a real one — and it reads
identically in the failure output.

**When the expectation is a computed literal, verify it with a tool — do not do the arithmetic
in your head.** Byte-layout, hashing, encoding, and base-conversion assertions carry constants
you cannot eyeball. A wrong constant makes a correct implementation fail, and the failure reads
exactly like a real defect, so the next move is to "fix" code that was already right.

```bash
# Derive the expected value from the tool that owns the rule, then paste it in.
python3 -c "print(hex(25722), list((25722).to_bytes(2,'big')))"   # -> 0x647a [100, 122]
sha256sum expected.bin; base64 -w0 expected.bin
```

A worked example of the trap: an assertion written as `[0x64, 0x9a]` for `25722` failed against
a correct big-endian encoder emitting `[0x64, 0x7a]`. `25722` is `0x647A`; `0x9A` was invented.
The tell is the same as above — the failure message prints your own expected constant, so **read
the expected value before touching the implementation**, and recompute it rather than adjusting
the code toward a guess.

The mirror risk: do not "fix" the test by changing the constant to whatever the code emitted.
That converts a real RED into a rubber stamp. Recompute independently, then reconcile — if the
recomputed value and the code still disagree, the code is wrong.

### GREEN — Minimal Code

Write the simplest code to pass the test. Nothing more.

**Good:**
```python
def add(a, b):
    return a + b  # Nothing extra
```

**Bad:**
```python
def add(a, b):
    result = a + b
    logging.info(f"Adding {a} + {b} = {result}")  # Extra!
    return result
```

Don't add features, refactor other code, or "improve" beyond the test.

**Cheating is OK in GREEN:**
- Hardcode return values
- Copy-paste
- Duplicate code
- Skip edge cases

We'll fix it in REFACTOR.

### Verify GREEN — Watch It Pass

**MANDATORY.**

```bash
# Run the specific test
pytest tests/test_feature.py::test_specific_behavior -v

# Then run ALL tests to check for regressions
pytest tests/ -q
```

Confirm:
- Test passes
- Other tests still pass
- Output pristine (no errors, warnings)

**Test fails?** Fix the code, not the test.

**Other tests fail?** Fix regressions now.

### REFACTOR — Clean Up

After green only:
- Remove duplication
- Improve names
- Extract helpers
- Simplify expressions

Keep tests green throughout. Don't add behavior.

**If tests fail during refactor:** Undo immediately. Take smaller steps.

### Never add a call to a function you have not confirmed exists

The mirror of the RED rule. When the fix is "wire the existing guard into the pipeline", the
tempting move is to write the call and let the compiler tell you. It compiles or it does not,
but either way you have guessed at the interface instead of reading it — and if a plausibly
named method *does* exist with a different signature or different semantics, the call compiles
and silently does nothing useful. That is worse than a compile error.

Before writing a production call:

```bash
grep -n 'fn <candidate_name>' src/ --include=*.rs
```

No hit means the wiring path does not exist yet. Then the honest options are only two: build
the missing piece as its own tested unit, or report the guard as still-unwired. **Do not stub
the method to satisfy your own call** — a stub makes the test suite green and the behaviour
unchanged, which is precisely the failure the test was meant to prevent.

Record what you did NOT wire. "The detector exists and is tested but is never called from the
turn" is a real, reportable state; dressing it up as fixed is not.

### Repeat

Next failing test for next behavior. One cycle at a time.

## Proving a test you wrote AFTER the fix

Sometimes you inherit the implementation first — a bug already fixed in a working tree, a
patch handed over, or a cycle where the defect only became clear while writing code. The
Iron Law still applies, but the way you satisfy it is to **force the old behaviour back and
watch the test fail**, then remove the force.

A test that passes on arrival, on code you already wrote, proves nothing: it may be
asserting a tautology, exercising the new helper rather than the reported behaviour, or
observing a state the fix creates by construction.

```rust
// 1. Neutralise the fix at the narrowest point — not by reverting the file.
//    Here: make the deadline check never fire, i.e. exactly the old behaviour.
pub fn is_due(&self, _now: Instant) -> bool { false }

// 2. Run ONLY the new tests. Every one must fail for the expected reason.
cargo test -p <crate> <new_module_prefix>

// 3. Restore the real implementation and re-run; all must pass.
```

Rules that make this honest:

- **Force the mechanism, not the assertion.** Neutralise the thing the bug report describes
  (no deadline, no guard, no clamp) so the failure message names the behaviour, not a
  compile error. A test that errors because the symbol vanished never ran.
- **Save the good file before forcing it.** `cp impl.rs /tmp/impl-good.rs` first; a failed
  restore silently leaves the forced version in the tree and ships it.
- **All new tests must fail together.** If one passes under the forced-old behaviour, it is
  not testing the fix — split or rewrite it before trusting the rest.
- **Record the red/green result in the commit body.** "Verified RED at X, GREEN at Y" is the
  evidence a reviewer or verifier cannot reconstruct from a green suite.

### Your own tests are the cheapest reviewer of your own implementation

Expect the first version of the fix to be wrong in a way the tests catch. Two shapes recur
when the fix is a new timeout or deadline:

- **Arming the deadline in only one branch.** If the initiator path returns early (an
  `if !started { ...; return None }` guard), the first frame leaves the deadline unset and
  the item is stranded forever — the original bug, in miniature. Arm at every site that can
  start the state, including the entry point.
- **Reading the clock inside the unit under test.** A `now()` call buried in the production
  path makes the behaviour untestable against synthetic time, which forces you to test a
  reimplementation of the logic instead of the logic. Thread `now` in as a parameter; it is
  also what the surrounding module probably already claims to do.

When the fix changes a documented behaviour on purpose, **existing tests that assert the old
policy will fail, and that is correct** — rewrite them to the new policy with the reasoning
in a comment, and say so in the commit. Do not silently delete an assertion that encoded a
deliberate earlier decision; a future reader needs to know the choice changed and why.

### Async cancellation and EOF lifecycle tests

For asynchronous cancellation, start the spawned future and wait for an explicit readiness signal before placing it under test; then observe an abort-side `Drop`/`Notify` signal with a bounded timeout. Aborting a task that has never been polled can leave a cancellation test falsely green because its cleanup guard was never constructed.

For EOF-drain behavior, enqueue at least two completions, close the sender, run the real drain path, and assert both emitted protocol results and an empty in-flight state. Test the boundary behavior through the handler/loop seam, not only through a helper's return value, because the defect is usually an early return that hides pending work.

Name lifecycle tests after the externally visible behavior (`session_cancel_aborts_the_in_flight_prompt_and_reports_cancelled`, `stdin_eof_drains_all_pending_prompt_completions`) and verify them with the narrow target first, then the complete crate target.

## Avoid Horizontal Slices

Do **not** write all tests first and then all implementation. That is horizontal slicing: RED becomes "write a pile of imagined tests" and GREEN becomes "make the pile pass." It produces brittle tests because the tests are designed before the implementation has taught you what behavior and interface actually matter.

Use vertical tracer bullets instead:

```text
WRONG:
  RED:   test1, test2, test3, test4
  GREEN: impl1, impl2, impl3, impl4

RIGHT:
  RED→GREEN: test1→impl1
  RED→GREEN: test2→impl2
  RED→GREEN: test3→impl3
```

A tracer bullet is one end-to-end behavior slice. It proves the path works, teaches you about the interface, and keeps each next test grounded in what you just learned.

## Why Order Matters

**"I'll write tests after to verify it works"**

Tests written after code pass immediately. Passing immediately proves nothing:
- Might test the wrong thing
- Might test implementation, not behavior
- Might miss edge cases you forgot
- You never saw it catch the bug

Test-first forces you to see the test fail, proving it actually tests something.

**"I already manually tested all the edge cases"**

Manual testing is ad-hoc. You think you tested everything but:
- No record of what you tested
- Can't re-run when code changes
- Easy to forget cases under pressure
- "It worked when I tried it" ≠ comprehensive

Automated tests are systematic. They run the same way every time.

**"Deleting X hours of work is wasteful"**

Sunk cost fallacy. The time is already gone. Your choice now:
- Delete and rewrite with TDD (high confidence)
- Keep it and add tests after (low confidence, likely bugs)

The "waste" is keeping code you can't trust.

**"TDD is dogmatic, being pragmatic means adapting"**

TDD IS pragmatic:
- Finds bugs before commit (faster than debugging after)
- Prevents regressions (tests catch breaks immediately)
- Documents behavior (tests show how to use code)
- Enables refactoring (change freely, tests catch breaks)

"Pragmatic" shortcuts = debugging in production = slower.

**"Tests after achieve the same goals — it's spirit not ritual"**

No. Tests-after answer "What does this do?" Tests-first answer "What should this do?"

Tests-after are biased by your implementation. You test what you built, not what's required. Tests-first force edge case discovery before implementing.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Too simple to test" | Simple code breaks. Test takes 30 seconds. |
| "I'll test after" | Tests passing immediately prove nothing. |
| "Tests after achieve same goals" | Tests-after = "what does this do?" Tests-first = "what should this do?" |
| "Already manually tested" | Ad-hoc ≠ systematic. No record, can't re-run. |
| "Deleting X hours is wasteful" | Sunk cost fallacy. Keeping unverified code is technical debt. |
| "Keep as reference, write tests first" | You'll adapt it. That's testing after. Delete means delete. |
| "Need to explore first" | Fine. Throw away exploration, start with TDD. |
| "Test hard = design unclear" | Listen to the test. Hard to test = hard to use. |
| "TDD will slow me down" | TDD faster than debugging. Pragmatic = test-first. |
| "Manual test faster" | Manual doesn't prove edge cases. You'll re-test every change. |
| "Existing code has no tests" | You're improving it. Add tests for the code you touch. |

## Red Flags — STOP and Start Over

If you catch yourself doing any of these, delete the code and restart with TDD:

- Code before test
- Test after implementation
- Test passes immediately on first run
- Can't explain why test failed
- Tests added "later"
- Rationalizing "just this once"
- "I already manually tested it"
- "Tests after achieve the same purpose"
- "Keep as reference" or "adapt existing code"
- "Already spent X hours, deleting is wasteful"
- "TDD is dogmatic, I'm being pragmatic"
- "This is different because..."

**All of these mean: Delete code. Start over with TDD.**

## Verification Checklist

Before marking work complete:

- [ ] Every new function/method has a test
- [ ] Watched each test fail before implementing
- [ ] Each test failed for expected reason (feature missing, not typo)
- [ ] Wrote minimal code to pass each test
- [ ] All tests pass
- [ ] Output pristine (no errors, warnings)
- [ ] Tests use real code (mocks only if unavoidable)
- [ ] Edge cases and errors covered

Can't check all boxes? You skipped TDD. Start over.

## When Stuck

| Problem | Solution |
|---------|----------|
| Don't know how to test | Write the wished-for API. Write the assertion first. Ask the user. |
| Test too complicated | Design too complicated. Simplify the interface. |
| Must mock everything | Code too coupled. Use dependency injection. |
| Test setup huge | Extract helpers. Still complex? Simplify the design. |

## Hermes Agent Integration

### Running Tests

Use the `terminal` tool to run tests at each step:

```python
# RED — verify failure
terminal("pytest tests/test_feature.py::test_name -v")

# GREEN — verify pass
terminal("pytest tests/test_feature.py::test_name -v")

# Full suite — verify no regressions
terminal("pytest tests/ -q")
```

### With delegate_task

When dispatching subagents for implementation, enforce TDD in the goal:

```python
delegate_task(
    goal="Implement [feature] using strict TDD",
    context="""
    Follow test-driven-development skill:
    1. Write failing test FIRST
    2. Run test to verify it fails
    3. Write minimal code to pass
    4. Run test to verify it passes
    5. Refactor if needed
    6. Commit

    Project test command: pytest tests/ -q
    Project structure: [describe relevant files]
    """,
    toolsets=['terminal', 'file']
)
```

### With systematic-debugging

Bug found? Write failing test reproducing it. Follow TDD cycle. The test proves the fix and prevents regression.

Never fix bugs without a test.

## Testing Anti-Patterns

- **Testing mock behavior instead of real behavior** — mocks should verify interactions, not replace the system under test
- **Testing implementation details** — test behavior/results, not internal method calls
- **Happy path only** — always test edge cases, errors, and boundaries
- **Brittle tests** — tests should verify behavior, not structure; refactoring shouldn't break them

## Final Rule

```
Production code → test exists and failed first
Otherwise → not TDD
```

No exceptions without the user's explicit permission.
