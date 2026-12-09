# Artifact inspection probe recipes

Concrete, copy-pasteable probes for the "read the artifact" step. All are read-only.

## Modrinth API

### Find a candidate by feature, filtered to an exact version + loader

Facet syntax is a JSON array of arrays, URL-encoded. Each inner array is an OR group; outer is AND.

```bash
curl -sL "https://api.modrinth.com/v2/search?query=villager%20trade&limit=15&facets=%5B%5B%22versions%3A1.18.2%22%5D%2C%5B%22categories%3Aforge%22%5D%5D"
```

Parse it — do not read the JSON by eye:

```bash
python3 -c "
import json
for h in json.load(open('/tmp/s.json')).get('hits',[]):
    print(f\"{h['title']} | {h['slug']} | dl={h['downloads']} | {h['description'][:90]}\")
"
```

### Get exact version files for one MC version + loader

```bash
curl -sL "https://api.modrinth.com/v2/project/<slug>/version?game_versions=%5B%221.18.2%22%5D&loaders=%5B%22forge%22%5D" -o /tmp/v.json
python3 -c "
import json
for v in json.load(open('/tmp/v.json')):
    print(v['name'], '|', v['version_number'], '|', v['game_versions'], v['loaders'])
    for f in v['files']:
        print('  ', f['filename'], f['size'], f['url'])
        print('   sha512:', f['hashes']['sha512'])
        print('   sha1  :', f['hashes']['sha1'])
"
```

The `loaders` array on the version entry is the authoritative installability claim. A project can list `forge` at project level while the specific version entry does not.

### Project metadata (license, game_versions, loader set)

```bash
curl -sL "https://api.modrinth.com/v2/project/<slug>" -o /tmp/p.json
python3 -c "
import json
d=json.load(open('/tmp/p.json'))
print(d['title'], '|', d.get('license'))
print('loaders:', d.get('loaders'))
print('1.18.2 supported:', '1.18.2' in d.get('game_versions',[]))
print('game_versions:', d.get('game_versions',[]))
"
```

### The web version page is JS-rendered

`https://modrinth.com/mod/<slug>/versions` typically returns "Loading versions..." and no data. Do not treat an empty scrape as "no versions exist" — use the API. The `/v2/project/<slug>/version` endpoint is the source of truth.

## Hash verification

Always verify against the API's values before inspecting:

```bash
curl -sL -o a.jar "<cdn url>"
sha512sum a.jar
sha1sum a.jar
stat -c%s a.jar
```

All three must match the API entry. A size-only check is insufficient; a correct size with a wrong hash is a substituted artifact.

## Datapack inspection

Datapacks are readable source — read all of it.

```bash
unzip -o -q a.zip -d dp && find dp -type f | sort
cat dp/pack.mcmeta
cat dp/data/*/function*/load.mcfunction   # both singular and plural dirs exist across versions
```

### What to look for in pack.mcmeta

```json
{"pack": {"pack_format": 48,
  "supported_formats": {"min_inclusive": 5, "max_inclusive": 9999}}}
```

A wide `supported_formats` range means the pack will **load** on a version whose default `pack_format` differs without emitting an incompatibility warning. That is a loading fact only. Working correctly still depends on the commands the pack uses being valid on that version.

### What to look for in the function files

| Pattern | Meaning |
|---|---|
| `schedule function X 2s replace` | A repeating loop. `replace` means it re-arms forever; it never terminates on its own. |
| `data modify entity @s <path> merge value {...}` | Writes into the entity's NBT through the **world save**. Persists after the pack is removed. Irreversible without a world restore. |
| `data merge entity` | Same as above, whole-NBT merge. |
| `execute as @e[type=...]` | Iterates every matching loaded entity. Cost scales with entity count and is incurred on every pass. |
| `demand` / `maxUses` | Villager trade pricing and stock counters. `demand:-1` is a permanent maximum discount; `maxUses:2147483647` is effectively infinite stock. |

A one-time-value goal (set a counter) implemented as a repeating full-entity sweep is doing per-pass work for a value that only changes on consumption. An event-driven equivalent does the same job with no loop and no persistent mutation.

## Mod JAR inspection

### Structure and metadata

```bash
unzip -l a.jar
unzip -o -q a.jar -d x && cd x
cat META-INF/mods.toml
cat META-INF/MANIFEST.MF
```

