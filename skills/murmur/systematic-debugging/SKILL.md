---
name: systematic-debugging
description: 4-phase root cause debugging: understand bugs before fixing.
license: MIT
author: Hermes Agent (adapted from obra/superpowers)
version: 1.1.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/systematic-debugging sha256:f76b5de62a836599; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Systematic Debugging

## Overview

Random fixes waste time and create new bugs. Quick patches mask underlying issues.

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

**Violating the letter of this process is violating the spirit of debugging.**

## The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

If you haven't completed Phase 1, you cannot propose fixes.

## When to Use

Use for ANY technical issue:
- Test failures
- Bugs in production
- Unexpected behavior
- Performance problems
- Build failures
- Integration issues

**Use this ESPECIALLY when:**
- Under time pressure (emergencies make guessing tempting)
- "Just one quick fix" seems obvious
- You've already tried multiple fixes
- Previous fix didn't work
- You don't fully understand the issue

**Don't skip when:**
- Issue seems simple (simple bugs have root causes too)
- You're in a hurry (rushing guarantees rework)
- Someone wants it fixed NOW (systematic is faster than thrashing)

## The Four Phases

You MUST complete each phase before proceeding to the next.

---

## Phase 1: Root Cause Investigation

**BEFORE attempting ANY fix:**

### 1. Read Error Messages Carefully

- Don't skip past errors or warnings
- They often contain the exact solution
- Read stack traces completely
- Note line numbers, file paths, error codes

**Action:** Use `read_file` on the relevant source files. Use `search_files` to find the error string in the codebase.

### 2. Reproduce Consistently

- Can you trigger it reliably?
- What are the exact steps?
- Does it happen every time?
- If not reproducible → gather more data, don't guess

**Action:** Use the `terminal` tool to run the failing test or trigger the bug:

```bash
# Run specific failing test
pytest tests/test_module.py::test_name -v

# Run with verbose output
pytest tests/test_module.py -v --tb=long
```

### 3. Check Recent Changes

- What changed that could cause this?
- Git diff, recent commits
- New dependencies, config changes

**Action:**

```bash
# Recent commits
git log --oneline -10

# Uncommitted changes
git diff

# Changes in specific file
git log -p --follow src/problematic_file.py | head -100
```

### 4. Gather Evidence in Multi-Component Systems

**WHEN system has multiple components (API → service → database, CI → build → deploy):**

**BEFORE proposing fixes, add diagnostic instrumentation:**

For EACH component boundary:
- Log what data enters the component
- Log what data exits the component
- Verify environment/config propagation
- Check state at each layer

Run once to gather evidence showing WHERE it breaks.
THEN analyze evidence to identify the failing component.
THEN investigate that specific component.

### Screenshot and runtime attribution

- **An unexplained artefact is usually your own.** Before naming an outside actor
  for a deployed binary, hash, cron run or timestamp, search your own build roots
  and compare toolchain fingerprints: `find <build roots> -name <artifact> -exec
  sha256sum {} +`, then `strings <bin> | grep -oE '/rustc/[0-9a-f]{8}'` against
  `rustc --version`, and `git -C <repo> status` for your own uncommitted work. Two
  builds of identical source from different profiles differ in bytes and not in
  behaviour, so a hash mismatch alone proves nothing. Only then read `last`/auth
  logs, and if you misattributed it, say so plainly — an uncorrected "someone else
  deployed" becomes an incident nobody can close.
- Treat an empty answer or error shown in a screenshot as the symptom; do not infer tool execution from token counters, elapsed time, or an image-description model's interpretation.
- Correlate the failed turn with request/session identity and the deployed revision before attributing it to a source branch; a plausible source failure path is not proof it caused the observed incident.
- Inspect effective runtime settings and persisted configuration before inferring capability from the launch environment; process environment snapshots may omit subsequent in-process changes.
- Report confirmed observations, source-confirmed failure paths, and untested hypotheses separately; this prevents a useful lead from becoming a false root-cause claim.

### 4b. An opaque error wrapper is hiding the real message somewhere

When a failure surfaces as a generic, self-referential string — `db error: db error`,
`request failed: request failed`, `internal error` — the wrapper is discarding the cause.
The real message exists; it is just not in the layer you are reading.

- **Go to the SERVER/dependency log before touching code.** A client-side wrapper that
  formats `"<category>: {inner}"` collapses to nonsense exactly when `inner` is empty or
  already generic. Measured shape: an application logged `database error: db error` on every
  affected lookup while the database server log held the real cause — `permission denied for
  materialized view <name>` — for a role that had no grant on it.
