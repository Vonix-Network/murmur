# Release cutting + verifying a source fix is in the shipped jar

Worked example: VonixGuardian v1.3.9 (2026-07-11) — cut a release for uncommitted
1.3.9 work (core hardening + lookup pagination fix) on branch
`fix/v1.3.9-manual-full-review`.

## 1. Full 8-cell build matrix: one Gradle invocation PER MC-VERSION

The SKILL decision table says `-PbuildProfile=forgeonly` scopes out the fabric-loom
collision. That is the escape hatch for *one* build. To produce **all 8 loader jars**
(Fabric ×4 + Forge ×3 + NeoForge ×1) locally, a single `-PbuildProfile=all` invocation
STILL crashes:

```
Failed to apply plugin 'fabric-loom'.
  > Could not create task ':mc-1.20.1:fabric:remapJar'.
     > class ...BuildSharedServiceManager$Inject cannot be cast to class
       ...BuildSharedServiceManager (different classloaders)
```

fabric-loom cannot be applied to two different MC-version Fabric cells in the same
Gradle daemon/invocation. Fix: **loop one invocation per MC-version profile** so each
loom apply gets a fresh classloader:

```bash
for spec in "mc1182:mc-1.18.2:fabric mc-1.18.2:forge" \
            "mc1192:mc-1.19.2:fabric mc-1.19.2:forge" \
            "mc1201:mc-1.20.1:fabric mc-1.20.1:forge" \
            "mc1211:mc-1.21.1:fabric mc-1.21.1:neoforge"; do
  prof="${spec%%:*}"; rest="${spec#*:}"
  tasks=""; for c in $rest; do tasks="$tasks :$c:build"; done
  ./gradlew -PbuildProfile=$prof $tasks -x test 2>&1 | tail -4
done
```

Profiles are defined in `settings.gradle`: `coreonly`/`core`, `mc1182`, `mc1192`,
`mc1201`, `mc1211`, `forgeonly` (Forge+NeoForge only, no Fabric), `all` (default).
`all` is fine for `-x test` on Forge-only tasks but breaks the moment two Fabric cells
are configured together — hence per-version.

## 2. Canonical release asset naming + assembly

Match the existing release convention exactly (check a prior release's assets with
`gh release view v<prev> --json assets --jq '.assets[].name'`). For VG it is:

```
vonixguardian-<loader>-<mcver>-<version>.jar    # NO -slim/-all/-shadow/-dev/-sources suffix
SHA256SUMS
```

The canonical production jar is the plain one — filter OUT `-slim`, `-all`, `-shadow`,
`-sources`, `-dev` classifiers:

```bash
mkdir -p release/v<ver>
for cell in mc-1.18.2/fabric mc-1.18.2/forge mc-1.19.2/fabric mc-1.19.2/forge \
            mc-1.20.1/fabric mc-1.20.1/forge mc-1.21.1/fabric mc-1.21.1/neoforge; do
  j=$(find "$cell/build/libs" -maxdepth 1 -name "vonixguardian-*-<ver>.jar" \
        ! -name '*-slim.jar' ! -name '*-all.jar' ! -name '*-shadow.jar' \
        ! -name '*-sources.jar' ! -name '*-dev.jar' | head -1)
  cp -v "$j" release/v<ver>/
done
( cd release/v<ver> && sha256sum *.jar > SHA256SUMS )
```

## 3. Verify the source fix is ACTUALLY in the shipped jar (javap, not grep)

**Raw `grep` / `strings` across a jar for a source string returns a FALSE NEGATIVE.**
A footer literal like `» Next page: /vg lookup <n>` compiles into split constant-pool
entries (`/vg lookup \u0001`, `  » Next page:`) with the `»` stored as a UTF-8 byte, so
`unzip -p jar | grep "Next page: /vg lookup"` reports 0 matches even when the fix is
present. Do NOT conclude the fix is missing.

Correct probe — extract the compiled class and read its constant pool with `javap`:

```bash
tmp=$(mktemp -d)
unzip -oq "$jar" 'network/vonix/guardian/mc/*/common/LookupFormatter.class' -d "$tmp"
cls=$(find "$tmp" -name 'LookupFormatter.class' | head -1)
javap -v -p "$cls" | grep -iE "Next page|/vg lookup"   # >0 lines == fix present
rm -rf "$tmp"
```

`javap -v -p` dumps the full constant pool where the strings live intact. This is the
authoritative "is my patch in this artifact?" check for any Minecraft/Java jar.

