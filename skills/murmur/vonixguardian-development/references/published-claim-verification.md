# Verifying claims before they are published

Use when a page, changelog, README, or roadmap entry states that work is done —
especially a public page like `mods.vonix.network/vonixguardian/next-update/`.

## The failure class

A published "what's fixed" list is a factual claim the owner and their users read
and act on. It is **not** a summary of what workers attempted. Parallel lanes
report intent: a lane writes the plan, hits a turn ceiling, and never lands the
edit — while its commit message and its final report both read as complete.

Confirmed shape: a next-update page listed 34 fixed items including
`actionTypeBlacklist`, `updateSchema`, click-to-teleport, and undo-after-restart.
Grepping the tree found **zero** references to the first three; `ClickEvent` was
imported in one file and used by no formatter; `UndoStack` had no batch
reference. Roughly a third of the "fixed" list was published intent.

The mechanism is the same one that makes worker self-reports unreliable: **a
report describes the work the worker believed it finished.** Publishing from
reports launders that belief into a public claim.

## Generate the page from the tree, never from the reports

For every item the page will assert as done, resolve it against source before
writing the sentence:

```bash
cd <repo>
printf 'config knob : '; grep -c 'actionTypeBlacklist' core/src/main/java/.../GuardianConfig.java
printf 'consumed    : '; grep -c 'actionTypeBlacklist()' core/src/main/java/.../EventGate.java
printf 'command     : '; grep -c 'batch' mc-*/*/src/main/java/.../GuardianCommands.java
```

An item is publishable only when the **consuming** site exists, not just the
declaration. This is the same three-point trace as
`references/lookup-pagination-and-dead-config.md`: declared → wired → actually
consumed. A page claiming a config key works must show the key being read by the
path it names.

Sort each item into exactly one of four buckets, and publish the bucket names:

| Bucket | Test |
|---|---|
| **Done — in the tree** | Declaration **and** consuming call site both present |
| **Started but not finished** | Files exist, but nothing calls them (a `CommandTree` no cell uses, an extension API with no test) |
| **Still open** | Grep returns nothing |
| **Verified on a live server** | Only ever set from actual runtime evidence — normally `0` |

The fourth row is the honest one and belongs near the top of the page. "Verified
on a server: 0" is a stronger claim of integrity than any count of done items.

## Count the rows you actually rendered

The totals must come from the page's own tables, not from the number you wrote in
the previous revision. After moving items between buckets, count them:

```bash
python3 - <<'PY'
import re, pathlib
s = pathlib.Path('content/vonixguardian/next-update.md').read_text()
for heading in ('Done — in the tree', 'Started but not finished', 'Still open'):
    m = re.search(rf'##\s*{heading}(.*?)(?=\n## |\Z)', s, re.S)
    rows = [l for l in m.group(1).splitlines()
            if l.startswith('|') and '---' not in l and 'Item' not in l]
    print(heading, len(rows))
PY
```

Two counts must agree and neither is the source of truth: the **summary table on
the page** and the **catalogue card frontmatter** that renders next to it. They
drift in opposite directions — the page gets edited by hand, the card lives in the
generator. Keep a static gate that fails when they disagree, and give it the same
mutation proof as every other gate: correct build passes, deliberately break one
count, confirm it fails, restore.

## When the gate catches you, believe it

A count gate firing on your own edit is the gate working. Recount from the
rendered rows rather than adjusting the number to whatever the other side says —
in this class the *page* is usually right and the generator is stale, because the
generator is what nobody re-reads.

## A changelog entry decays while you keep working

The buckets above assume the page was written once. A release entry drafted at the
start of a push is edited repeatedly after it, so it rots in **both** directions and
the second one is easier to miss.

- **Understating.** A "Known open" table drafted before the fixes stays there after
they land. Six of nine rows were false at release: item drop/pickup rolled back,
thirty-two interaction types were hooked, preview marked positions, the row cap
applied live, undo survived restart. A changelog that understates the release is as
misleading as one that overstates it — the operator cannot tell what they are
getting either way.
- **Overstating.** Early optimistic bullets survive after a fix is withdrawn.

So **re-verify every "known open" row against the tree at the moment of release**, not
when the section was drafted. Run the same three-point trace, but inverted: an item
claimed broken should still be broken.

```bash
printf 'ITEM_DROP rollbackable : '; grep -c 'ITEM_DROP, ITEM_PICKUP' core/.../RollbackEngine.java
printf 'interaction mixins    : '; ls mc-*/<cell>/.../mixin/ | grep -cE 'SheepShear|Cauldron|CakeEat|Anvil'
printf 'preview renders       : '; ls mc-*/<cell>/.../common/PreviewRenderer.java 2>/dev/null | wc -l
```

State in the entry that the table was re-checked at the tip of the released commit,
so a later reader knows it reflects the artifact rather than the plan.

### Check the header, not just the body

A release candidate's changelog header reads `Unreleased candidate`. It is the single
line most likely to survive into the published release, because every edit touches the
bullets and nobody re-reads line ten. Grep it before publishing:

```bash
grep -n 'Unreleased' CHANGELOG.md   # expect hits only in genuinely unreleased versions
```

Older historical entries legitimately carry that word; scope the check to the version
being released rather than deleting it everywhere.

### Publish order: changelog → tag → release notes

Tag and notes both derive from the changelog, so finalising it last means the tag points
at a tree whose entry contradicts the published notes. Correct order: finish the changelog,
commit, tag, then generate notes from that section. If you already tagged, see
`references/github-release-publication.md` § moving the tag.

## Related

- `references/parallel-lane-collision-repair.md` — why lane reports overstate
delivery, and the jar caveat manifest that keeps an unverified build honest.
- `templates/test-build-caveat-manifest.md` — the artifact-side equivalent: state
  what was **not** verified in the same breath as what was.
