# FTB Quests progression extraction (SNBT → readable markdown)

**When:** operator wants "what do I do next" / "when do I unlock mod X" / progression &
tech-tree coverage for a pack. This is the highest-value gap the jars CANNOT fill —
pack-authored questbook progression exists only in the pack's SNBT files, not in any jar
registry. Distinct from jar-extract (metadata/recipes) and enriched-mod-pages (web research).

**First confirm the pack uses FTB Quests at all.** If there is no
`config/ftbquests/quests/`, check for a JSON engine under `kubejs/data/**/computer/task/`
and read `datapack-json-quest-engines.md` instead — a missing FTB tree means "wrong engine",
not "no quests".

## Find the files ON THE BOX first — never pull 600KB SNBT into context

Quest chapter files are almost always already local. Do **not** `read_file` them through
the panel (each chapter is 10-50KB; a questbook is 200KB-2.8MB — this blows up context for
zero benefit). The parser runs entirely on the box; raw SNBT never enters the window.

```bash
# live volumes
find /var/lib/pterodactyl/volumes -type d -path '*ftbquests/quests/chapters' 2>/dev/null
# canonical staging trees (usually the most complete / offline-safe copy)
find /root/staging -type d -path '*ftbquests/quests/chapters' 2>/dev/null | \
  while read d; do echo "$(ls "$d"/*.snbt 2>/dev/null | wc -l)  $d"; done
# other engines to check too:
find /var/lib/pterodactyl/volumes -type d -iname 'heracles' 2>/dev/null   # Heracles quests
```
Prefer the newest staging copy per pack (`stat -c '%y'`); dedup packs that have several
staging dirs (e.g. `linggango-6.5.2/6.5.3`, `ftb-architects-exodus` vs `-update-<n>`).

## Reality-check the "6/8 packs run FTB Quests" assumption

That estimate was WRONG this pass — only 3 packs actually ship an on-box questbook:
Linggango (107 chapters, ~79k words), FTB Architects Exodus (13, ~25k), FTB StoneBlock 4
(22, ~3k). The others don't ship FTB Quests chapters. Always COUNT chapter dirs on the box
before scoping a progression-extraction wave; don't trust a prior coverage estimate.

## The parser: `scripts/extract_quests_snbt.py`

Usage: `python3 extract_quests_snbt.py <chapters_dir> <out_dir> "<Pack Name>"`
Output: one `<chapter>.md` per chapter + `_index.json`, plus a JSON summary to stdout
(`{pack, chapters_written, total_quests}` — pipe to `tail`, do NOT wrap in an inline
`python3 -c '...'` formatter inside a bash heredoc/for-loop: nested quote escaping breaks
and you get a SyntaxError, not parser output).

### The one hard bug that matters: raw-text-component JSON

SNBT quest `description[]` / `title` values frequently embed Minecraft raw-text-component
JSON — either an object `{"text":"...","color":"gold","clickEvent":{...}}` or an array
`["", {"text":"Consuming ","italic":true}, {"text":"Hel's","color":"rainbow"}, ...]`.
A naive regex collapse (`\{"text":\s*"([^"]*)".*?\}`) FAILS on these — nested `extra`,
arrays, and click/hover events leak raw JSON into the markdown, which then poisons the wiki
and surfaces as garbage to players.

**Fix = a recursive component flattener** (`_flatten_component`), not regex:
- `str` → itself; `list` → concat of flattened children; `dict` → `text` + recurse `extra`
- drop pure interactive buttons: `{"text":"Replay Scroll", clickEvent:{run_command}}` → ""
- undo SNBT over-escaping (`\"`→`"`) BEFORE `json.loads`, so embedded JSON parses
- fallback: if the whole value isn't valid JSON, greedily `json.loads` any `[...]`/`{...}`
  blob found and flatten it