Note: extracting several `.class` files to temp dirs in a tight loop can trip Hermes'
"mass file deletion" security scan on the `rm -rf "$tmp"` cleanup — that's expected and
harmless (approve it), but batch extraction into ONE temp dir when possible.

## 4. CHANGELOG date MUST equal the release commit/tag date

Repo convention (verify against a prior release): each `## [X.Y.Z] - YYYY-MM-DD`
heading date == that version's tag/commit date, e.g. `[1.3.8] - 2026-07-05` and
`git log -1 --format=%cd --date=short v1.3.8` both `2026-07-05`.

- A CHANGELOG date with **no matching commit** is fabricated — fix it. VG's `[1.3.9]`
  was pre-dated `2026-07-06` but no 1.3.9 commit existed until it was cut on `07-11`;
  corrected the heading to `2026-07-11` (the actual release commit timestamp).
- When work sat under `[Unreleased]` and now ships, FOLD those entries into the dated
  version section and leave `[Unreleased]` empty.
- "Match git commits for change timing" means: entry dates == real commit dates, not
  invented. Establish the timeline first with
  `git log --date=short --pretty=format:'%h %ad %s'` and
  `git tag --sort=-creatordate`.

## 5. Detecting an uncommitted release vs a real prior release

A branch named `fix/vX.Y.Z-...` does NOT mean vX.Y.Z is committed. Check:

```bash
git log --oneline v<prev>..HEAD          # empty == no commits since prev release
git log --oneline --all | grep -i "X.Y.Z"  # stray mentions may be old, unrelated
grep mod_version gradle.properties       # working-tree version bump = uncommitted release
```

For VG 1.3.9: `HEAD` was still the 1.3.8 release commit; ALL 1.3.9 work (196 files
staged by `git add -A`!) was uncommitted working tree. This IS the release commit — so
"match to prior commits" is moot for the new entry; just commit it with today's date.

## 6. `git add -A` sweeps in `.hermes/` workspace state — stage explicit paths

`git add -A` in a Vonix mod repo grabbed 153 untracked `.hermes/` files (Hermes agent
workspace) plus stray scratch files (`MAIN`, `*.md` notes). These must NEVER be
committed. Fix:

```bash
git reset -q HEAD
grep -qxF '.hermes/' .gitignore || printf '\n# Hermes agent workspace state\n.hermes/\n' >> .gitignore
git add core mc-1.18.2 mc-1.19.2 mc-1.20.1 mc-1.21.1 CHANGELOG.md README.md gradle.properties .gitignore
git diff --cached --name-only | grep -iE '\.hermes|^MAIN' || echo "clean"
```

Stage the mod-source paths explicitly; never blanket `-A` when the repo root may contain
untracked agent state.

## 7. Release automation may race your manual tag push (content-identical fork)

After `git push origin <branch>` + `git push origin v<ver>`, a repo CI/automation cut
the release ITSELF ~4 min later (all 8 jars + SHA256SUMS attached, generic template
body). Symptoms:

- `gh release create` fails: `a release with the same tag name already exists`.
- The remote tag dereferences to a DIFFERENT sha than your local commit
  (`git ls-remote origin refs/tags/v<ver>` != `git rev-parse HEAD`).

Do NOT panic-delete. Verify it's a benign content-identical fork:

```bash
git fetch origin --tags
git diff --stat <mySha> <releaseSha>            # empty == identical tree
[ -z "$(git diff <mySha> <releaseSha>)" ] && echo "TREES IDENTICAL — safe"
git log -1 --format='%ci %s' <mySha>; git log -1 --format='%ci %s' <releaseSha>  # same meta
```

If trees + metadata match, the automation just re-committed the same tree — nothing to
fix. Reconcile only the release BODY to your CHANGELOG-derived notes:

```bash
gh release edit v<ver> --notes-file release/v<ver>/RELEASE_NOTES.md
```

Also cross-check the published assets against your locally-built, verified jars.
Jar hashes legitimately differ from build nondeterminism (zip timestamps/ordering), so a
SHA mismatch alone is NOT proof of a stale artifact — download the published jars and run
the §3 `javap` probe to confirm they contain the fix. VG 1.3.9: published Fabric jars
hash-matched mine; all 4 Forge/NeoForge jars hash-DIFFERED but `javap` confirmed all 4
carried the pagination fix (nondeterministic rebuild, same bytecode semantics).
