# Minecraft chat output legibility

Use when a player or owner says command output is hard to read, when auditing the
lookup/status render path, or when adding any new chat line to a VG command.
Minecraft chat is a narrow, translucent, scrolling surface — design for it
deliberately or it will be unreadable.

## Measure contrast, do not judge it by eye

MC chat has **no background of its own**. It is drawn over the world at partial
alpha, so legibility depends on what the player is standing in front of. Test
against three synthetic backgrounds and require AA (4.5:1) on the mid one at
minimum:

```python
def srgb(v):
    v /= 255.0
    return v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4

def lum(hexs):
    h = hexs.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return 0.2126*srgb(r) + 0.7152*srgb(g) + 0.0722*srgb(b)

def ratio(a, b):
    L1, L2 = lum(a), lum(b)
    hi, lo = max(L1, L2), min(L1, L2)
    return (hi + 0.05) / (lo + 0.05)
```

Backgrounds to test: `#000000` (dark scene / cave, best case), `#3C3C3C` (mid),
`#8B8B8B` (bright scene, snow, or reading through a glass pane — worst case).

## The shipped `aqua` theme fails

Measured against the default palette in `ThemeRegistry.AQUA`:

| role | hex | dark | mid | bright |
|---|---|---|---|---|
| primary | `#55FFFF` | 17.1 | 9.0 | **2.8** |
| secondary | `#00AAAA` | 7.3 | **3.9** | **1.2** |
| success | `#55FF55` | 15.8 | 8.3 | **2.6** |
| error | `#FF5555` | 6.7 | **3.5** | **1.1** |
| warning | `#FFAA00` | 11.0 | 5.8 | **1.8** |
| muted | `#AAAAAA` | 9.0 | 4.7 | **1.5** |

Bold = below 4.5:1. `secondary` is the colour the lookup row uses for the
block/item id, so the single most important token in the row is the least
legible one. Any new theme must clear the mid column; the bright column is why
`secondary` and `error` need to be darker than they look good on a dark scene.

**Do not fix this by picking prettier hexes.** A palette that reads well on a
screenshot is not a palette that reads over terrain. Compute the table, then
choose. Note `error` and `success` also carry meaning — see colour-only encoding
below.

## Composition rules that matter more than colour

- **One row, one line of meaning.** A lookup row should be scannable in a single
eye movement: `3m ago  Steve  broke  oak_log  (128,64,-342)  overworld`.
  Alignment across rows is what makes a column of results readable; ragged
  spacing is not a style choice, it is a scanning cost.
- **Never omit the dimension.** Coordinates without a world are ambiguous — two
  identical triples in the Overworld and the Nether are different places. This is
  a correctness problem wearing a formatting costume.
- **Never omit the quantity.** A container row that does not say how many items
  moved cannot answer the only question the operator has.
- **Truncate hostile strings.** A chat message or sign body is user-controlled and
  the column allows 4096 chars. An untruncated body pushes the coordinate off
  screen and lets a player spam an operator's chat. Truncate at render, not at
  store.
- **Drop the per-line prefix.** `[VonixGuardian] ` on every line of a 60-line
  status dump is ~1000 characters of pure noise. Prefix the block once, or drop
  it entirely — the player just typed the command.
- **Group with blank lines.** Sections need visual separation. If the renderer has
  no blank-line helper, every call site hand-builds spacing and they drift.
- **Absolute time somewhere.** `3h ago` alone cannot be correlated with an
  incident report or a log line. Relative in the row, absolute on hover or in the
  detail view.

## Confirmation lines are prose, not a key=value dump

The line a mutation prints is the one the operator reads most often, and it is the
one most likely to be written as a machine record. `Rollback SUCCESS affected=318
planned=320 skipped=2 failed=0 compensated=0 repairRequired=0 batchId=17
closed=true` is nine fields, seven of them zero, on every single rollback. The eye
has no entry point because the first interesting token is ~90 characters in.

Rules for a result line:

- **Outcome first, in words.** Lead with what happened (`318 of 320 changes
  applied`), not with the status enum the code happens to use.
- **Print only non-zero counters.** Seven zeroes are not information; they are a
  schema leaking into chat. Show `skipped`/`failed`/`repairRequired` only when
  they are non-zero, and say what they mean in a clause, not as `key=value`.
- **Echo the query.** A result with no restatement of the filter cannot be
  correlated with anything later. One short line: the filter, the window.
