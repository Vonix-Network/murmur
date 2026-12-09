# Multi-branch integration merge pattern

Use when a wave dispatched N parallel feature branches (each forked from the
same base tag) and they all need to converge onto a single `integration/vX.Y.Z`
branch before tagging the release.

Real worked example: VonixGuardian v1.1.7 landed 15 feature branches
(W3-B1 through W3-B16, with B12+B13 combined) merged into `integration/v1.1.7`
between 07:20 and 20:50 UTC 2026-07-01. Every branch forked from `v1.1.6`.
Every branch touched `CHANGELOG.md` under `## [Unreleased]`. Guardian.java
was touched by 6 different branches. Result: 100% clean integration after
the merge dance, no lost work.

## The merge order matters — do it by contention zone

Do NOT merge in dispatch order. Merge in **collision order**, cheapest first:

1. **Docs-only branches first** (B14 maven-publish, B16 WorldEdit-recon, B5
   docs refresh). These land clean or trivially. Get them out of the way so
   they're not still pending when the harder merges cause you to think about
   backing out.
2. **New-file-only branches next** (B9 time-syntax added only a test,
   B15 sign-v24 added a whole new migration file and cell-side extractors).
   Zero shared-file collision.
3. **Single-shared-file branches** (B1 reload, B2 undo — both touched all 8
   `GuardianCommands.java`, but so did each other; they merge cleanly against
   the base). These merge each other cleanly because they modified different
   *methods* within the shared file.
4. **Multi-shared-file branches LAST** (B4 autopurge and B10 optimize both
   added methods to `GuardianDao` interface + `AbstractJdbcDao` + touched
   `Guardian.java` boot/close/getters + `PurgeEngine.java`). These are the
   ones that need hand-resolution.

Rule of thumb: order branches by the number of `core/*.java` files they
modify. Smallest first.

## The union-merge Python one-liner for CHANGELOG

Every parallel branch will hit `## [Unreleased]` and each will add its own
`### Added` / `### Fixed` bullet. Auto-merge fails on the section headers.
Resolution is trivial — take BOTH sides — but doing it by hand across 8+
merges wastes 20 minutes.

Save this snippet as `/tmp/union-changelog.py` or paste it verbatim into
a terminal after each conflict:

```python
import re
from pathlib import Path

p = Path("CHANGELOG.md")
text = p.read_text()

SECTION_ORDER = ["Fixed", "Added", "Changed", "Removed", "Deprecated", "Security", "Test infra"]

def split_sections(chunk):
    sections = {}
    order = []
    current = None
    preamble = []
    for line in chunk.splitlines(keepends=True):
        if line.startswith("### "):
            current = line.strip()[4:].strip()
            if current not in sections:
                sections[current] = []
                order.append(current)
        elif current is None:
            preamble.append(line)
        else:
            sections[current].append(line)
    return preamble, sections, order

while "<<<<<<<" in text:
    m = re.search(r'<<<<<<< [^\n]+\n(.*?)\n=======\n(.*?)\n>>>>>>> [^\n]+\n', text, re.DOTALL)
    if not m: break
    a, b = m.group(1), m.group(2)
    pa, sa, oa = split_sections(a)
    pb, sb, ob = split_sections(b)
    merged = {}
    for name in oa + ob:
        if name not in merged: merged[name] = []
    for name, items in sa.items(): merged[name].extend(items)
    for name, items in sb.items():
        for it in items:
            if it not in merged[name]: merged[name].append(it)
    out = "".join(pa)
    seen = set()
    for name in SECTION_ORDER:
        if name in merged:
            out += f"### {name}\n" + "".join(merged[name]).rstrip() + "\n\n"
            seen.add(name)
    for name in merged:
        if name not in seen:
            out += f"### {name}\n" + "".join(merged[name]).rstrip() + "\n\n"
    text = text[:m.start()] + out + text[m.end():]

p.write_text(text)
print("markers left:", text.count("<<<<<<<"))
```

Follow with `git add CHANGELOG.md && git commit --no-edit` and continue.

**Simpler variant** (loses section-order canonicalization but preserves both sides):
```python
import re
from pathlib import Path
p = Path("CHANGELOG.md")
text = p.read_text()
while "<<<<<<<" in text:
    m = re.search(r'<<<<<<< [^\n]+\n(.*?)\n=======\n(.*?)\n>>>>>>> [^\n]+\n', text, re.DOTALL)
    if not m: break
    text = text[:m.start()] + m.group(1) + "\n" + m.group(2) + "\n" + text[m.end():]
p.write_text(text)
```
Use the simpler variant when you know both sides are contributing to the same
section (usually `### Added`) — it's 30 seconds instead of 90.

## When to switch from a script to hand-resolution

The union-merge script works only when both sides of the conflict are
INDEPENDENT ADDITIONS (new bullets, new fields, new methods appended to a
class). It PRODUCES BROKEN JAVA if:

- Both sides touched the same Javadoc block. The shared `*/` closer ends up
  mid-Javadoc of the other side, or both sides open `/**` and only one gets
  closed. Symptom on `compileJava`: `illegal start of type`, `identifier
  expected` inside a comment.
- Both sides added a new field, but on adjacent lines that share a comment
  header. Union merge orphans the header.
- The conflict spans a method boundary — one side added a whole new method,
  and the other side extended the *previous* method. Union merge closes the
  previous method twice or opens a new one before closing the current one.

**Detection**: after running the script, ALWAYS run `compileJava` before
committing. A shared file that gets union-merged and compiles is safe. One
that doesn't needs the surgical hand-resolution below.

## Hand-resolving a Java-file conflict — the anchor-and-splice pattern

