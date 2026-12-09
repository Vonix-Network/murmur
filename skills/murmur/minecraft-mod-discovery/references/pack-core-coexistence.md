# Deciding whether two core mods can share one pack

For the "build me a pack around <core mod A> and <core mod B>" case. Catalog metadata cannot
answer it; the jars can. Every probe below is read-only and runs in seconds.

Stage work in the profile scratch dir, not `/tmp`:

```bash
cd ~/.hermes/profiles/<profile>/cache/scratch && mkdir -p packcore && cd packcore
```

## 0. First decide whether they should share a pack at all

Everything below answers *"can these two cores coexist?"*. Ask the prior question first, because the
technical answer is usually **yes** and the product answer is often **no** — and a combined pack is
far more expensive to unwind after the gates than before.

A content core is not just a mob list. It carries opinions: which worldgen mod the biome gates assume,
where the rare/endgame creature spawns, what the progression spine is, and what the questline should
centre on. Two cores carrying *divergent* opinions do not merge — one of them gets mis-configured,
whatever the mixins do.

The check is cheap and it is the same one as §6, run per core and compared side by side:

```bash
# per core: which worldgen namespaces do its biome tags actually reference?
python3 - <<'PY'
import json, glob, os, collections
for f in sorted(glob.glob('A/data/<ns>/tags/worldgen/biome/*.json')):
    d = json.load(open(f)); vals = d.get('values', [])
    ids = [v if isinstance(v, str) else v.get('id') for v in vals]
    ns = {i.split(':')[0] for i in ids if not i.startswith('#')} - {'minecraft'}
    if ns: print(os.path.basename(f), sorted(ns))
PY
```

Then read each core's **spawn rules** (§5) for the same two facts: the dominant worldgen namespace, and
the dimension the progression-critical creature lives in.

**Split them into separate packs when they disagree on either.** Two cores whose biome gates are
majority-different worldgen mods, or whose endgame creature lives in different dimensions, cannot share
one worldgen choice or one chapter arc. One of them ends up with hand-authored spawn wiring for every
species, or with content that silently spawns nowhere.

Signals that the right answer is **two packs, one per core**:

- the cores' biome/spawn references point at different worldgen mods
- the signature creature sits in a different dimension in each
- the deep mechanic differs in kind (one is taming/bonding, the other is breeding/lineage) — each
  deserves its own progression spine rather than being rivalled in one book
- the pack concept is "a pack about <world A>" versus "a pack about <world B>", which reads better to
  players as two packs than as one that half-serves both

Two packs also survive a core's own churn better: a mod going stale or reworking its mechanic costs one
pack, not the whole project.

**If the owner has already chosen a combined pack**, put this comparison in front of them with the
numbers before running the gates — it is a scope decision they can only make once, and the earlier the
better. Do not treat "the mixins are compatible" as licence to skip it.

## 1. Pin both exact artifacts

Same rule as any single-mod review: a published file for the exact MC version + loader, not a
listing badge. Persist filename, version, date, size and sha512 before inspecting.

```bash
curl -s -H 'User-Agent: <profile> pack research' \
  "https://api.modrinth.com/v2/project/<slug>/version?game_versions=%5B%221.21.1%22%5D" \
  | python3 -c "import sys,json;v=json.load(sys.stdin)[0];f=v['files'][0];print(v['version_number'],f['filename'],f['size'],f['hashes']['sha512']);print(f['url'])"
```

CurseForge CDN: `edge.forgecdn.net` serves where `mediafilez.forgecdn.net` often 403s for the same
path. Try `edge` first, and treat a 111-byte XML `AccessDenied` body as a **host** problem, not a
deleted file.

## 2. Does a hard conflict exist? — mixin config presence

```bash
for j in A.jar B.jar; do echo "== $j"; unzip -p "$j" 'META-INF/neoforge.mods.toml' | grep -A2 '\[\[mixins\]\]'; done
```

A jar with **no** `[[mixins]]` table ships no bytecode patches at all. Two cores where one is
mixless cannot hard-conflict with each other's patches — that is the cheap green light, and it is
not the whole answer.

## 3. Does a soft conflict exist? — the METHOD-level mixin intersection