- **Do not theorize about the query when the symptom is intermittent by shape.** That same
  bug read as "multi-word queries fail, single-word queries work" and looked exactly like a
  malformed full-text literal. It was a grant on one table: the FTS path never touched it, so
  queries that were answered earlier in the chain succeeded and the rest failed. Before
  rewriting a query, run the raw statement against the dependency with the SAME parameters
  and see whether it errors at all.
- **Wrapper hygiene is a real fix, not cosmetics.** Fold the dependency's message into what
  the tool returns to the model/operator. A tool that says "I could not reach the database"
  for a permission error tells the reader something false about where to look, and sends the
  next session hunting a connection problem that does not exist.

### 4c. An empty result may be a swallowed failure, not an empty dataset

The worst variant of the wrapper problem produces no error string at all: the code
defaults a failed operation to an empty collection, so the symptom is a plausible "there
is nothing here" and the cause never reaches any log.

- **Grep for the swallow before believing the emptiness.** `unwrap_or_default()`,
  `unwrap_or_else(|_| Vec::new())`, `catch { return [] }`, `.ok().flatten()`, `|| []`,
  bare `except: pass`. Any of these on a read turns a type error, a bad cast, a dropped
  connection or a permission denial into `0 rows`.
- **Prove the query succeeds by running it outside the app** — same parameters, same
  connection, by hand — before reporting that the data is absent. Measured: a list
  rendered empty while the table held 182 rows; the query was failing on a parameter type
  mismatch and the default converted that to "nobody was online".
- **A fix that changes the symptom from wrong-rows to no-rows is not progress.** When you
  add a cast, a filter or a join to correct a comparison, re-run the probe in the same
  breath: "no rows" is the most common way a bad fix disguises itself as a clean state.
- The durable repair is to log and keep the empty result, plus surface *which* case
  occurred to the caller ("failed" vs "genuinely none"). Reserve defaults for genuinely
  optional lookups.

### 5. Trace Data Flow

**WHEN error is deep in the call stack:**

- Where does the bad value originate?
- What called this function with the bad value?
- Keep tracing upstream until you find the source
- Fix at the source, not at the symptom

**Action:** Use `search_files` to trace references:

```python
# Find where the function is called
search_files("function_name(", path="src/", file_glob="*.py")

# Find where the variable is set
search_files("variable_name\\s*=", path="src/", file_glob="*.py")
```

### Phase 1 Completion Checklist

- [ ] Error messages fully read and understood
- [ ] Issue reproduced consistently
- [ ] Recent changes identified and reviewed
- [ ] Evidence gathered (logs, state, data flow)
- [ ] Problem isolated to specific component/code
- [ ] Root cause hypothesis formed

**STOP:** Do not proceed to Phase 2 until you understand WHY it's happening.

---

## Phase 2: Pattern Analysis

**Find the pattern before fixing:**

### 1. Find Working Examples

- Locate similar working code in the same codebase
- What works that's similar to what's broken?

**Action:** Use `search_files` to find comparable patterns:

```python
search_files("similar_pattern", path="src/", file_glob="*.py")
```

### 2. Compare Against References

- If implementing a pattern, read the reference implementation COMPLETELY
- Don't skim — read every line
- Understand the pattern fully before applying

### 3. Identify Differences

- What's different between working and broken?
- List every difference, however small
- Don't assume "that can't matter"

### 4. Understand Dependencies

- What other components does this need?
- What settings, config, environment?
- What assumptions does it make?

---

## Phase 3: Hypothesis and Testing

**Scientific method:**

### 1. Form a Single Hypothesis

- State clearly: "I think X is the root cause because Y"
- Write it down
- Be specific, not vague

### 2. Test Minimally

- Make the SMALLEST possible change to test the hypothesis
- One variable at a time
- Don't fix multiple things at once

### 3. Verify Before Continuing

- Did it work? → Phase 4
- Didn't work? → Form NEW hypothesis
- DON'T add more fixes on top

### 4. When You Don't Know

- Say "I don't understand X"
- Don't pretend to know
- Ask the user for help
- Research more

---

## Phase 4: Implementation

**Fix the root cause, not the symptom:**

### 1. Create Failing Test Case

- Simplest possible reproduction
- Automated test if possible
- MUST have before fixing
- Use the `test-driven-development` skill