For each conflict block:

1. Read 20 lines above and below the conflict markers with `read_file`.
   Understand the code structure at that point — is it inside a method? A
   record? The class body? A comment block?
2. Identify BOTH sides' intent (usually additive — HEAD adds one thing, theirs
   adds another).
3. Reconstruct the merged section in your head as if both authors had
   collaborated. Write it as a single unified diff with the `patch` tool,
   giving it the WHOLE conflict block including `<<<<<<<` / `=======` /
   `>>>>>>>` markers as `old_string`.
4. Compile after each file. Don't batch-resolve then compile — the errors
   compound and you can't tell which resolution broke it.

Common shapes and their resolutions:

**Both sides added a new import:**
```java
<<<<<<< HEAD
import network.vonix.guardian.core.api.GuardianAPI;
import network.vonix.guardian.core.api.VonixGuardianAPI;
import network.vonix.guardian.core.config.PerWorldConfigStore;
=======
import network.vonix.guardian.core.blacklist.BlacklistFile;
import network.vonix.guardian.core.blacklist.BlacklistMatcher;
import network.vonix.guardian.core.event.BlacklistFileHook;
>>>>>>> origin/feature/w3-b6-blacklist
```
→ Union all, preserve alphabetical order:
```java
import network.vonix.guardian.core.api.GuardianAPI;
import network.vonix.guardian.core.api.VonixGuardianAPI;
import network.vonix.guardian.core.blacklist.BlacklistFile;
import network.vonix.guardian.core.blacklist.BlacklistMatcher;
import network.vonix.guardian.core.config.PerWorldConfigStore;
import network.vonix.guardian.core.event.BlacklistFileHook;
```

**Both sides added a new field:**
Union — just concatenate. Watch for shared Javadoc comments.

**Both sides added a new ctor parameter:**
```java
                     EntityBlockChangeCoalescer entityBlockCoalescer,
<<<<<<< HEAD
                     Path dataDir) {
=======
                     AutoPurgeScheduler autoPurgeScheduler) {
>>>>>>> origin/feature/w3-b4-autopurge
```
→ Comma-separated union:
```java
                     EntityBlockChangeCoalescer entityBlockCoalescer,
                     Path dataDir,
                     AutoPurgeScheduler autoPurgeScheduler) {
```
Every ctor CALL SITE now needs an extra arg. Check the `boot()` method's
`new Guardian(...)` call and the `Guardian(...)` invocation in tests.

**Both sides added a new boot() block:**
Union the two blocks with a `}` closer between them. This is where the
"extra `}`" bug bites — the union-merge script leaves both blocks' opening
`{` intact but one side's closing `}` was on the >>>>>> side. Read the file
after the patch and count braces.

## The subagent-returned-empty rescue pattern

Sometimes a subagent finishes with `status: "completed"` but the summary
body is literally empty (`(empty)`). This is NOT a failure — it usually
means the subagent did the work but exited before the final summary-write
step (like pitfall #14 in `delegating-parallel-builds`, but with an even
worse signal).

Rescue procedure:
1. Check the subagent's assigned worktree (`/tmp/vg-w3-b<N>-wt`). If the
   working tree has staged or unstaged changes, the work landed.
2. Read the diff. Verify it's on-scope (matches what the task asked for).
3. Compile check inside the worktree.
4. If clean: `git add -A && git commit -m "feat(...): finalize..." && git push`
   from inside the worktree. Do NOT re-dispatch.
5. Only re-dispatch if the working tree is empty (0 changes) — that's a real
   discovery-burn failure and needs the retry pattern from
   `delegating-parallel-builds/references/recovery-pattern.md`.

Worked example: VG W3-B9 (time-syntax parity) came back with `(empty)` on
first attempt. Worktree at `/tmp/vg-w3-b9-wt` had 6-line diff to QueryParser
(the missing sub-second clamp) + 59-line diff of new regression tests. The
task was ~95% already implemented in the existing parser; the subagent
correctly found this via audit and shipped only the one missing piece. Just
needed the parent to run `git add -A && git commit && git push`.

## Verification gate before tagging

After all merges land, before `git tag`:

1. `./gradlew -PbuildProfile=coreonly :core:build` — all core tests green.
2. `./gradlew -PbuildProfile=forgeonly :mc-1.18.2:forge:build :mc-1.19.2:forge:build :mc-1.20.1:forge:build :mc-1.21.1:neoforge:build -x test`
   — all 4 loader cells build clean without running their (empty) test suites.
3. `grep -c "<<<<<<< \|=======\|>>>>>>> " -r . --include='*.java' --include='*.md' --include='*.gradle' | grep -v :0$`
   — should return zero lines (no leftover conflict markers).
4. `git log --oneline v<previous>..HEAD | wc -l` should equal (number of
   feature branches) + (number of merge commits) + (any pre-wire commits).
   VG v1.1.7: 15 feature commits + 15 merge commits + 1 pre-wire commit + 1
   version bump = 32 lines. Off by 1 = a subagent's work is missing.

Only then: bump `mod_version` in `gradle.properties`, update CHANGELOG with a
version header (replace `## [Unreleased]` with `## [X.Y.Z] — YYYY-MM-DD`),
commit, tag `vX.Y.Z`, push branch + tag.

## When it's worth using `git merge --strategy=ours` on CHANGELOG

Never. Every branch's `### Added` entry has real content the user should see
in the release notes. If a merge conflicts on CHANGELOG and you're tempted to
`-Xours` or `-Xtheirs`, use the union-merge script instead. The script
preserves both intents. `-Xours` silently drops the incoming branch's release
notes and you find out three days later when someone can't find the feature
in the changelog.
