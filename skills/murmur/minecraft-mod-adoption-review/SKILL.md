---
name: minecraft-mod-adoption-review
description: Vet a third-party MC mod/datapack for a live server.
license: MIT
author: Oro / Vonix
version: 1.2.0
category: devops
---

<!-- provenance: hermes-oro:devops/minecraft-mod-adoption-review sha256:99fc72d4c00d35d0; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft mod/datapack adoption review

Use when the owner asks a question of the form *"would this work on <server> without breaking anything?"* about a third-party mod, datapack, or plugin that is **not yet installed**. This is a read-only suitability review. It does not authorize installing, uploading, restarting, or publishing anything.

Sibling scope: `minecraft-mod-update-audit` covers updating something **already installed**. This skill covers something the owner is **considering adding**. Both are read-only until separately authorized.

Upstream scope: `minecraft-mod-discovery` produces the candidate shortlist for a version/loader/theme in the first place. When the owner asks for *a list of* mods, start there; this skill takes over once one specific artifact is being judged.

## The governing rule

**Never answer this question from the project listing page.** The description, tags, gallery, and even the author's own WARNING text are marketing and are frequently incomplete about mechanism. Download the exact artifact, verify its hash, and read the code. The mechanism decides the answer — not the feature summary.

Corollary: a datapack is *readable source*. A mod is *bytecode you can still inspect*. Neither is opaque. "It's a binary" is not a reason to guess.

When the owner supplies a source repository, review the repository and the built artifact as one candidate: pin the exact commit, inspect the build metadata and source, build with the declared toolchain, hash the resulting JAR, and reconcile README/metadata claims against executable code before recommending adoption. A successful clone or build is provenance/evidence, not permission to install.

## Procedure

### 1. Resolve the live server identity first

Before looking at the artifact at all, establish what it would land on:

- exact panel/server UUID and name (list servers, do not assume);
- current running state, memory limit, uptime;
- **Minecraft version and loader** (`META-INF/mods.toml` / installer log filename / `manifest.json`);
- existing `/mods` inventory (count and filenames);
- whether a `datapacks/` directory already exists and where (`/world/datapacks` vs root);
- whether players are currently online (check `usercache.json`/`usernamecache.json` mtime and live state).

A mod and a datapack have different install locations and different compatibility rules. Establish which one is being asked about.

### 2. Pin the exact artifact and verify its hash

The listing page shows a *project*. You need one *file*.

If the candidate is a Git repository rather than a provider-hosted file, pin the commit and build output before treating it as an artifact:

```bash
git clone --depth 1 <repo-url> /tmp/<review-dir>
git -C /tmp/<review-dir> rev-parse HEAD
# Read the repository's declared Java/Gradle/loader/MC versions first.
JAVA_HOME=<jdk-17> PATH=<jdk-17>/bin:$PATH ./gradlew clean build --no-daemon
sha256sum build/libs/*.jar
unzip -t build/libs/*.jar
```

For Forge 1.18.2 Gradle candidates, use Java 17 when the active JVM is newer; do not classify a Gradle/bytecode incompatibility caused by the review host's default JDK as a project defect. Record the exact commit, build command, artifact filename, size, and SHA-256. If the repository's release artifact is available, compare its bytes or provider hash separately rather than silently substituting a locally rebuilt JAR.

Use the platform API, filtered to the exact game version and loader, rather than the web page — the HTML version list is JS-rendered and returns empty or partial content:

```bash
# Modrinth: all versions for an exact MC version + loader
curl -sL "https://api.modrinth.com/v2/project/<slug>/version?game_versions=%5B%221.18.2%22%5D&loaders=%5B%22forge%22%5D"

# Modrinth: project metadata incl. loaders, license, game_versions
curl -sL "https://api.modrinth.com/v2/project/<slug>"

# Modrinth: search filtered by version + loader, to find candidates
curl -sL "https://api.modrinth.com/v2/search?query=<terms>&limit=15&facets=%5B%5B%22versions%3A1.18.2%22%5D%2C%5B%22categories%3Aforge%22%5D%5D"
```

Then download and verify **both** hashes the API returned before doing anything else:

```bash
curl -sL -o artifact.jar "<cdn url>"
sha512sum artifact.jar   # must equal the API's sha512
sha1sum artifact.jar     # must equal the API's sha1
stat -c%s artifact.jar   # must equal the API's size
```

A hash mismatch means the artifact is not the artifact. Stop.

When the candidate already exists locally (owner-supplied upload or chat attachment) instead of a fresh CDN download, pin `sha256sum` + size and verify exact filename, version, and upload date against the platform's file listing. CurseForge only exposes full hashes with a platform API key while Modrinth returns them publicly; a recorded-but-unverified sha256 is an acceptable *pin* for inspection, but say so in the report — do not present it as platform-verified.

