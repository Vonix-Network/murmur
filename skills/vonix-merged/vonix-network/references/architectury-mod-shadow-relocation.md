# Architectury mod — shadowJar relocation for bundled libraries

When a Vonix Architectury mod bundles a third-party library (e.g. `org.xerial:sqlite-jdbc`, jBcrypt, BouncyCastle, etc.) via the shadow plugin, **other modpack mods often ship the same dep at a different version**. The classloader picks one and the loser dies with `NoSuchFieldError` / `IncompatibleClassChange` / silent driver-not-registered. The fix is package relocation. Vonix-Server-Utilities-Architechtury hit this with sqlite-jdbc (2026-06-21).

## The pattern (works on Fabric, Forge, NeoForge platforms)

Inside each platform's `<platform>/build.gradle` shadowJar block:

```groovy
shadowJar {
    configurations = [project.configurations.shadowBundle]
    archiveClassifier = 'dev-shadow'

    relocate 'org.sqlite', 'network.vonix.<modid>.shadow.sqlite'

    // META-INF hygiene — signature files + license noise break merged jars
    exclude 'META-INF/*.SF'
    exclude 'META-INF/*.DSA'
    exclude 'META-INF/*.RSA'
    exclude 'META-INF/maven/**'
    exclude 'META-INF/versions/**/module-info.class'
    exclude 'module-info.class'
    exclude 'META-INF/LICENSE*'
    exclude 'META-INF/NOTICE*'

    mergeServiceFiles()
}

remapJar {
    inputFile.set shadowJar.archiveFile
}
```

`relocate` rewrites bytecode class references AND merges any `META-INF/services/*` SPI files (via `mergeServiceFiles()`) so the relocated class name lands in the merged `java.sql.Driver` file.

## Trap: string literals are NOT rewritten

`Class.forName("org.sqlite.JDBC")` looks innocent but the string is a literal — shadow does not rewrite string constants. After relocation the class is at `network.vonix.<modid>.shadow.sqlite.JDBC`, so the old string throws `ClassNotFoundException` at runtime.

**Fix:** use a class literal which IS rewritten as a bytecode reference:

```java
// WRONG — string literal, not rewritten
Class.forName("org.sqlite.JDBC");

// RIGHT — class literal, bytecode reference, gets relocated
Class.forName(org.sqlite.JDBC.class.getName());
```

Same trap applies to: `MethodHandles.lookup().findClass("org.sqlite.X")`, reflection by string, `Class.forName(s, false, cl)`. Audit every reflection call to a relocated package; if the target is a string, replace with `.class.getName()`.

JDBC URLs like `"jdbc:sqlite:" + path` are NOT class names — they're protocol prefixes matched by `Driver.acceptsURL(String)`. Relocation doesn't affect them; leave them alone.

Why `Class.forName` is needed at all on Forge/NeoForge: `DriverManager` uses the bootstrap class loader, which cannot see drivers loaded by FML's mod class loader. ServiceLoader auto-discovery silently fails. Explicit `Class.forName` forces driver registration via the static initializer.

## Trap: shadowed Event subclasses break Forge's EventSubclassTransformer (2026-06-24)