The overlap unit is the method, not the class. Both mods patching `Camera#setup` is a behavioural
tug-of-war that boots cleanly and only shows up when the player performs the action.

```python
import zipfile, re

def targets(jar):
    """{('net/minecraft/client/Camera','setup'), ...} for every mixin class in the jar."""
    z = zipfile.ZipFile(jar)
    out = set()
    for n in z.namelist():
        if not n.endswith('.class') or '/mixin/' not in n.lower():
            continue
        pool = [s.decode('latin-1') for s in re.findall(rb'[ -~]{4,}', z.read(n))]
        classes = {s[1:] for s in pool if s.startswith('Lnet/minecraft/') and s.endswith(';')}
        methods = {s for s in pool if re.fullmatch(r'[a-zA-Z][A-Za-z0-9_]{2,}', s)}
        # annotation strings: method = "setup"
        for i, s in enumerate(pool):
            if s == 'method' and i + 1 < len(pool):
                m = pool[i + 1]
                for c in classes:
                    out.add((c, m))
        out |= {(c, m) for c in classes for m in methods if m in
                ('setup', 'getPosition', 'setPosition', 'setRotation', 'turn',
                 'getViewVector', 'partialTick', 'move', 'render')}
    return out

a, b = targets('A.jar'), targets('B.jar')
for c, m in sorted(a & b):
    print('OVERLAP', c, m)
```

Any printed line is the interaction to test in a live client. Report it by name — "both patch the
flight camera rig, so mounting is the test" — and do not claim coexistence from a clean boot.

A method intersection is a *lead*, not a verdict, and it can be **cleared statically** without a live
run. Export the actually-woven class (`-Dmixin.debug.export=true`), then disassemble each handler and
check four things:

- each handler returns early on an `instanceof` guard
- the guarded types come from mutually exclusive hierarchies (one target object cannot satisfy both)
- neither mixin calls `CallbackInfo.cancel()` — neither suppresses the other, so injection order is
  irrelevant
- neither jar references the other's package root: `unzip -l A.jar | grep -c <B_package>` is 0 each way

All four together make the conflict structurally impossible. Anything less falls through to the
in-world ride test in `headless-forge-client-boot-gate`.

## 3b. Confirm the capability you are planning around actually exists

Marketing copy and changelogs describe features that may be half-landed. Before an authoring plan
depends on a mechanic, check it in the jar:

- **Absent at bytecode level is absent.** A `getBreedOffspring` whose whole body is `aconst_null;
  areturn` means the mod has no breeding, whatever the feature list says. `javap -p -c` on the method
  is the whole test.
- **Lang strings are not features.** Translation keys for `item.<ns>.dragon_egg.fresh` and
  `.tamed_lineage` can ship in a jar that registers no egg item at all — scaffolding for something not
  yet wired. Grep the registry class for the actual id before believing the lang file.
- **"Level N unlocks X" can describe an unreleased level.** If the changelog says a tier is "to be
  introduced in a future update", do not gate anything on reaching that tier: the ceiling is neither
  present nor stable. Gate on named capabilities that already exist instead.

## 4. Enumerate the duplicate content ledger

Display-name and registry overlap decide the player-facing confusion, not the conflict.

```python
import json, zipfile

def lang(jar, path):
    return json.loads(zipfile.ZipFile(jar).read(path))

a = lang('A.jar', 'assets/<ns>/lang/en_us.json')
b = lang('B.jar', 'assets/<ns>/lang/en_us.json')

shared = {v for k, v in a.items() if k.startswith('item.')} & \
         {v for k, v in b.items() if k.startswith('item.')}
print('shared display names:', sorted(shared))

ents = lambda d: sorted({k.split('.')[-1] for k in d if k.startswith('entity.')})
print('A entities:', ents(a))
print('B entities:', ents(b))
print('union:', len(set(ents(a)) | set(ents(b))), 'overlap:', len(set(ents(a)) & set(ents(b))))
```

Also compare keybinds (`key.<ns>.*`) — two mods binding the same physical key is a real conflict
players hit on day one, and it is invisible to every metadata scan.

Species expressed as `night_fury` in one mod and `nightfury` in the other will **not** intersect by
string equality. Normalize by stripping non-alphanumerics before comparing, or you will under-report
the ledger and ship a pack where two different creatures share a display name.