- escaped ampersand artifacts: `\&\` / `\\&\\` → `&` via `re.sub(r"\\+&\\*", "&", t)`

Verify zero leaks after any parser change:
```bash
grep -rl '{"text"\|clickEvent\|"color":\|\\&\\' /opt/veltsupport/research/enriched/quests/ | wc -l   # want 0
grep -rh '&\\' /opt/veltsupport/research/enriched/quests/ | wc -l                                     # want 0
```

### Chapter title bug (already fixed, keep in mind)

Chapter `title:` sits at brace-depth 1 (file scope), NOT the last `title:` in the file (that's
the last quest's title). The parser scans for `title:` at depth==1; default = filename.

## ENCRYPTED questbooks: the `LGQ1:` envelope (solved)

Some packs ship their whole questbook ENCRYPTED, and every plaintext technique above then
returns zero quests while looking healthy. Detection is one line: read the first bytes of
any chapter file.

```bash
head -c 60 /path/.../config/ftbquests/quests/chapters/<any>.snbt   # -> LGQ1:<base64…>
```

Measured on Linggango 6.6.5b4: **all 175 files** carried `LGQ1:` — `chapters/`,
`data.snbt`, `chapter_groups.snbt` AND `reward_tables/`. `grep` for any item or quest name
across that tree returns nothing, which reads as "this pack has no quests" and is wrong.
Do not report absence until you have checked the magic bytes.

**Recovery: call the pack's own decryptor, never reimplement it.** The encryptor ships in
one of the pack's jars, so the key is local:

1. Find the class by scanning jars for the literal magic:
   `python3 - <<'PY'` walking `mods/*.jar`, reading `*.class` entries, testing `b"LGQ1" in data`.
   Measured hit: `linggango_tweaks-5.85.jar` →
   `com/misanthropy/linggango/linggango_tweaks/questguard/QuestCrypt.class`, whose public
   API is `static List<String> decrypt(List<String>)` and `static boolean looksEncrypted(List<String>)`.
2. Compile a 30-line driver against that jar and run it. Classpath separator is `;` on
   Windows, `:` on Linux:

```java
import com.misanthropy.linggango.linggango_tweaks.questguard.QuestCrypt;
// read each .snbt as lines -> QuestCrypt.decrypt(lines) -> write plaintext, mirroring the tree
```
```bash
javac -cp "<pack>/mods/linggango_tweaks-5.85.jar" -d . Dec.java
java -cp ".;<pack>/mods/linggango_tweaks-5.85.jar" Dec <quests dir> <out dir>
#  files=175 decrypted=175 failed=0
```
3. Verify it is real plaintext before parsing: `head -c 200 <out>/chapters/<one>.snbt` must
   show `id: "…"`, `title:`, `quests: [`, and a `grep` for a known item must hit.

Then the normal SNBT path applies. Yielding for Linggango: 4,615 quests / 139 chapters /
34 reward tables, extracted to rows of
`(quest_id, quest_title, chapter, role=task|reward|reward_table, item_id, count)` by
brace-matching each depth-1 quest object and then regexing `item:\s*"ns:path"` inside the
`tasks:`/`rewards:` sub-arrays.

Reusable lesson: **when a data file looks binary or opaque, grep the pack's jars for its
magic string.** Packs that encrypt progression still need to decrypt it at runtime, so the
decryptor and its key are inside the shipped content. That turns "unanswerable" into
"already answered by the pack" — and it is the difference between an agent that can name
the quest chapter for an item and one that hedges.

## What's high vs low value in a questbook

- `outline.snbt` (or the pack's equivalent path chapter) = the **progression backbone**:
  realm/stage order + per-stage mod unlocks (e.g. Architects: Helheim→Niflheim→Jotunheim→
  Muspelheim→Midgard→Asgard, with Blood Magic T3 unlocked in Niflheim, AE2/Thermal/EnderIO/
  Powah in Jotunheim). This is the gold for "when do I unlock X" — prioritize it.
- Replayable lore-scroll chapters (`allfather_wisdom`-style, mostly `checkmark` tasks with no
  gating) = low value; don't over-index on them.

## Output + ownership

Land under `/opt/veltsupport/research/enriched/quests/<pack>/<chapter>.md`, then
`chown -R veltsupport:veltsupport`. Next step is UPSERT into `velt_wiki_articles` keyed to
the correct `related_mc_server_id` per pack (see main SKILL.md seeding gotchas — no
`is_public`, unique `(tenant_id, slug)`, pack-scoped slugs).
