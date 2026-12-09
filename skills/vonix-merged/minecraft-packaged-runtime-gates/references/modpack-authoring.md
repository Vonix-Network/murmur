# Modpack authoring — curated set, dependency closure, artifacts

Use when a pack is being built or re-based rather than merely repaired: choosing the mod list, swapping the
anchor mod, adding a companion mod, or packaging release artifacts.

## The inherited index is a candidate pool, not a baseline

When the owner says the mod list is ours to build, treat the previous `modrinth.index.json` as (a) a source of
already-resolved pins and (b) a list of mods to re-judge. Every mod in the final set needs a recorded reason:

| field | why it is required |
|---|---|
| role | one line — what job it does in this pack |
| player-visible effect | what the player actually notices; no entry survives on "it was already there" |
| exact version | resolved from live metadata, never transcribed from a memory or a screenshot |
| `env` flags | `client: required` + `server: unsupported` on client-only jars, so the dedicated-server stage filters them |
| pin source + hash | sha1/sha512 and `fileSize` from the provider API record that proves the file exists for this MC/loader |

Write the decision into `docs/MODSET.md` with a `DROPPED` table (mod · why removed). A pack rebuild that
quietly inherits the old list reproduces the old pack's blind spots: the roles that matter for the genre are the
ones nobody remembered to add.

## Required-dependency closure — the pack that cannot load at all

A pack can pin the anchor mod perfectly and still be unloadable, because the anchor declares dependencies the
index never satisfied. Diff them before building anything:

```python
import zipfile, re, json
idx = json.load(open('pack-source/modpack/modrinth.index.json'))
names = {f['path'].split('/')[-1] for f in idx['files']}
toml = zipfile.ZipFile('vendor/<anchor>.jar').read('META-INF/neoforge.mods.toml').decode()
# parse the [[dependencies.<modid>]] blocks; do not rely on one fragile regex over the whole file
```

For each `required` entry assert a jar in the index provides it (or that it is the loader/Minecraft itself).
Real case: Dragons of Berk 1.21.1-1.1.4 requires **`geckolib` `[4.7,5.0)`**; a 55-mod inherited index contained no
GeckoLib, so the pack as inherited could not boot at all, and no amount of quest or datapack work would have
shown it. Read the **range**, not just the name: the right mod at a version outside the declared range fails the
same way.

## Check for an existing variant/skin system before writing a loader

Before proposing a companion "variant loader", grep the anchor jar for the concept. Mature creature mods already
ship one:

```bash
python -c "import zipfile;z=zipfile.ZipFile('anchor.jar');print([n for n in z.namelist() if any(k in n for k in ('Skin','Variant','Morph','Pack'))])"
```

Worked example (Dragons of Berk 1.1.4): `DragonSkinRegistry`, `SkinConfigParser`, `DragonSkinConfig`,
`DragonSkinPack`, `DragonSkinPackSource`, `ClientSkinTextures`, `MessageSyncSkins` implement a fully data-driven
skin system — custom PNGs under `config/<modid>/skins/<species>/<name>.png`, entries in the mod's skins config as
`index | weight | name`, indices below 1000 reserved for the mod's own skins, weight 0–100 where a rarer skin also
raises the feeds needed to tame. So the contribution is a variant **pack** authored to that contract, not a
competing loader. Read the config file name out of the mod at runtime (generate it once in a server gate) instead
of assuming `<modid>-skins.toml`.

Where the anchor's system is **textures only** (no stats, geometry, spawn conditions or breeding), the honest
answer is a companion mod that adds the missing layer and *uses* the anchor's skin contract for looks — not a
second skin system. Data-driven design that survives upstream updates: `FinalizeSpawnEvent` for weighted
assignment, a serialized attachment for the variant id, vanilla attributes (including `Attributes.SCALE`) for
stats, the child-spawn event for breeding inheritance, biome modifiers for spawn plans. Zero mixins into the
anchor, zero compile-time dependency on it.

## Companion mods: what to build and where the boundary is

When the pack needs behaviour no existing mod provides (onboarding overlay, presentation/HUD triggers, utility
items, an original endgame creature), the answer is our own mod, not a mixin into someone else's ARR code:

- own modId, own assets, soft runtime dependency on the anchor (`optional` in `neoforge.mods.toml`, guarded code
  paths), so the pack still loads if the anchor is absent later;
- NeoForge 1.21.1 toolchain: `NeoForgeMDKs/MDK-1.21.1-ModDevGradle` (the maven repo carries the installer, not the
  MDK zip — `neoforge-<ver>-mdk.zip` under `/releases/net/neoforged/neoforge/<ver>/` 404s);
- models are portable JSON (`.bbmodel`, GeckoLib `.geo.json` / `.animation.json`), so they can be authored as files
  and hand-edited in Blockbench later — a Blockbench install is not a build prerequisite. **But an LLM writing raw
  cube coordinates blind produces silhouettes that read as slabs.** If a creature model has to look good, either
  author it with Blockbench in the loop or derive the endgame encounter from an existing well-rigged creature
  (scale + stats + phases through the variant layer) instead of shipping a new mesh. Always require orthographic
  renders (front / side / three-quarter) from the actual geometry before any review; a model reviewed from prose
  has not been reviewed;