### 2. Implement Single Fix

- Address the root cause identified
- ONE change at a time
- No "while I'm here" improvements
- No bundled refactoring

### 3. Verify Fix

```bash
# Run the specific regression test
pytest tests/test_module.py::test_regression -v

# Run full suite — no regressions
pytest tests/ -q
```

### 3a. Mutation-proving the fix: confirm the artifact actually rebuilt

A mutation result is only evidence when the mutant is what ran. Before believing a
"reverted and the gate still passes" outcome, prove the build produced a new binary:

```bash
# revert the fix, then REBUILD before running the gate
cargo test -p <crate> --test <suite> --no-run >/dev/null 2>&1
ls -l --time-style=+%H:%M:%S target/debug/deps/<suite>-*
stat -c %y <the-source-file-you-just-edited>
```

The binary's mtime must be NEWER than the source. If it is older, the "passing" mutation
is a run of the OLD code and proves nothing — while feeling exactly like confirmation.
This has produced a false "fix validated" verdict on a change that was wrong.

**A mutation that does not reproduce the failure means the diagnosis is unproven.** It does
not mean the fix is confirmed and the mutant was too weak to matter. Return to Phase 1 with
that information; the thing you were so sure about is not the thing that is happening.

### 3b. Duration is evidence — match it against the configured constants

When a failure takes suspiciously close to a configured timeout, that IS the mechanism:

```bash
grep -rn "from_secs(\|Duration::from_millis\|TIMEOUT\|deadline\|timeout" <source>
```

A lock with a 5-second deadline failing at 5.01s is a lock timeout, not slowness. Reading
5.01s as a symptom of machine load rather than as the deadline itself sent one investigation
down a wrong path for several passes, and the real cause — an abandoned lock file whose
owner had died — was visible in the same evidence from the start. Grep the constants and
compare before forming a hypothesis.

### 3c. Retract a wrong diagnosis in the commit, not just in the new one

When a fix turns out to have addressed something that could not happen, revert that change
rather than leaving it in as "harmless". An unnecessary change carries a comment explaining
a mechanism that is not real, and the next reader will believe it. State the correction
explicitly in the commit message that removes it: what you claimed, what disproved it, and
what the actual cause was.

### 4. If Fix Doesn't Work — The Rule of Three

- **STOP.**
- Count: How many fixes have you tried?
- If < 3: Return to Phase 1, re-analyze with new information
- **If ≥ 3: STOP and question the architecture (step 5 below)**
- DON'T attempt Fix #4 without architectural discussion

### 4a. The Rule of Three also means: fix the CLASS, not the instance

When the same failure keeps appearing in a **new location** after each fix, the
unit of repair is wrong. Repeated single-site patches are not three hypotheses —
they are one symptom surfacing through a shared cause, and each round spends a
full verify cycle to find the next copy.

Before patching the site that just failed, search the tree for every occurrence of
the pattern you are about to change:

```bash
# the literal that keeps needing an update, or the shape it takes
search_files('series":\[\]|columns":\[\],"rows":\[\]', path='src/', file_glob='*.rs')
```

Two rounds of "same error, different file" is the signal. Fix all matches in one
pass, then verify once. If the matches are numerous or the pattern is not
literal, hoist a single source of truth (constant, helper, shared fixture) so the
class cannot drift again — and say in the report that the sweep was class-wide,
because "one more fix" and "every instance" look identical from the outside.

The same shape appears in UI code: two renderers competing for one element, or
two config sources disagreeing, cannot be fixed site-by-site. Removing the
duplicate is the fix; adjusting both to agree is not.

### 5. If 3+ Fixes Failed: Question Architecture

**Pattern indicating an architectural problem:**
- Each fix reveals new shared state/coupling in a different place
- Fixes require "massive refactoring" to implement
- Each fix creates new symptoms elsewhere

**STOP and question fundamentals:**
- Is this pattern fundamentally sound?
- Are we "sticking with it through sheer inertia"?
- Should we refactor the architecture vs. continue fixing symptoms?

**Discuss with the user before attempting more fixes.**

This is NOT a failed hypothesis — this is a wrong architecture.

---

## Red Flags — STOP and Follow Process