- **Name the next action.** A preview ends with `apply`/`cancel`; an applied
  mutation ends with `undo`; a repair-required result points at the status view.
  Leaving the operator to infer the follow-up is the difference between a tool
  and a log file.
- **Do not share a shape across result kinds.** A `#count`, a `#preview` and a
  real mutation formatted by one method with one vocabulary makes a preview look
  like a success with different adjectives. Preview must be visually distinct.
- **State needs a lexical marker, not just a colour** — see colour-only encoding
  below — and it needs a glyph or a leading line so failure is visible at a
  glance in a scrolling log.

## Colour-only encoding is an accessibility bug

Conveying success/error purely through colour breaks for colour-blind users and
for anyone reading over a bright background where the colour washes out. Pair
every state colour with a word: `SUCCESS`, `PAUSED`, `FAILED`. The text is the
signal; the colour is reinforcement.

## Native affordances that ship unused

Minecraft gives you click and hover for free and this mod uses neither. Before
writing more text output, ask whether the interaction belongs in the chat line:

| Affordance | Replaces |
|---|---|
| `ClickEvent(SUGGEST_COMMAND)` on a coordinate | retyping `/vg tp world x y z` by hand |
| `ClickEvent(COPY_TO_CLIPBOARD)` on an item id | transcribing an id for a config edit |
| `HoverEvent(SHOW_TEXT)` | an absolute timestamp, a full NBT dump, a permission hint |

A printed value that the operator must copy by hand is an unfinished feature.
The same test applies to any identifier you print: if the natural next action is
to paste it somewhere, make it clickable.

## Status surfaces flood

`/vg status` renders 13 sections and 49 body lines — 62 chat lines, roughly three
screens of scroll, for one command. A diagnostic surface that scrolls the
operator's problem report off the screen defeats itself. Before adding a line to
a status render, ask whether it belongs behind a flag, in the log file, or in a
second subcommand. Default to the short view; make the long view explicit.

## Print-but-unusable

A value the operator is shown but cannot act on is worse than not printing it,
because it implies a capability that does not exist. This mod prints
`batchId=17` on every rollback and no subcommand accepts a batch id, so the one
identifier that would let staff inspect or reverse a specific operation is inert.
When a renderer adds an identifier to output, check in the same pass that some
command consumes it.

## Verification: compile and execute the renderer

These formatters depend on MC's `Component`, and loader cells have no test source
set, so you cannot add a unit test for them. That does **not** mean the output is
unverifiable — every formatter that returns `String` (or whose `Component` output
you can approximate) can be compiled standalone against `core` and **executed**,
which yields the literal bytes the player sees.

```bash
cd <repo> && mkdir -p /tmp/vgfmt
# Formatters that only touch core compile from sourcepath alone.
javac -d /tmp/vgfmt -sourcepath core/src/main/java \
  core/src/main/java/network/vonix/guardian/core/command/MutationOutcomeFormatter.java
# Anything reaching the engine needs gson + slf4j; take them from the Gradle cache.
CP=$(find ~/.gradle/caches -name 'gson-*.jar' -o -name 'slf4j-api-*.jar' | tr '\n' ':')
javac -cp "/tmp/vgfmt:$CP" -d /tmp/vgfmt -sourcepath core/src/main/java \
  core/src/main/java/network/vonix/guardian/core/rollback/RollbackPlan.java
```

Then construct the state and print it. This is how you answer "is this readable"
with evidence instead of opinion: paste the actual output beside the proposed
output and let the difference argue.

**Read the record signature before writing the probe.** Passing arguments in the
wrong order to a wide record constructor does not fail — it compiles if the types
line up, and silently produces `affected=0` while you believe you modelled 318.
A fabricated probe is worse than no probe: it manufactures confident evidence for
a defect that may not exist. Open the record, count the components, pass them in
the declared order, and sanity-check that the rendered numbers match what you
constructed before quoting them.

Also do this:

1. Compute the contrast table for any palette you touch.
2. Count fields carried vs fields rendered (see the dead-field rule in
   `lookup-pagination-and-dead-config.md`).
3. Read the assembled row as a player would: one line, does it answer
   who/what/where/when/quantity?
4. Confirm every printed identifier has a consumer.
5. Grep `ClickEvent`/`HoverEvent` in the repo. A bare zero on a chat-heavy mod is
   a finding: values the operator must retype are unfinished features.