`MANIFEST.MF` carries `MixinConfigs:` — a quick pointer to the mixin config to inspect. `mods.toml` carries the declared `minecraft` and loader `versionRange` plus every required dependency:

```toml
[[dependencies.infinitetrading]]
    modId="collective"
    mandatory=true
    versionRange="[7.3,)"
```

`[7.3,)` means "7.3 or newer" — an installed 7.7 satisfies it. Confirm the range type before calling a dependency unmet.

### The mixin surface — the decisive compatibility fact

```bash
cat *.mixins.json
```

```json
{"required": true, "minVersion": "0.8",
 "package": "com.example.mod.forge.mixin",
 "compatibilityLevel": "JAVA_17",
 "mixins": [], "client": [], "server": []}
```

- **All three lists empty** → event-based mod. It registers Forge/Fabric event listeners and patches no game classes. It cannot collide with any other mod's bytecode patches. Strong safety signal.
- **Non-empty lists** → read every entry, then grep the other installed mods for mixins targeting the same classes. Performance/optimization mods, protection/audit mods, and coremods are the likeliest overlaps.

### Reading the logic

`strings` first — cheapest way to see referenced methods, config keys, and target classes:

```bash
strings path/to/Handler.class
```

Then bytecode for control flow:

```bash
javap -p -c path/to/Handler.class
```

Read the branch order to learn **when** the effect fires. This is the difference between a safe and an unsafe artifact:

```
instanceof Villager
  if config.villagerInfiniteTrades
    EntityFunctions.resetMerchantOffers(villager)
instanceof WanderingTrader
  if config.wanderingTraderInfiniteTrades
    EntityFunctions.resetMerchantOffers(wanderingTrader)
return InteractionResult.PASS
```

This runs on a player-interact event, **before** the trade GUI opens, and only touches use counters. It never writes pricing. It is invoked on demand, so there is no polling loop — but the fields it writes (`uses`, `maxUses`) **are saved to the entity's NBT**, so the first click permanently converts that villager: removing the mod later does not restore stock limits, and there is no per-villager exemption (config toggles are the only scope lever). The only unwrite paths are kill-and-resummon or an NBT edit of that specific entity.

Contrast with a datapack that writes `demand:-1` and `maxUses:2147483647` into every villager on a 2-second sweep. Same user-visible outcome, permanently different world state.

### Config surface

Config keys appear in the `strings` output of the config handler class. They tell you what is toggleable:

```
villagerInfiniteTrades
wanderingTraderInfiniteTrades
When enabled, the trades of villagers will never lock up.
```

Two independent toggles means the owner can scope the change. A single hard-coded constant means they cannot.

### Deciding vendor immunity: entity class hierarchy probe

When a specific third-party trader is in question ("is Johann affected?"), download the owning mod's **exact installed version** via the platform API, verify hashes, and read the entity's superclass — one inheritance jump decides the answer:

```bash
unzip -q owner-mod.jar -d aa
cd aa && find . -iname "*<trader>*Entity*.class"
javap -p net/additions/path/to/TraderEntity.class | head -3
```

```text
extends AbstractVillager  ->  NOT instanceof Villager  ->  hook does not match  ->  immune
extends Villager          ->  matches                   ->  affected, writes persist
extends WanderingTrader   ->  matches                   ->  affected, writes persist
```

`AbstractVillager` is a distinct vanilla base class (WanderingTrader also extends it) — mods extending it are their own entity types and escape any `instanceof Villager` predicate. Grep the hook class for both `checkcast` targets and `instanceof` ops to list exactly which classes it matches.

Vendor trades themselves come from the entity class bytecode, not from loot tables or the wiki: dump all `ModItems`/config-field refs out of `javap -p -c` output to enumerate offer items and price/stock configs (a `grep -oE 'ModItems\\.[A-Z_0-9]+' | sort | uniq -c` over the dump shows every item a trader can offer, with config keys like stock-use counts and per-rarity price bases appearing alongside).

## Live-server cross-checks

```text
/mods inventory        -> dependency satisfaction, duplicate features, mixin overlap candidates
/world/datapacks       -> existing pack namespaces and install location
usercache.json mtime   -> whether players are active right now
logs/latest.log        -> prior load errors, mod init lines
```

Use the panel's own file manifest for `/mods` rather than a helper that may paginate or truncate.
