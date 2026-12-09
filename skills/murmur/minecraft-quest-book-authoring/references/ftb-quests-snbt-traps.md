# FTB Quests SNBT: the two id/task traps

Both traps are silent. The pack boots, the log says the quests loaded, and the
content is still wrong. Check them whenever a pack authors quests by hand rather
than through the in-game editor.

## Trap 1 — object ids must fit a signed 64-bit long

FTB Quests stores every object id as a Java `long` and reads it with
`Long.parseLong(hex, 16)`. A 16-hex-digit id whose **first digit is 8-F** exceeds
`Long.MAX_VALUE`. The parse throws, and FTB does not fail the load: it silently
mints a fresh random id for that object.

Symptoms:

- Quest dependencies break; chains show as unlinked or unreachable.
- Every boot rewrites the chapter files under `config/ftbquests/quests/`.
- The server log still reports the correct quest count, so nothing looks wrong.

Any human-readable id scheme that starts with a letter above `7` is affected —
`B100000000000101` is the natural first pick and is always wrong.

Safe range is `0000000000000000`–`7FFFFFFFFFFFFFFF`. Keep the first digit in
`0`-`7`. `0000000000000001` is a sentinel FTB regenerates regardless; do not
assign it.

Prove preservation rather than assuming it: compare the shipped ids against the
ids in the runtime tree after a boot.

```python
import re, glob
ship = set()
for f in glob.glob('pack-source/overrides/config/ftbquests/quests/chapters/*.snbt'):
    ship.update(re.findall(r'\bid:\s*"([0-9A-F]{16})"', open(f, encoding='utf-8').read()))
run = set()
for f in glob.glob('runtime/server/config/ftbquests/quests/chapters/*.snbt'):
    run.update(re.findall(r'\bid:\s*"([0-9A-F]{16})"', open(f, encoding='utf-8').read()))
print(len(ship & run), '/', len(ship))
```

Expect ~100%. 352/505 means the id scheme is broken, not that the pack is fine.

## Trap 2 — `command` is a reward type, never a task type

`TaskTypes` registers: checkmark, item, advancement, observation, dimension, kill,
structure, biome, location, stat, xp, fluid, energy, gamestage, custom.
`command` is **not** among them. `RewardTypes` does register `command`.

A quest carrying `type: "command"` in its `tasks` array can never be completed —
no TaskType resolves, so progress never advances and the attached cutscene never
plays. The quest is permanently stuck and blocks everything depending on it.

When a command is a *consequence* of finishing a quest (a cutscene, a function
call), it belongs in `rewards`. Move the object between the two arrays and keep
its `id`, `command` and `permission_level` fields; the serialized shape is the
same.

If the command was the quest's only task, the quest needs a real completion
condition first. Do not substitute `checkmark` — a well-built gate bans it because
it is a free click, not gameplay. Use an `item`, `advancement`, `observation` or
`dimension` task that describes what the player actually did.

## Editing discipline

These files are ~500 objects deep with nested lists of compounds. Text surgery
reliably corrupts them, and a partially edited file still parses far enough to
look plausible.

Do parse → mutate → serialize. A minimal writer is ~70 lines (see
`references/snbt-writer.md`). Validate the writer by round-tripping every file
before trusting it:

```python
assert Parser(dumps(Parser(text).parse())).parse() == Parser(text).parse()
```

Always take a backup of the quests tree before a transform, and re-run the static
gate afterwards. Restoring from a previously built `.mrpack` is the reliable
rollback when a transform goes wrong.

## Gate defects are not data defects

The static gate can be wrong in ways that look like content failures. Two seen:

- An SNBT reader that rejects commas. FTB Quests writes them itself, so the
  reader must accept a comma after any value in a compound or list.
- A hardcoded chapter count that lags the real book.

Before "fixing" quest data to satisfy a gate, check whether the dedicated-server
log already proves the data loads (`Loaded N chapter groups, M chapters, K quests`).
If it does, the gate is the bug.
