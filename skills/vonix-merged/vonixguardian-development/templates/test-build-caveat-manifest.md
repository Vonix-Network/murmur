# <Mod> <version> — build for testing

**Built <date/time timezone>.** <Minecraft version> · <loader> · Java <N>.

```
<actual jar filename>   (<bytes> bytes)
sha256  <first 20 chars>…
```

> **Read the caveats before you install this on a server you care about.**

---

## What was verified in this specific jar

| Check | Result |
|---|---|
| Bytecode target | major <61> = Java <17> ✓ |
| Nested driver (jarjar) | present ✓ |
| Mixin registrations | <N> declared |
| Every registered mixin has a class in the jar | <N>/<N>, zero missing ✓ |
| Cell compiles | exit 0 ✓ |
| Test suite | <N> tests run, **<M> failing** ✗ |

**That last line is the one to care about.** See "Known state".

---

## Known state — read this

**The test suite is not green.** <M> of <N> tests fail:

- <k> assert behaviour the release deliberately changed and need updating
- <k> are test-fixture bugs (<one-line cause each>)
- <k> are a real gap: <specific defect, one line>

**None are compile failures and none prevent the jar loading.** A failing test
is still a failing test — this build is for **your** testing, not for release.

**Not verified at all:** no server boot, no live <dangerous operation>, no
<destructive command> against a real database. That is what your test is for.

---

## What's new in this build

### <The defect the owner reported>

What they saw:

```
<verbatim log/output lines showing the symptom>
```

<What was actually wrong, in one or two sentences. Show the arithmetic when a
reconciliation is the bug — total that does not add up is the clearest proof.>

**Fixed:** <what changed and what the operator now sees.>

### <Next change, grouped by category: safety / output / new surface>

| Was | Now |
|---|---|
| <dangerous behaviour> | <safe behaviour> |

---

## Install

Drop into `mods/`, restart. <Client mod needed or not.>

Expect `<bootstrap line 1>` then `<bootstrap line 2>` **before** the game's own
`Done (Xs)!`. If `Done` prints first and bootstrap never appears, the install
failed — check the log.

## What to test, in this order

1. **`/<status command>`** — confirm it boots and the output is readable
2. **`/<destructive command> #preview`** — record the row count before and after.
   **It must not change.**
3. **`/<new command>`** — <what a correct result looks like>
4. **`/<lookup command>`** — check <the specific fields repaired>
5. **`/<the operation that failed before>`** — read the numbers, confirm no
   rows are silently missing

## Report back

Anything that breaks, anything whose output still does not make sense, and
specifically whether **<the exact failure the owner hit> now works**. That is
the one that matters.

---

**Version string inside is `<old>`** — `mod_version` has not been bumped. The
mods list will show `<old>`, not `<new>`. The bytes are the `<new>` tree.