When you `shadowBundle` a library that contains classes extending a Forge Event type (or any class FML's `EventSubclassTransformer` walks), the relocated classes load through FML's mod-classloader BUT the transformer asks the *system* `AppClassLoader` to resolve their parents. The AppClassLoader cannot see anything inside the mod jar, so the parent lookup throws `ClassNotFoundException` and the transformer aborts. The failed transform propagates as a load-time CNF on whatever class triggered it.

**Real example — Viscord 4.2.0 bundling Javacord 3.8.0 on Forge 1.18.2:**

```
[ForkJoinPool.commonPool-worker-1/INFO] [viscord/]: [Discord] Attempting to send embed
[ForkJoinPool.commonPool-worker-1/ERROR] [EventSubclassTransformer/EVENTBUS]:
  Could not find parent network/vonix/viscord/shadow/javacord/api/entity/message/MessageBuilderBase
  for class network/vonix/viscord/shadow/javacord/api/entity/message/MessageBuilder
[ForkJoinPool.commonPool-worker-1/ERROR] [EventSubclassTransformer/EVENTBUS]:
  An error occurred building event handler
java.lang.ClassNotFoundException: network.vonix.viscord.shadow.javacord.api.entity.message.MessageBuilderBase
  at jdk.internal.loader.BuiltinClassLoader.loadClass
  at jdk.internal.loader.ClassLoaders$AppClassLoader.loadClass        ← AppClassLoader, NOT FML's ModuleClassLoader
  at net.minecraftforge.eventbus.EventSubclassTransformer.buildEvents:62
  at net.minecraftforge.eventbus.EventSubclassTransformer.transform:44
  at cpw.mods.cl.ModuleClassLoader.readerToClass:113
  ...
  at network.vonix.viscord.shadow.javacord.api.entity.message.Messageable.sendMessage:478
  at network.vonix.viscord.discord.BotClient.sendEmbed:123
```

The class IS in the jar (verified via `unzip -l <jar> | grep MessageBuilderBase` — present at the relocated path). Relocation succeeded. The failure is the eventbus transformer asking the wrong classloader.

**Why `relocate` doesn't fix this:** The bug isn't a missing class — it's classloader scope. Even with perfect relocation, the AppClassLoader still can't see the mod jar's contents. Tweaking the `relocate` block won't help.

**What does fix it (structural, not a one-line patch):**

1. **`TransformerExclusions` in `META-INF/MANIFEST.MF`** — declare the relocated package excluded from event transformer scanning:
   ```
   FMLModType: GAMELIBRARY
   TransformerExclusions: network.vonix.<modid>.shadow.
   ```
   This tells Forge "don't run EventSubclassTransformer on classes under this prefix." Add via shadow's `manifest { attributes(...) }` block. Suppresses the warning AND avoids the broken transform. Verify with `unzip -p <jar> META-INF/MANIFEST.MF | grep TransformerExclusions`.

2. **Forge `jarJar` plugin instead of `shadowBundle`** — promotes javacord to a proper nested module FML sees as its own module. The transformer then resolves parents via the right loader. Bigger refactor — switches the entire bundling strategy — but most robust.

3. **Audit which shadowed classes extend Forge Event types** — if none do, you don't need either fix; the warning may be benign noise from classes that LOOK event-like by name. Test: search the consumed jar for `extends.*Event` in the relocated package:
   ```bash
   javap -cp <jar> $(unzip -l <jar> | awk '/MessageBuilder|.*Event.*\.class/{print $4}') 2>/dev/null | grep -E 'extends|implements'
   ```

**Diagnostic rule — is this fatal or noisy?**

The transformer error fires at class-load time. It MAY abort the load (then upstream call throws), or eventbus MAY swallow it and the load continues. Symptom check:
- If embeds/events from the affected class actually *appear in Discord*, it's noisy → defer with `TransformerExclusions`.
- If embeds are silently missing AND the operator confirms zero delivery, the transform IS aborting the load → needs structural fix (option 2) or test thoroughly that option 1 actually unblocks delivery.

**Pre-deploy detection:** during the boot-test phase, grep for `EventSubclassTransformer.*ERROR` in `latest.log`. Any hit on a relocated package is a deploy-blocker until you've confirmed which branch (noisy/fatal) it is. Do NOT push to prod assuming it's harmless.

## Patching existing shadowJar blocks — read first

The shadow block may already have `exclude` lines, `mergeServiceFiles()`, or other customizations from the template author. If you blindly `patch` a 4-line skeleton over a richer block, you can leave orphan code dangling after the closing brace and break gradle parsing across all platforms:

```
Could not compile build file '.../fabric/build.gradle'.
> startup failed:
  build file '...build.gradle': 73: Unexpected input: '()\n}' @ line 73, column 1.
```

Before patching: `grep -A 20 'shadowJar {' <platform>/build.gradle` for every platform you intend to edit. Different platforms within the same template (and different templates within the same monorepo) often have different shadow block shapes. Make the patch match the actual shape per file. Verify after with `awk '/mergeServiceFiles\(\)/,/remapJar/' <file> | grep -c '^}'` — should return 1.

## Verifying relocation worked

Post-build sanity check on every produced jar:

```bash
for jar in $(find . -name '*.jar' -path '*/build/libs/*' -not -name '*-dev-*' -not -name '*-sources*' -size +50k); do
  echo "--- $jar ---"
  unzip -l "$jar" 2>/dev/null | grep -E "sqlite/JDBC\.class|org/sqlite/JDBC\.class"
done
```

Should show `network/vonix/<modid>/shadow/sqlite/JDBC.class` in every jar and **zero** `org/sqlite/JDBC.class`. If you see the latter, relocation didn't fire — re-check the shadow block syntax and the source `relocate` directive.

## VSU also leaks `org.slf4j.event` — relocate ALL bundled libs, not just sqlite (2026-06-23)

Vonix Server Utilities' Forge shadowJar exports `org.slf4j.event`, which collides hard with other modpack mods that bundle their own SLF4J. On the HTTYD/Isle-of-Berk 1.18.2 boot test the JVM refused to even build the module layer:

```
Exception in thread "main" java.lang.module.ResolutionException:
  Modules org.slf4j and vonix_server_utilities export package org.slf4j.event to module domesticationinnovation
```

This is the same class of bug as the sqlite-jdbc one above — VSU bundles a common logging lib and exports it unrelocated. The fix is identical: `relocate 'org.slf4j', 'network.vonix.serverutilities.shadow.slf4j'` in every platform's shadowJar block, plus the META-INF hygiene excludes. **Rule of thumb for any Vonix Architectury mod: relocate EVERY bundled third-party package, not just the one that bit you last time.** SLF4J, sqlite-jdbc, BouncyCastle, gson, okhttp — all collide with modpack mods if exported. Audit the shadow block's dependency set, not just the symptom.

NOT YET FIXED in the repo as of 2026-06-23 — the relocation directive needs adding to all four templates' Forge (and Fabric/NeoForge) shadow blocks.

## UTF-8 BOM in Forge `mods.toml` crashes 1.18.2 boot (2026-06-23)

Every Forge `mods.toml` in the VSU monorepo (`*/forge/src/main/resources/META-INF/mods.toml` for 1.18.2/1.19.2/1.20.1) shipped with a leading UTF-8 BOM (`ef bb bf`). Forge 1.18.2's NightConfig TOML parser rejects it:

```
Exception in thread "main" com.electronwill.nightconfig.core.io.ParsingException: Invalid bare key: ﻿modLoader
```

The invisible BOM precedes `modLoader` so the key reads as `\ufeffmodLoader`, not `modLoader`. This crashes during FML mod-scan, before any mod loads. It would break boot on EVERY 1.18/1.19/1.20 Forge server in production — caught only because we boot-tested locally.

**Detect:** `head -c 3 <mods.toml> | xxd` — clean is `6d6f 64` (`mod`), BOM is `efbb bf`.

**Fix (strip from source, rebuild — build artifacts regenerate):**
```bash
python3 - <<'PY'
import glob
for p in glob.glob('/root/DEV/Vonix-Server-Utilities-Architechtury/*/forge/src/main/resources/META-INF/mods.toml'):
    raw = open(p,'rb').read()
    if raw[:3] == b'\xef\xbb\xbf':
        open(p,'wb').write(raw[3:]); print("STRIPPED", p)
PY
```
Then rebuild the affected template's Forge jar and re-verify with `unzip -p <jar> META-INF/mods.toml | head -c 3 | xxd`. NeoForge `neoforge.mods.toml` and Fabric `fabric.mod.json` were NOT affected — this is Forge-`mods.toml`-specific.

## LuckPerms version floor must match the loader version (2026-06-23)

LuckPerms tracks the loader's `javafml`/`modLoader` version floor. The current `metadata.luckperms.net/data/downloads` build (5.5.x) requires `javafml [41,)`, i.e. Forge **41+**. MC 1.18.2 ships Forge **40**, so 5.5.x is refused at load:

```
[ERROR] [LanguageLoadingProvider]: Missing language javafml version [41,) wanted by LuckPerms-Forge-5.5.57.jar, found 40
```

**Pairing for the modpacks we run:**
| MC version | Forge/NeoForge major | LuckPerms line |
|---|---|---|
| 1.18.2 | Forge 40 | 5.4.x (e.g. 5.4.102) |
| 1.19.2 | Forge 43 | 5.4.x / 5.5.x (≥ javafml 41 OK) |
| 1.20.1 | Forge 47 | 5.4.x / 5.5.x |
| 1.21.1 | NeoForge 21 | 5.5.x (NeoForge build) |

Don't grab "latest" from the metadata endpoint blindly. For 1.18.2 specifically pull an older 5.4.x from `download.luckperms.net/<build>/forge/loader/`. Always `file <jar>` after download — `curl -sL` against a stale/redirected URL silently saves an **HTML error page** as a `.jar` (`file` reports `HTML document`), which then "fails to load" mysteriously.

### Finding an OLD LuckPerms build is the hard part — don't waste a session guessing (2026-06-23)

The LP CDN keys downloads on **opaque sequential build numbers** (`download.luckperms.net/<build>/forge/loader/LuckPerms-Forge-<version>.jar`), and there is **no public build→version map**. Dead-ends burned in this session — skip all of these:

- `metadata.luckperms.net/data/{all,downloads}` → only ever returns the **current** build (5.5.57 / build 1645). Useless for old versions.
- `metadata.luckperms.net/data/changelog` → lists versions + commit SHAs but **no build numbers**, so you can't construct the CDN URL.
- Probing `download.luckperms.net/<build>/forge/loader/LuckPerms-Forge-<guessed-version>.jar` with guessed (build,version) pairs → every guess 404s (returns a ~10 KB HTML page). The build numbers don't line up with version increments in any guessable way.
- `download.luckperms.net/<build>/forge/loader/LuckPerms-Forge-5.4.jar` (no patch) → 404. The filename needs the **exact** full version string.
- `ci.lucko.me/job/LuckPerms/...` Jenkins API → gated/404 from this host.
- Modrinth `api.modrinth.com/v2/project/luckperms/version` → **0 results** (LP isn't published on Modrinth).
- CurseForge no-key mirror `api.curse.tools/v1/cf/mods/<id>/files` → project id 339763 is **wrong** for LP; returns empty. (Mirror also 302-redirects — use `curl -sL`.)

**What actually works:** get LP's real CurseForge numeric project id first (search the mirror by slug: `curl -sL "https://api.curse.tools/v1/cf/mods/search?gameId=432&slug=luckperms"`), then list its files filtered to the MC version and read `downloadUrl` from the JSON. CurseForge is where modpack authors get 1.18.2-era LP, so it carries the historical files the LP CDN won't surface by version. If the mirror is flaky, the operator can grab the jar from the CurseForge web UI's Files tab (older-version filter) — but the web site is behind Cloudflare so headless `curl` of the HTML won't work; use the mirror's JSON API or ask the operator. Budget: if you can't resolve the exact jar in ~3 probes, stop guessing and use the CF search→files path or ask the operator for the file directly.

### Look in `test-berk/mods/` BEFORE searching CDNs (2026-06-24)

`/root/test-berk/mods/` is a full parity 1.18.2 modpack with `LuckPerms-Forge-5.4.26.jar` already present. Same for other historic deps. ALWAYS list test-berk mods first when a 1.18.2 prod dep goes missing — saves the entire CDN-archaeology rabbit hole above.

```bash
ls /root/test-berk/mods/ | grep -iE '<modname>'
```

If it's there, upload it directly. If not, then go hunting.

## Per-version Mojang API drift gotchas (1.18.2 → 1.21.1)

Architectury common code is shared but a few imports diverged. When porting a 1.21.1 reference back to older templates, these are the recurring drift points the port subagent must rewrite:

| Symbol | 1.18.2 | 1.19.2 | 1.20.1 | 1.21.1 |
|---|---|---|---|---|
| Item registry | `net.minecraft.core.Registry.ITEM` | same | `net.minecraft.core.registries.BuiltInRegistries.ITEM` | `BuiltInRegistries.ITEM` |
| PlayerInfo packet | `ClientboundPlayerInfoPacket(Action.ADD_PLAYER, player)` / `(Action.REMOVE_PLAYER, player)` | same | `ClientboundPlayerInfoUpdatePacket(EnumSet.of(Action.ADD_PLAYER), List.of(player))` + `ClientboundPlayerInfoRemovePacket(List.of(uuid))` | same as 1.20 |
| `Component.literal("x")` | doesn't exist — use `new TextComponent("x")` (was REMOVED in 1.19) | `Component.literal("x")` | `Component.literal("x")` | same |
| `sendSystemMessage(comp)` | doesn't exist — use `entity.sendMessage(comp, Util.NIL_UUID)` | exists | exists | exists |
| `sendSuccess(Supplier, bool)` | takes `Component`, not Supplier | takes `Component` | added 1.20.2 | Supplier form |
| `getServerDirectory()` | returns `File` (wrap with `.toPath()`) | returns `File` | returns `File` | returns `Path` |

**Common back-port mistake (caught 2026-06-21):** porting a 1.21.1 reference to 1.18.2/1.19.2 by wholesale file copy, then forgetting to swap `BuiltInRegistries` → `Registry` and `ClientboundPlayerInfoUpdatePacket` → `ClientboundPlayerInfoPacket`. Symptoms during build:
```
error: cannot find symbol — class ClientboundPlayerInfoUpdatePacket
error: package net.minecraft.core.registries does not exist
```
Fix: `grep -rn "BuiltInRegistries\." common/src/main/java` and `grep -rn "ClientboundPlayerInfoUpdate\|RemovePacket"` in each older template's source — should return zero hits.

Subtlety the first port pass missed: `TextComponent` was removed in **1.19**, not 1.20. 1.19.2 already uses `Component.literal`. Don't blanket-rewrite literals when porting from 1.20→1.19; only do it for the 1.18→1.19 boundary if you're going that direction.

## Gradle wrapper jar missing (`gitignore` casualty)

The `.gitignore` in Architectury templates often excludes `gradle/wrapper/gradle-wrapper.jar`. Fresh clones fail with:
```
Error: Could not find or load main class org.gradle.wrapper.GradleWrapperMain
Caused by: ClassNotFoundException: org.gradle.wrapper.GradleWrapperMain
```

Fix: install a standalone Gradle matching the template's declared `distributionUrl` (in `gradle/wrapper/gradle-wrapper.properties`), then run `gradle wrapper --gradle-version <X.Y.Z>` once per template. That regenerates the wrapper jar at the version the template specifies. Cache the downloaded gradle dists under `/opt/gradle-tmp/`.

```bash
# Once per host:
mkdir -p /opt/gradle-tmp && cd /opt/gradle-tmp
for ver in 8.10.2 8.14; do
  [ -d gradle-$ver ] || { curl -fsSL -O https://services.gradle.org/distributions/gradle-$ver-bin.zip && unzip -q gradle-$ver-bin.zip && rm gradle-$ver-bin.zip; }
done

# Per template, where <ver> matches gradle-wrapper.properties:
cd <template>
JAVA_HOME=/usr/lib/jvm/java-<jdk>-openjdk-amd64 /opt/gradle-tmp/gradle-<ver>/bin/gradle wrapper --gradle-version <ver>
```

JDK pairing: 1.18.2/1.19.2/1.20.1 → JDK 17; 1.21.1 → JDK 21. Both available on servercheap.