**Check loader support is real, not claimed.** Query the project's `loaders` and confirm your exact loader is in it. Many mods are Fabric-only or NeoForge-only with no Forge build; the search page does not always make this obvious. If the exact loader+version combination has no version entry, it is not installable — say so rather than suggesting a nearby build.

### 3. Read the artifact's actual mechanism

This is the step that produces the answer. Do not skip it.

**For a datapack** — it is plain text. Extract and read every function file:

```bash
unzip -o -q artifact.zip -d extracted && find extracted -type f | sort
cat extracted/pack.mcmeta
cat extracted/data/*/function*/load.mcfunction
```

Read `pack.mcmeta` for the real supported range. A pack declaring `supported_formats` with a wide min/max will load without warning on a version its default `pack_format` does not match — that is a *loading* fact, not a *working* fact.

Classify what the code does to persistent state. Specifically look for `data modify entity` / `data merge entity` on player-visible entities: these write into **world region data**, survive pack removal, and are therefore irreversible without a world restore.

**For a mod** — inspect the JAR structure, mixins, and events:

```bash
unzip -l artifact.jar
unzip -o -q artifact.jar -d x && cd x
cat META-INF/mods.toml              # deps, loaderVersion, declared MC range
cat *.mixins.json                    # mixin lists + compatibilityLevel
javap -p -c <path/To/Handler>.class # the actual logic
strings <path/To/Handler>.class      # fast read of referenced methods and config keys
```

`strings` on the handler class is the highest-value-per-effort probe: it exposes referenced methods, config keys, and target classes in one shot.

**Run a source-to-claim consistency gate before judging suitability.** Compare the README, `mods.toml`, changelog, and source/bytecode for:

- advertised node/feature counts versus the actual registry/declaration count;
- every advertised effect from unlock validation through application to the player/entity;
- displayed values versus applied attribute operations and units (for example, percentage text versus additive attribute values);
- optional integrations, including both the presence check and the actual API call path;
- tests or runtime gates that exercise the claimed behavior, not just compilation.

If a feature is declared, accumulated, displayed, or documented but never reaches the runtime mutation path, report it as unimplemented or unverified. Build success and an empty test source set do not close this gate.

**The single most important compatibility fact for a mod is its Mixin surface.** Check every `*.mixins.json`:

- An **empty** `"mixins": []` / `"client": []` / `"server": []` means the mod hooks public events only. It cannot collide with other mods' bytecode patches. This is a strong safety signal on a heavily-modded server.
- A **populated** mixin list means you must compare its targets against the other mods that patch the same classes (performance mods, protection mods, and coremods overlap most). **The overlap unit is the METHOD, not the class, and it is statically visible — you do not wait to observe it in-game.** Grep each mixin class's constant pool for the target parent class plus method name (`Camera#setup`, `Level#chunkLoaded`) and intersect the two sets. Two mods injecting the *same method* are rewriting the same frames: one may win silently, both may fight, and the outcome is a behaviour tug-of-war rather than a clean crash. Name it as the specific interaction to test — "both mods patch the flight camera rig, so riding the mount is the test, not booting" — and never report coexistence as proven because the jars load side by side.

### 4. Judge the mechanism against the server's actual goal

Compare what the code does to what the owner asked for. Flag scope creep — behavior the artifact performs that the owner did not ask for:

- global overrides of pricing, difficulty, or economy values;
- permanent writes into entity/world NBT vs. transient per-interaction effects;
- polling loops vs. event-driven hooks;
- changes that persist after removal vs. changes that stop when removed.

**Event-driven does not mean non-persistent.** The test is whether the hook writes state the entity *saves to NBT*, not whether the code runs on an event. Fields such as merchant `uses`/`maxUses` are saved with the entity, so even a per-click handler writes permanent world state the first time it fires; only hooks that write nothing, or whose writes the game recomputes, are transient. An event-driven hook that recomputes on interaction is still strictly safer than a write-once sweep — it mutates only entities players actually click — but never call it reversible without checking the save semantics of every field it writes.

**Check the impact surface against the server's actual entity roster before a verdict.** Interact/behavior hooks fire on entity *classes*, not on "the mod's own mobs": a hook matching `Villager`/`WanderingTrader` also matches named vendors, `/summon` villagers with custom offers, wandering-trader reskins, and modded subclasses. List which live entity types on the target server match the hook predicate, and classify any special vendor (rare items: eggs, artifacts, hard-gated gear) as affected or untouched. A follow-up of the form "will it make this named vendor OP one-instance?" reopens this step for that entity — see Pitfalls.