- prove the toolchain by compiling the untouched template to a JAR *before* dispatching any mod work.

## Publishable-only assets (owner standing rule)

Ship only what is publishable as-is. A palette shift, recolour, or trace of another author's texture/model/sound is
a derivative work and is not publishable even when a host tolerates it. Author art from scratch or omit the asset;
do not stage "local-only" variants in the workspace that a later packaging step can pick up. Third-party mod jars
are referenced by project/file id and never redistributed inside our artifacts.

## Boot gate strictness — a pack that logs ERRORs is not a PASS

A pack gate that only asserts "server reached `Done`" will pass a pack whose own libraries are complaining. Fail
the gate on any of these unless the line is on a documented allowlist:

- any `ERROR` or `FATAL` log line whose logger is not explicitly allowed;
- `Couldn't load … metadata`, `Unknown resource condition key`;
- `Fabric API detected` (Moonlight and friends raise this as ERROR);
- `Failed to load …`, `Missing or unsupported mandatory dependency`, `Error loading class` for a class we expect.

`docs/GATE-ALLOWLIST.md` must justify each entry in one line, and the gate needs its own self-test
(`tools/gate_selftest.py`) that feeds it a known-bad staged jar and asserts it fails — otherwise a matcher bug is
indistinguishable from a clean pack. Two matcher bugs are common: a line-oriented regex that misses the
`There are N data pack(s) enabled:` shape, and an exemption pattern that assumes several ids share one line.

### The Fabric-surface trap, and how to attribute it correctly

A `Fabric API detected` ERROR fires on `ModList.get().isLoaded("fabric_api")`, and the jar that satisfies it is
**not necessarily the mod whose name looks fabric-ish**. Forgified Fabric API declares `modId = "fabric_api"` as a
mandatory dependency on behalf of a ported mod — so trace *which* staged jar declares it rather than guessing:

```python
import zipfile, glob, os
for p in glob.glob('runtime/server/mods/*.jar'):
    z = zipfile.ZipFile(p); n = z.namelist()
    for meta in ('META-INF/neoforge.mods.toml', 'META-INF/mods.toml'):
        if meta in n:
            t = z.read(meta).decode('utf-8', 'replace')
            if 'fabric_api' in t:
                print(os.path.basename(p), '-> declares/requires fabric_api')
    if 'fabric.mod.json' in n:
        print(os.path.basename(p), '-> ships fabric.mod.json')
```

Two filename traps, both real:

- A jar named `something-fabric-neoforge` can be a **native** NeoForge mod (`modLoader="javafml"`, zero
  `net/fabricmc` classes); its author simply kept the word in the filename. Settle it from the descriptor and the
  class listing, never the name.
- A jar with a `fabric.mod.json` can still be a pure datapack (null entrypoints, no classes). Same rule.

Prefer replacing the ported mod with a **native NeoForge port** (often a different project with the same mod id
and a different name) and dropping Forgified entirely; then re-prove the pack boots with zero ERROR and zero
FATAL lines.

### Prove a resource overlay actually applies — poison it

`Couldn't load fabric:overlays metadata` does not automatically mean the mod is broken; it can mean a *Fabric
serializer* is present and failing to read an overlay block that NeoForge handles fine. Do not "fix" the mod on
suspicion. Prove which copy of a file is live by injecting a deliberately invalid value into the **overlay** copy
of a resource the loader validates (e.g. an unknown density-function type inside `noise_settings/overworld`):

- overlay copy poisoned → worldgen fails with an error naming the sentinel;
- base copy poisoned the same way → world boots to `Done` with no marker, proving the overlay shadows it.

That is the evidence the merged terrain config is in effect, and it stops a duplicate pack-side datapack from
being built to "compensate" for a feature that was working the whole time.

## Artifacts

- `.mrpack`: `modrinth.index.json` stored **first and uncompressed** (Modrinth readers expect it retrievable
  without inflating the whole archive), plus `overrides/` and `icon.png`; bump `versionId` on every rebuild.
- CurseForge manifest zip: `manifest.json` with `minecraft.version`, `modLoaders`, and `projectID`/`fileID` pairs.
  Modrinth-only mods have no CurseForge numeric id — record which entries cannot map, because that pack cannot be
  published to CurseForge as-is. Do not invent ids to make the manifest look complete.
- Record sha256 + byte count for both artifacts and leave the previous version's artifacts untouched for diffing.
- Verify an artifact claim by re-hashing the file and re-opening the archive (index file count, `overrides/` count,
  anchor version, library version ranges) — never quote a worker's hash without recomputing it.

## A "loaded nothing" defect usually has more than one cause

Fixing the loader's directory is necessary and often not sufficient. Director's Camera ships 19 scenes authored
to a guessed schema; after the path was corrected the count *still* would have stayed low because
`screenEffects.color` was written as an RGB array while the parser demands a `#RRGGBB` string, and a malformed
file is logged and skipped individually — the total drops by one with no crash. So:

- validate **every** authored file against the keys/enums the loader actually reads, not just the aggregate count;
- assert the count **equals** the authored count (not "non-zero"), so a single skipped file fails the gate;
- re-read the mod's log for per-file failures (`Failed to load <id>`) rather than only the summary line.
