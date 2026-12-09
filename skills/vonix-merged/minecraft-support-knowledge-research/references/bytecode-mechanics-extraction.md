# Extracting game mechanics from mod bytecode

## When to Use

A pack's `.toml`/JSON configs and its questbook do not carry the numbers a support agent
needs — cooldowns, EP thresholds, spawn weights, per-spell magicule costs — because those
live in compiled config classes. This recovers them without a decompiler, without an
external service, and without guessing.

Deliberately scoped: run this only over jars already identified as related to the target
system. A sweep of every jar in the pack is slow and produces mostly noise, so start with
the preflight below and escalate only if it proves insufficient.

## Scope first — cheap preflight, not a full sweep

Before touching bytecode, answer "which mods are even related" from the inventory you
already have. One SQL query beats a jar crawl:

```sql
SELECT mod_name, metadata->>'display_name', version_hint
  FROM velt_mod_inventory
 WHERE mc_server_id = '<uuid>'
   AND (mod_name ~* 'tensura|manascore|slime|greatsage|^tr_|^tno_'
        OR metadata->>'display_name' ~* 'tensura|slime|great sage')
 ORDER BY mod_name;
```

A name/id preflight **under-reports**. Addons that depend on a system without saying so in
their id are the norm, not the exception. Confirm membership from content, cheapest
signals first:

| tier | test | cost |
|---|---|---|
| A | `modId = "<base>"` in `META-INF/neoforge.mods.toml` | one read |
| B | `[[dependencies.<self>]]` names a family modId | one read |
| C | owns a family namespace, or ships `data/<base>/*` overrides | namelist |
| D | a `.class` file contains the family string (soft coupling) | per-class read |
| E | data JSON references family ids | per-file read |

Tier D is what a name-based list misses entirely. Mixin-heavy addons frequently declare no
dependency at all and simply import `io.github.…<base>.*` at compile time.

## Read the constant pool — no decompiler needed

A `.class` constant pool holds every literal: registry ids, translation keys, numeric
thresholds. Layout:

```
magic(4)=CAFEBABE minor(2) major(2) cp_count(2) then cp_count-1 entries
```

Per entry: 1-byte tag, then a tag-dependent body. Parse forward and stop on the first
unknown tag — never try to skip it blind, or the cursor desynchronises and every later
string is garbage.

tag 1 = Utf8          -> length(2) + bytes            (the useful one)
tag 3 = Integer       -> 4 bytes
    4 = Float         -> 4 bytes
    5 = Long          -> 8 bytes, occupies TWO slots
    6 = Double        -> 8 bytes, occupies TWO slots
    7/8/16/19/20      -> 2-byte refs
    9/10/11/12/17/18  -> 4 bytes
    15                -> 3 bytes

**A long/double consumes two constant-pool indices.** Forgetting the extra `n += 1` shifts
every subsequent index and makes `ldc` resolve to the wrong constant — silent value errors,
not crashes.

### Filtering: pool entries are mostly compiler furniture

Keep only what a mechanic could be. Drop `Code`, `LineNumberTable`, `SourceFile`,
`InnerClasses`, `Signature`, `<init>`/`<clinit>`, `get`/`set`/`equals`/`hashCode`, and
anything under `java/`, `net/minecraft/`, `com/mojang/`, `org/jetbrains/`. An unfiltered
dump is unreadable and hides the signal.

## Pair field names with values (the part that matters)

A bare list of numbers answers nothing. Config classes initialise fields in `<clinit>` as
`ldc → putstatic`, so decoding just those opcodes recovers `magiculeCost = 500.0`.

1. Walk `methods` → `Code` attribute → bytecode bytes (skip all other attributes by their
   declared length; do not assume ordering).
2. Interpret only what loads or stores:
   - `ldc` (18) 1-byte index, `ldc_w` (19) / `ldc2_w` (20) 2-byte index
   - `putstatic` (179) / `putfield` (181) 2-byte fieldref
   - `bipush` (16) 1 signed byte, `sipush` (17) 2 signed bytes
   - anything else advances the cursor by its fixed length
3. Track the last loaded constant; on `put*`, bind it to the resolved field name.
4. Resolve `fieldref → name_and_type → utf8` through the pool.

`wide` (196), `tableswitch` (170) and `lookupswitch` (171) have variable/fixed-padding
encodings — **stop the function** on those rather than guessing a length. You lose a few
values in that method and keep every value in the next one correct.

Measured yield on one pack: 4,412 field→value pairs across 873 config classes, including
`castTime 100 → 60 mastered`, `magiculeCost 500.0`, `cooldown 600 → 300 mastered`.

