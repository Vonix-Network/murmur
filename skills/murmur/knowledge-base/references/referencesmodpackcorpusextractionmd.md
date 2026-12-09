<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## references/modpack-corpus-extraction.md

Concrete mechanics for turning a downloaded Minecraft modpack into structured facts for a
knowledge base. Apply Rule 0b first — this file assumes you already know the target schema.

### 1. Get both artifacts; the server pack is not the corpus

The two files carry different things and neither is sufficient alone:

- **Server pack** — the datapack truth: `kubejs/data/`, quest/task JSON, configs, all jars.
  Data only.
- **Client pack** — the overrides, including `overrides/kubejs/assets/<ns>/lang/en_us.json`.
  This is where **all human-readable pack text lives**.

A server pack can reference thousands of localization keys and define **zero** of them. Merging
jar lang + client overrides is what makes the text resolve. Verify by counting:

```python
# build the string table, then
missing = referenced_keys - set(lang)
print(f"referenced={len(referenced_keys)} missing={len(missing)}")   # must be 0
```

### 2. CDN filename trap

The file listing displays `Pack-Name-1.0.zip` with spaces, but the CDN path is often
**hyphenated** (`Pack-Name-1.0.zip`). Probing the spaced name returns `403 AccessDenied` on a
file that exists. Do not conclude the client pack is unavailable — try the hyphenated form and
the `%20` form, and confirm with a ranged request (`-r 0-200`) expecting `206` before
downloading. A `403` with a tiny body is a filename mismatch, not a missing file.

Cross-check sizes against the listing; a client pack is typically a small manifest zip
describing ~180 files, not a copy of the server jar set.

### 3. Do not trust a "task" directory to contain only tasks

Quest/progression JSON trees routinely mix several record kinds under one path. Classify
before counting:

```python
pools  = {k: v for k, v in raw.items() if k.startswith("reward_pool/")}
nonq   = {k: v for k, v in raw.items() if k.startswith(("category/", "group/", "reward_pool/"))}
tasks  = {k: v for k, v in raw.items() if k not in nonq}
```

Category definitions, node groups and weighted reward tables are **not** quests. Counting
them as quests inflates the total and then produces "quests with no description" that are
really loot tables. Report the corrected count and say what you excluded.

### 4. Strip the id prefix or every edge looks broken

Record ids are usually relative to the record-type root (`computer/task/<chapter>/<name>.json`
→ id `<chapter>/<name>`). Keep the full path and every prerequisite resolves to nothing — a
false "461 dangling references" that looks like data corruption.

```python
def load_tree(pattern, strip=None):
    ...
    k = rel(f, base)
    if strip and k.startswith(strip):
        k = k[len(strip):]
```

Then assert the graph is actually sound: `0 dangling`, `0 cyclic`, and a non-zero max depth
across a real topological sort. **If max depth is 0, your ids are wrong, not the data.**

### 5. Localized text hides in per-object fields

Objective/step entries often carry their own `description` key holding a lang key, separate
from the item/target field. Dropping it loses ~95% of the human-readable instructions and
leaves bare registry ids. Always resolve, per entry:

- the record's `title` and `description`
- each objective's own `description` (the actual goal sentence)
- item/target ids → display names from the merged string table

Report coverage (`1798/1878 objectives carry goal text`) so a gap is visible rather than silent.

### 6. Rich-text markup must be stripped, not passed through

Pack prose embeds custom tags (`<yellow>…</>`, `<red>…</>`, `{item:ns:id, green:false}`).
Closers are frequently the generic `</>`, so a regex that only matches named closing tags
leaves litter in the output. Strip the generic closer first, then named tags; collapse the
resulting double spaces and dangling punctuation before the space left by a removed icon.

Resolve `{item:...}` to a display name **only when the sentence does not already name it** —
otherwise you emit "the Infinity Gauntlet Infinity Gauntlet".

### 7. Keep jar facts evidence-bound

For each jar read `META-INF/neoforge.mods.toml` (or `mods.toml`) **with a TOML parser, and
read identity only from the `[[mods]]` array**. A regex for `modId` takes whichever match
appears first, and the file also carries a `modId` per `[[dependencies.*]]` entry — which
published one mod under `modid: neoforge` and made a player's modloader question resolve to
a flower mod. Parse properly:

```python
import tomllib, zipfile
doc = tomllib.loads(zf.read("META-INF/neoforge.mods.toml").decode())
for m in doc.get("mods") or []:       # NOT doc.get("dependencies")
    yield m["modId"], m.get("version"), m.get("displayName"), m.get("description")
```

Four things this must also handle:

- **A jar can carry several mods.** One 140-jar pack held **141** distinct mod ids because a
  single jar shipped two. Keep every entry; surface a genuine duplicate-across-jars conflict
  rather than letting the last write win.
- **Nested jars** (`META-INF/jarjar/*.jar`) hold real mods — a Kotlin loader and a config
  library both live there. Unpack and parse them, and mark the page as nested.
- **A jar with no `mods.toml` is a structure/resource pack**, not a failure. Count them and
  say how many you excluded instead of inventing an id.
- **`version = "${file.jarVersion}"` is an unexpanded build placeholder.** Publishing it is a
  false version claim; emit "not recorded in the jar manifest".

Compute a page's pack relevance from the data (how many objectives/messages/articles
reference the namespace) instead of writing generic filler. Two traps when doing so:

- **One mod's content lives under other mods' namespaces.** Measured: 178 mob definitions
  for a single mod were stored as `data/<other-mod>/morph/mob/*.json`, so a per-namespace
  count attributed them to the wrong mods and reported the real one as untouched. Count the
  subtree pattern globally, not per namespace directory.
- **A "no references" claim must be true against several signals**, not one. Content can be
  referenced by task objectives, prose messages, archive text, and raw datapack files; a mod
  backed by all four still looked unused when only one was checked. And a hand-maintained
  blocklist of "internal" mods rots silently — a typo (`exclusionslib` for `exclusions_lib`)
  silently un-excluded a library. Derive the exclusion from absence of signal, not from a
  name list you typed.
