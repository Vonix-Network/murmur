# Modpack source recovery and datapack-driven feature gates

Two related problems: the build tree is gone and only the shipped artifact survives; and a datapack feature
ships files that never register at runtime.

## A shipped `.mrpack` IS the recoverable source

A Modrinth `.mrpack` is a zip holding `modrinth.index.json`, `icon.png`, and the full `overrides/` tree. That is
everything the pack authored: quest chapters, datapacks, configs, pack metadata. Rebuild a working source tree
from the artifact instead of rebuilding the pack from memory:

```python
import zipfile, os
with zipfile.ZipFile('pack.mrpack') as z:
    for n in z.namelist():
        if n.startswith('overrides/'):
            z.extract(n, ws)
        elif n == 'modrinth.index.json':
            os.makedirs('modpack', exist_ok=True)
            open('modpack/modrinth.index.json', 'wb').write(z.read(n))
        elif n == 'icon.png':
            open('icon.png', 'wb').write(z.read(n))
```

Then re-fetch the pinned jars and verify them, because the index carries `hashes.sha1` for every file:

```python
for f in index['files']:
    dest = os.path.join('vendor/mods', os.path.basename(f['path']))
    urllib.request.urlretrieve(f['downloads'][0], dest)
    assert hashlib.sha1(open(dest,'rb').read()).hexdigest() == f['hashes']['sha1']
```

Index fields worth reading before designing anything:

- `dependencies` — exact `minecraft` and loader versions; the pack's runtime is not negotiable.
- `env` (`client`/`server` = `required` | `unsupported`) — this is what a dedicated server stage must filter on.
  A pack with 55 jars commonly has ~9 client-only (Embeddium, ImmediatelyFast, Xaero, EntityCulling, EMI).
- `fileSize` and `downloads` — cheap preflight for a full-server download (a 55-mod pack is ~130 MB).

A CurseForge manifest zip is the weaker sibling: `manifest.json` plus `overrides/`, with project/file pairs
instead of direct URLs. Same recovery, different download loop.

## Recover from a lost/hollowed archive tree, do not trust it

A cloud-synced archive (for example a Google Drive mount of an old WSL tree) can preserve directory skeletons
and a few root files while every content file is gone — `find` returns 3 files and `du` shows size only via a
sibling binary blob. Prove recoverability before planning work off it: `find <tree> -type f | wc -l` and
`du -sh` per subdirectory. Directory presence is not content presence. If the tree is hollow, fall back to the
artifact recovery above and say so explicitly, because the artifact is authoritative where the tree is not.

## Datapack-driven features: path and schema come from the MOD, not the pack author

A mod that loads JSON from a datapack does so through a `SimpleJsonResourceReloadListener` subclass, and the
directory it scans is a string constant in that class. Read it instead of guessing:

```bash
python - <<'PY'
import zipfile
z = zipfile.ZipFile('mods/somecamera-1.21.1-1.0.1.jar')
data = z.read('com/example/mod/cutscene/CutsceneJsonLoader.class')
print([s for s in bytes(data).decode('latin-1').split('\x00') if '/' in s and len(s) < 60])
PY
```

Worked example — Director's Camera (mod id `directorscamera`, 1.21.1, NeoForge):

- `CutsceneJsonLoader extends SimpleJsonResourceReloadListener` constructed with `directorscamera/cutscenes`,
  so files must live at `data/<namespace>/directorscamera/cutscenes/<name>.json`. A pack that ships
  `data/<ns>/cutscenes/` loads **zero** scenes while every file exists and every reference looks correct.
- The registry keys scenes by resource location; the command surface is `directorscamera play <id> [players]`,
  plus `stop`, `playanchored`, `save`, `load`, and anchor item subcommands.
- The loader logs `Loaded {} cutscene definitions` — that count is the gate. Author N scenes, require N.
- Scene JSON shape read from the loader: `duration`, `curve`, `easing`/`timeEasing`/`lookEasing`, `stopMode`,
  `skippable`, `startFromPlayer`, `endAtPlayer`, `frame`, `keyframes`, `screenEffects`, `sounds`, `path`,
  `actions`/`command` callbacks. Scenes authored blind (points outside the world, wrong enum case) can still
  fail to load or look wrong; schema validity is not visual validity.

## Gates for this class

1. Static: every datapack JSON sits at the loader's real path, parses, and carries the loader's key set; every
   `.mcfunction` reference (`function`, `schedule`, `execute ... run function`) resolves to an existing file;
   every quest/chapter SNBT parses with unique IDs and resolving dependencies.
2. Runtime: dedicated server boot with the index's server-supported mods only, then read the owning mod's own
   count line from `logs/latest.log`. File presence, a clean `Done (…)`, and a stopped server prove nothing about
   registration.
3. Artifact: repackage from the fixed tree with a bumped `versionId`, recompute sha256, and keep the previous
   version's artifacts untouched for diffing.

## Quest-book quality bar

A generated FTB Quests book is usually a scaffold: many entries, most tasks `type: "checkmark"` (tick the box,
no gameplay gate). Real content means task types the pinned FTB Quests genuinely supports (item, xp, kill, stat,
advancement, dimension, structure), every referenced ID proven from the pack's own jars
(`assets/<ns>/lang/en_us.json`, registries, the mod's `data/` tree), dependencies forming a readable graph with
no orphans or cycles, and rewards that fire the story beats. Read the task/reward schema from the pinned
`ftb-quests-neoforge-*.jar` rather than imitating whatever the old chapters contain.