If you catch yourself thinking:
- "Quick fix for now, investigate later"
- "Just try changing X and see if it works"
- "Add multiple changes, run tests"
- "Skip the test, I'll manually verify"
- "It's probably X, let me fix that"
- "I don't fully understand but this might work"
- "Pattern says X but I'll adapt it differently"
- "Here are the main problems: [lists fixes without investigation]"
- Proposing solutions before tracing data flow
- **"One more fix attempt" (when already tried 2+)**
- **Each fix reveals a new problem in a different place**

**ALL of these mean: STOP. Return to Phase 1.**

**If 3+ fixes failed:** Question the architecture (Phase 4 step 5).

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Issue is simple, don't need process" | Simple issues have root causes too. Process is fast for simple bugs. |
| "Emergency, no time for process" | Systematic debugging is FASTER than guess-and-check thrashing. |
| "Just try this first, then investigate" | First fix sets the pattern. Do it right from the start. |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it. |
| "Multiple fixes at once saves time" | Can't isolate what worked. Causes new bugs. |
| "Reference too long, I'll adapt the pattern" | Partial understanding guarantees bugs. Read it completely. |
| "I see the problem, let me fix it" | Seeing symptoms ≠ understanding root cause. |
| "One more fix attempt" (after 2+ failures) | 3+ failures = architectural problem. Question the pattern, don't fix again. |

## Domain corollary: Visual alignment / CSS layout

For "is element X centered / aligned / positioned correctly?" bugs:

- **DOM measurement (`getBoundingClientRect`) is authoritative.** If math says
  the element is at the right place within ~2px, the bug is NOT the math —
  it's somewhere else (z-index, padding inheritance, cluster weight, mobile
  breakpoint not firing, scrollbar gutter, container overflow, …).
- **Vision tools (`browser_vision`) routinely misjudge sub-50px alignment**
  on headless browser screenshots. The screenshot includes a phantom
  scrollbar gutter that overlay-scrollbar users (macOS / iOS / modern Linux)
  don't see, and the model eyeballs whitespace ratios rather than measuring
  pixel offsets. Use vision for orientation ("does the bar exist? is the
  card visible?"), not for verification of fine alignment.
- **When the operator says "still off" after 2+ centering iterations**: the
  problem is NOT layout math. Audit content. Is one cluster way heavier
  than the other? Are there elements that don't earn their slot? Cutting
  content is almost always the right fix on the third iteration — not
  another `translateX` nudge or `justify-content` change. This is the
  Rule of Three (above) applied to layout: 3+ centering attempts means
  the wrong question, not the wrong CSS property.

## Agent-response investigations

For empty or missing assistant replies, follow the boundary-oriented checklist in `references/agent-response-boundaries.md`. Use synthetic fixtures before replaying a live turn; retries may repeat tool effects or incur charges.

## Quick Reference

| Phase | Key Activities | Success Criteria |
|-------|---------------|------------------|
| **1. Root Cause** | Read errors, reproduce, check changes, gather evidence, trace data flow | Understand WHAT and WHY |
| **2. Pattern** | Find working examples, compare, identify differences | Know what's different |
| **3. Hypothesis** | Form theory, test minimally, one variable at a time | Confirmed or new hypothesis |
| **4. Implementation** | Create regression test, fix root cause, verify | Bug resolved, all tests pass |

## Hermes Agent Integration

### Investigation Tools

Use these Hermes tools during Phase 1:

- **`search_files`** — Find error strings, trace function calls, locate patterns
- **`read_file`** — Read source code with line numbers for precise analysis
- **`terminal`** — Run tests, check git history, reproduce bugs
- **`web_search`/`web_extract`** — Research error messages, library docs

### With delegate_task

For complex multi-component debugging, dispatch investigation subagents:

```python
delegate_task(
    goal="Investigate why [specific test/behavior] fails",
    context="""
    Follow systematic-debugging skill:
    1. Read the error message carefully
    2. Reproduce the issue
    3. Trace the data flow to find root cause
    4. Report findings — do NOT fix yet

    Error: [paste full error]
    File: [path to failing code]
    Test command: [exact command]
    """,
    toolsets=['terminal', 'file']
)
```

### With test-driven-development

When fixing bugs:
1. Write a test that reproduces the bug (RED)
2. Debug systematically to find root cause
3. Fix the root cause (GREEN)
4. The test proves the fix and prevents regression

## Real-World Impact

From debugging sessions:
- Systematic approach: 15-30 minutes to fix
- Random fixes approach: 2-3 hours of thrashing
- First-time fix rate: 95% vs 40%
- New bugs introduced: Near zero vs common

**No shortcuts. No guessing. Systematic always wins.**