**Resolve third-party vendor entity identity from the source JAR, not from the owner's memory or spawn guesses.** When a follow-up names a specific vendor ("will it make Johann/easy-npc/trader-X op?"), do not characterize its immunity from the owner's reasoning, a wiki one-liner, or which `/summon` command the owner recalls. Download the owning mod's exact installed version from its platform CDN, verify hashes against the API entry, and read the entity class hierarchy (`javap -p`). The superclass is the verdict: `extends AbstractVillager` is **not** `extends Villager` and does not match an `instanceof Villager` hook — a single inheritance jump decides immune vs. affected. Same-version exact builds matter because entity identity is the kind of thing addons rewrite between versions. Public wikis are candidates to point at the entity name, never acceptance that the entity class is or is not a vanilla type.

### 5. Check dependency, conflict, and provenance gates against the live inventory

- Does the mod declare required dependencies in `mods.toml`? Confirm each is installed at a satisfying version. A dependency with a version range like `[7.3,)` is satisfied by a newer installed version.
- **Resolve the dependency tree transitively, and count it as a stack cost.** One candidate can drag
  in a chain: read the dependency block of the candidate, then of every dependency, and report the
  total. A single "add this worldgen mod" request that expands to eight jars changes a pack's RAM and
  mod-count budget, and the owner must hear the real number rather than the one they asked about:
  ```bash
  unzip -p jar META-INF/neoforge.mods.toml META-INF/mods.toml 2>/dev/null \
    | grep -E 'modId|versionRange|type'      # candidate's own requirements
  ```
  Same-platform search by the dependency's modId finds its project; verify each one has a file for the
  exact MC version + loader, because a satisfied-looking chain is frequently broken one level down.
- **A dependency can be satisfied only by an UNOFFICIAL continuation, and that belongs in the report.**
  When the official project ships no build for the target version and the only file is a third-party
  continuation or fork (`<name>: New Dawn`, `<name>-continued`, `-unofficial-port`), record: the fork's
  exact identity, license, maintainer, last-update recency, and that it is a fork. This is a materially
  different risk posture from a maintained upstream — a single-maintainer chain carrying the pack's
  endgame is worth naming explicitly, and the mitigation is to pin it and design a real fallback rather
  than to debug the fork's internals when it misbehaves.
- **Verify dependency biome/content ids actually EXIST in the pinned dependency, and separately that
  they GENERATE.** A consumer mod's config naming `dep:some_biome` proves nothing: the dependency may
  not define that id at all (stale reference), or may define it without it being reachable in world
  generation. Two independent checks, both cheap:
  ```bash
  # (a) existence: grep the dependency jar for the biome json
  unzip -l dep.jar | grep 'worldgen/biome/<name>.json'
  # (b) reachability: on a booted server, scoped to the dimension it lives in
  execute in <dimension> run locate biome <dep>:<name>
  ```
  Report them separately — "all N ids exist and all N generate" is a much stronger claim than either
  alone, and "exists but not reachable" is a real finding that only check (b) catches.
- Grep the live `/mods` inventory for mods that touch the same domain. Two mods implementing the same feature is a conflict even if neither errors at startup — name the overlap explicitly.
- For datapacks, list `/world/datapacks` and check for overlapping function namespaces.
- Reconcile the declared license, repository license files, embedded notices, and any bundled third-party code. A README or metadata license label is not enough when the checked-in license text says something else; flag the mismatch before recommending redistribution or a custom fork.
- For a repository candidate, verify the source commit, build output, release/tag continuity, and artifact provenance separately. Never call a locally built JAR an official release artifact without an exact provider read-back.

### 6. Report and stop before mutation

Report **answer → mechanism → evidence → blockers → owner action**. Include the pinned filename, size, and both hashes.

## Pitfalls