## Registry ids exist in FOUR places, not one

This is the trap that makes a correct extraction look wrong. An id a quest references may
have no string anywhere in bytecode:

1. **Constant pool** — path-derived ids like `<ns>:<snake_case(ClassName)>` are built at
   runtime by string concatenation, so the full id is never a literal.
2. **`data/**` tag & registry JSON** — `data/<mod>/tags/manascore_race/**` holds race ids
   as plain strings. A pool-only scan reports every one of them missing.
3. **Class-name derivation** — `RimefangDrakeRace.class` ⇒ `mysticism:rimefang_drake`;
   `RonovaSkill.class` ⇒ `tensuramoreskills:ronova`. Reconstruct by stripping the
   `Race`/`Skill` suffix and snake-casing.
4. **Adjacent-capital spellings** — `RimefangDrake` and `RimeFangDrake` both occur in real
   packs. Emit BOTH snake-casings rather than picking one.

**Verify the instrument before publishing a count.** A validator scanning only source 1
reported 330 "quest references an id that does not exist" findings; after adding sources
2–4 the true number was **zero**. A discrepancy count is a reading from your scanner, not a
fact about the corpus — when a scan flags hundreds of items, assume the scanner is blind
before assuming the data is broken, and prove it by printing the ids it failed on and
grepping the jars for them directly.

## Precedence: TOML override > compiled default > quest text

Code authority is **two tiers, and the compiled default is the weaker one**. A config class
supplies the number the mod ships with; the pack's `config/**/*.toml` **overrides it at
runtime**. So:

| question | authority |
|---|---|
| what is X set to **on this server** | the pack's TOML, when a key exists |
| what does X cost / require by default | the compiled config class |
| what to do, and in what order | the questbook |
| which ids exist | constant pool + data files + class derivation |

**Publishing a compiled default as a server fact is a correctness bug, not a rounding
choice.** Measured on one pack: of 7,804 TOML keys with a matching compiled field, **1,266
(16.2%) differed** — page text said one number while the server ran another. Always run the
comparison before shipping defaults:

1. Load compiled `field → {values}` from the bytecode extraction.
2. Load every numeric TOML row.
3. Match on the **key's last segment** (the leaf field name) and compare numerically.
4. Patch pages only for fields that diverge; leave the rest alone, and say the count you
   found — "0 differ" and "1,266 differ" are both publishable answers, a guess is not.

Rows with **no** compiled counterpart are not comparable — they are pack-only settings, and
for a third-party mod with no page they are correctly out of scope rather than a gap.

### Attaching an override to the page that owns it

The key shape decides the owner: `<owner>.<section>.<field>` (`witch_of_vainglory.costs.
realityChangeCost`). Match on the **first** segment to an entity/unlock page. Do **not**
try to map the config FILE to a class — these TOMLs aggregate every ability or every race
of a mod into one file, so a filename heuristic matched 30 of 1,266 rows and a stem-based
one matched 3. Deriving the owner from the key matched 265 (the remainder were third-party
mods with no page, correctly skipped).

**Round before writing a float.** A TOML float round-trips through Java as
`0.30000001192092896`; that is internal precision, not a value to quote a player. Emit
`int` when integral, else `round(x, 3)`.

### Quest text versus code

Published quest text is often procedural and rarely quantitative — measure before assuming
a conflict exists, because "the quest disagrees with the code" is frequently "the quest
never stated a number". Where they genuinely disagree, answer from the code and record the
divergence rather than silently preferring either.

## Deliverable shape a QA consumer can actually use

- **Size to the reader's cap, not to the category.** One document per category is the
  wrong unit on its own: splitting into skills/magic/races/mobs/barriers/config still left
  **8 of 12 files over a 10,000-char read cap** (one category reached 214 KB, 21× the cap),
  so a reader received ~5% of a file and the value was usually in the discarded part.
  Measure the produced files against the cap and split again until every one fits; per-entry
  chunks at ~4,000 chars are the measured sweet spot. A category document is fine as a
  human reference — it is not the unit a tool should read.
- **A stable anchor per entry** — `<a id="mod-classname-entry"></a>` immediately above the
  heading, so an answer can cite `<doc>.md#<anchor>` and land on the exact row.
- **Each entry states its source class and jar.** Without that the value is unfalsifiable.
- **An `index.json` of every anchor**, and a front page stating the precedence rules and a
  worked citation example.
- **Verify anchors and cross-links programmatically** before handing over: count anchors
  against the index, and resolve every `](doc.md#anchor)` to a real `id=` in the target.
  Headings without anchors are links that silently 404 — add the anchor to section
  headings too, not just entries.
