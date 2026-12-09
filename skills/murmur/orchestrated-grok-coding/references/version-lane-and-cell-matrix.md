# Version-lane and cell matrix for multiloader Minecraft work

How to derive a lane matrix from upstream reality (not from the version pattern an owner names),
and how to size each requested cell before promising effort or workers.

## Derive cells from published releases, never from the named pattern

Owners speak in families ("26.1.x", "all 26.x.x", "1.21+") but loaders publish per-dist builds,
and a patch family routinely collapses to one or two real dists. Query the authoritative version
lists, group builds by their target dist, and derive the cells from what actually exists.

- **NeoForge:** `https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge`
  — the first three numeric segments are the MC dist (`26.1.2.109` → MC `26.1.2`).
- **Fabric game versions:** `https://meta.fabricmc.net/v2/versions/game`
- **Fabric loader:** `https://meta.fabricmc.net/v2/versions/loader`
- **Fabric API:** `maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/maven-metadata.xml`
  (the `+<dist>` suffix carries the target, e.g. `0.161.0+26.3`)

Grepping the version JSON for the family prefix and sorting numerically is enough to see the real
shape; do not hand-enumerate from memory.

### A patch family can be pre-release-only at some levels

Some patch versions exist **only** as `-alpha`/`-beta` builds with no stable release at all. When
the owner names a family that includes such a level, there is no stable artifact to target for it.
Report the collapse with the version list — it changes the deliverable count — and let the owner
decide between dropping the cell and explicitly pinning the pre-release.

### Mark pre-release loader pins as pre-release everywhere

When a cell targets a loader with only beta builds: pin the exact beta, mark the artifact
pre-release/beta in its metadata, publish it on the beta channel rather than stable, and record in
the report that the pin must be re-cut when the loader ships stable.

## A closed dependency range is the reason a version is unsupported

Before proposing to widen a range, read the cell's declared ranges in its mod metadata. Bounds such
as a loader range capped at the next minor plus a Minecraft range capped below the next dist make
the loader **refuse** the mod, not warn.

**Widening the range is not the fix.** Per-version API drift is already compiled into the sources
and mixin descriptors, so a widened jar converts a load-time refusal into a runtime failure. Real
support for a new version means a cell compiled against that version's mappings, with its own
declared range, plus boot evidence. Say this plainly instead of offering a range bump as a cheap
option.

## Size each cell: clone-cell vs new-loader-cell

Before quoting effort or spawning workers, classify every requested cell by grepping loader-API
coupling. The answer is usually far smaller than the file count suggests:

```bash
# Which files actually import the loader API?
grep -rl 'import net.neoforged\.' mc-<ver>/neoforge/src/main/java | sort
# How much of the lane is loader-neutral?
find mc-<ver> -name '*.java' | wc -l
```

**Clone-cell (same loader, new MC dist).** Typically only a handful of files touch the loader API;
the mixins and common code compile against Minecraft + Mixin only and ride across with descriptor
retargeting. Cost is duplicating the Gradle wiring, bumping the loader pin, re-bounding the metadata
ranges, and re-validating every mixin descriptor and event FQN.

**New-loader-cell (a loader with no existing lane at that version).** A genuinely new cell. Count
the loader-glue classes AND the mixins the other loader covers on its event bus instead — those have
no bus equivalent on the new loader and must be authored against the new version's internals. Treat
the toolchain as an unknown too: a loader whose plugin generation is several majors behind may need
a new Loom/plugin generation, a new Gradle major, and a new Java toolchain before it builds at all.

A larger fan-out does not change this. The real Gradle build at the lane's actual MC version remains
the binding gate, and each loader generation stays an independent compatibility contract.

## Descriptor and range re-validation checklist per new cell

- Every mixin descriptor re-bound against the new mappings; explicitly re-check any `@Redirect`/
  `@Inject` declared `require = 0`, because a silently non-matching injector is a **silent feature
  loss** rather than a build error.
- Every loader-event FQN re-verified against the new loader jar.
- Loader and Minecraft ranges re-bounded to the new dist, and the artifact name to the new cell.
- Bytecode level checked against the target server JVM (`javap -v <class> | grep 'major version'`).
- Build profile added for the new cell without breaking existing profiles.