- **Do not describe a mod as being for the wrong feature.** Read the actual logic before characterizing it. A mod named/described around a topic may implement something narrower or different than the name implies. Confirm from the code what problem it solves before recommending it or rejecting it.
- **Reconcile source claims before writing a positive recommendation.** Count declarations and trace each advertised effect to its runtime application; README text, changelogs, and UI labels can drift from the code, while a clean build proves only compilation and packaging. **Translation keys are not implementation.** A lang file routinely ships strings for a feature the author has not wired yet, and mods ship scaffolding ahead of the code, so `item.<ns>.foo_egg` appearing in `en_us.json` proves a string exists and nothing more. Disassemble the method that would implement the capability (`javap -p -c` on the entity base class, the breed/hatch path, the capability handler) and read the body: `aconst_null; areturn` is definitive proof of an unimplemented stub. This is the difference between a progression system you can build on and one that silently returns nothing; report the capability as absent with the class, method and opcode as evidence.
- **Treat license disagreement as a blocker to redistribution advice.** Compare metadata, repository license text, and bundled notices because an incorrect license label can make an otherwise usable candidate unsafe to publish or fork.
- **Correct your own earlier claims explicitly.** If a previous turn in the same session asserted something you later disprove (e.g. recommending a config change to a mod that does not have that config, or mis-stating what a mod does), open the next reply by stating the correction. Do not let a wrong claim stand and quietly talk around it.
- Do not treat the author's own "irreversible" warning as proof of mechanism, or its absence as proof of safety. Verify which writes persist.
- Do not recommend installing a third-party artifact that does the job by permanently rewriting world data when an event-driven or config-based equivalent exists.
- Do not equate "it will load" with "it is safe." Loading, not crashing, and being appropriate for the server's economy/balance are three separate judgments. Say which one you are answering.
- Do not answer "is this safe" without first asking "for every entity this server runs." Event hooks match entity classes, so a harmless-looking QoL mod becomes an exploit pipeline when a custom or named vendor (rare eggs, artifacts, gated gear) matches the predicate and its offer values persist in NBT. Classify the impact surface as part of the review; when an owner follow-up names a specific vendor, re-run the impact-surface step for that entity instead of treating it as a new question.
- Do not state a client-compatibility requirement from author patterns, neighboring mods, or historical issue reports. "Clients don't need it" or "client version must match" claims are only valid with evidence in the exact jar (display-test registration, side annotations, presence of client-only classes) or an explicit per-version author statement; otherwise report the behavior as unverified and let the owner pin it with a test client rather than distributing a wrong instruction to players.
- Merchant value-write classes need a superclass-level workaround report. When the verdict is "this vendor goes op and persists," the report must offer the concrete escape hatches in order of cost: mod/config-level (per-toggle or per-value config in the exact build), entity-class-level (rebuild the vendor as a class the hook does not match, e.g. an NPC-framework entity when one is installed), or NBT/world-level (kill-and-resummon as the only unwrite path otherwise). A verdict without a workaround list forces the owner to re-run the review to learn their options.
- Do not compare only against the *same* artifact type. A datapack and a mod can implement the same feature; the mod may be the better choice if it is event-driven, configurable, and has no mixins.
- **Do not recommend a bespoke custom build by default.** A maintained third-party artifact hooking a stable public API usually beats a hand-rolled script, because maintenance lives with its author. State the maintenance tradeoff honestly: recommend a custom build only when the third-party option carries a real defect (permanent mutations, unwanted scope creep, no config, mixin collisions).
- Do not install, upload, or restart anything during this review. On a live server with players, adoption is a separate authorization — and on a datapack/region-writing artifact, take a world backup first.
- Filter API responses in code, not by eye. Long version lists and mod inventories truncate in terminal output; parse with a small script or `python3 -c` and print only the fields you need.

## Verification checklist

- [ ] live server UUID, state, MC version, and loader established;
- [ ] existing `/mods` (and `/world/datapacks`) inventoried;
- [ ] if a source repository was supplied, exact commit, declared toolchain, build result, and locally produced artifact are pinned;
- [ ] exact candidate file pinned with size + sha512 + sha1 verified against the API, or local SHA-256 clearly labeled as locally built/unprovider-verified;
- [ ] exact loader+version build confirmed to exist (not inferred from a nearby build);
- [ ] datapack functions read, or mod bytecode + `mixins.json` read;
- [ ] mixin surface classified (empty vs. populated, and targets compared when populated);
- [ ] mechanism compared against the owner's stated goal; scope creep named;
- [ ] source-to-claim consistency checked for advertised counts, effects, units, optional integrations, and tests/runtime gates;
- [ ] declared dependencies checked against installed versions;
- [ ] overlapping mods/datapacks named;
- [ ] license/provenance agreement checked and any mismatch reported;
- [ ] persistence/irreversibility of world writes assessed (per written field, not per hook);
- [ ] economy/balance impact surface enumerated: live entity types the hooks fire on; named special vendors classified affected/untouched;
- [ ] client-side requirement reported only with in-jar or explicit per-version-author evidence, else flagged unverified;
- [ ] no install, upload, or restart performed;
- [ ] report states which question is being answered (loads / safe / appropriate) and lists the separate owner action.

## Reference material

- `references/artifact-inspection-probes.md` — copy-pasteable Modrinth API queries, hash verification, datapack function-reading patterns, mod mixin/bytecode probes, and the live-server cross-check list.