## 5. Is the content spawned where the questline assumes?

Read spawn rules as data. A rare creature hard-gated to one dimension cannot anchor a chapter set in
another.

```python
import json, glob, os
for f in sorted(glob.glob('A/data/<ns>/spawn/*.json')):
    d = json.load(open(f))
    when = d.get('when', [])
    print(f"{os.path.basename(f):<28}",
          [w.get('dimension') for w in when if 'dimension' in w],
          [w.get('world_age') for w in when if 'world_age' in w])
```

`world_age.min_days` entries are a **free progression ladder** the mod already implemented — read
them and build chapters on the existing gates rather than layering a second, competing one.

## 6. Which worldgen mod is actually wired?

A core mod's biome tags are the cheapest compatibility decision in the pack. Check which namespaces
its tags actually reference:

```python
import json, glob, os
for f in sorted(glob.glob('A/data/<ns>/tags/worldgen/biome/*.json')):
    vals = json.load(open(f)).get('values', [])
    ids = [v if isinstance(v, str) else v.get('id') for v in vals]
    mods = {i.split(':')[0] for i in ids if not i.startswith('#')} - {'minecraft'}
    if mods:
        print(os.path.basename(f), sorted(mods))
```

Modded biome entries usually carry `"required": false`, which means they are **conditionally applied
only if that worldgen mod is installed** — so the mod was authored against one biome mod and is inert
without it. Pick the worldgen mod whose namespace actually appears, and say how many tags depend on it.
A worldgen mod that appears in no tag gets no core-content spawns and needs hand-authored tags to
participate — a 20-file authoring job that is usually not worth it against the alternative.

**Check the spawn config too, because a mod may gate on TOML rather than tags — and the two can
disagree.** A core can ship biome-gated spawns as a generated config file
(`config/<ns>-spawns.toml`) instead of datapack tags, in which case tag analysis alone tells you
nothing about it. Count namespaces across the whole file:

```bash
python3 - <<'PY'
import re, collections
txt = open('config/<ns>-spawns.toml').read()
ns = collections.Counter(n for n, _ in re.findall(r'([a-z_]+):([a-z0-9_/]+)', txt))
for k, v in ns.most_common():
    print(f'{k:20s} {v}')
PY
```

A file whose entries are majority one worldgen mod is telling you that mod is a **hard pack
requirement**, and that the 45%-vanilla remainder is all the core content that will spawn without it.
Config-driven spawns are a *good* sign for a curated pack — one file to retarget, versus dozens of tag
files — so read the file before deciding the core cannot be re-pointed at your worldgen.

Also record the **dimension** of the progression-critical species from the same file. A core whose
signature creature is an End/Nether spawn reorders the pack's endgame even when every other chapter
reads Overworld-first.

## 7. Read the dependency cluster's version constraints together, not one at a time

"Latest of each" fails on clusters authored to be released together. Extract the declared ranges from
the jars rather than trusting the mod pages:

```bash
unzip -p lib.jar META-INF/neoforge.mods.toml | grep -E 'modId|versionRange'
```

Two failure shapes worth knowing:

- **A library's latest release can be older than what its consumers demand.** One consumer required
  `library >= X` while the newest *published* library on that branch was `X-1`; the library build that
  satisfies it shipped days later. Pin the version that satisfies the range, and check the tail of the
  changelog for hotfix notes — a library tagged as fixing "a bad dependency version in its own
  metadata" is the tell that this branch has been broken before.
- **A loader range with a closed upper bound is a silent death sentence.** A core mod declaring
  `versionRange="[21.1.0,21.2.0)"` does not merely fail on a 21.2 bump — it disappears from the pack
  with a dependency error far from the cause. Pin the loader minor version in the pack spec, not just
  "latest 1.21.1 NeoForge".

## 8. Write the pre-agreed fallback before the test

For a two-core architecture, state the fallback branch in the same breath as the plan: *if the
method-overlap test from step 3 fails, v1 ships core A only and core B becomes a v2 milestone.* Then
check whether the fallback is even achievable — if the capability the pack needs does not exist in
the remaining core, and the mod is ARR with no API, the fallback is a scope change, not a delay, and
the owner needs to know that now rather than after the test.
