# Verifying a shipped jar against its own documented claims

Use when asked "what's the status of <mod>" for a mod that has already been released. A green
CI matrix proves the build worked; it does not prove the jar behaves as the README says, nor
that the newest code is what shipped. Answer from the artifact and the refs, not from source
at `master`.

## 1. Behaviour claims are verified by disassembly, not by reading source

When a README/mod-description makes a behavioural promise ("admins may use any trail when
LuckPerms is absent", "degrades gracefully", "falls back to op when LP is missing"), the
released bytecode is the only authority. Source at `master` may already differ from what
shipped in the tag.

```bash
gh release download v<V> -R OWNER/REPO --pattern '<artifact>.jar' --pattern SHA256SUMS --clobber
sha256sum <artifact>.jar && grep <artifact>.jar SHA256SUMS   # identity before anything else
mkdir -p x && (cd x && unzip -oq ../<artifact>.jar)

# method signatures only — immediately reveals a changed public shape
javap -p -classpath x network/<pkg>/SomeClass

# one method's logic
javap -c -p -classpath x network/<pkg>/SomeClass | awk '/someMethod/{f=1} f{print} f&&/^$/{exit}'
```

Read the reduction, not the prose. A gating predicate that compiles to
`isInGroup(uuid, group) || hasPermission(uuid, "mod.admin")` has **no** operator fallback and
no `isPresent()` check — so with the permission provider absent, the feature is refused for
every player including ops, and any README claim of graceful degradation is false. That is a
shipping defect, reportable with the bytecode as evidence.

Also confirm the packaging contract while the archive is open: the descriptor
(`fabric.mod.json`, `META-INF/mods.toml`, `META-INF/neoforge.mods.toml`) for mod ID, version,
MC/loader ranges, dependency types (`optional` vs `required`), `side`, and `license`. Then
check the class-file major version per cell — 61 = Java 17, 65 = Java 21, 69 = Java 25 — and
match it to the server JVM the cell targets.

## 2. Before calling a version current, diff the non-default branches

A released tag is not the newest code. The fix that users need is frequently sitting on an
archive/WSL/rescue branch that was never merged.

```bash
gh api repos/OWNER/REPO/branches --jq '.[] | "\(.name) \(.commit.sha[0:8])"'
gh api repos/OWNER/REPO/tags --jq '.[] | "\(.name) \(.commit.sha[0:8])"'
gh api repos/OWNER/REPO/compare/master...<other-branch> --jq '{ahead:.ahead_by, behind:.behind_by}'
gh api repos/OWNER/REPO/compare/master...<other-branch> --jq '.files[] | "\(.status) +\(.additions)/-\(.deletions) \(.filename)"'
gh api repos/OWNER/REPO/compare/master...<other-branch> --jq '.files[] | select(.filename|test("<path fragment>")) | "### \(.filename)\n\(.patch // "(binary)")"'
```

Report an ahead-branch as "code exists but was never merged, tagged, or released", and
enumerate which of the shipped defects it fixes.

### Divergent jar sets under one version number

An archive branch that commits a `dist/` directory of jars can ship a **different build** of
the same version. Compare bytes instead of trusting the name:

```bash
gh api 'repos/OWNER/REPO/contents/dist/<same-artifact>.jar?ref=<branch>' --jq .content | base64 -d > dist.jar
sha256sum dist.jar <released-artifact>.jar   # different hash -> two artifact sets, one version
```

Different sizes and hashes mean two artifact sets circulate under one version string. Say so
explicitly; it makes crash-report reconciliation impossible and is a release-lineage defect,
not a cosmetic difference.

## 3. Read the release body as a rendered artifact

The generated release notes are part of the release. Fetch the body and read it:

```bash
gh api repos/OWNER/REPO/releases/tags/v<V> --jq .body
gh api repos/OWNER/REPO/releases --jq '.[] | .tag_name as $t | .assets[] | "\($t) \(.name) \(.size) \(.download_count)dl"'
```

A matrix table rendering as N identical rows — `|`\$(basename $jar .jar).jar` | ${mc} | ${loader} |` —
means a workflow step wrote shell variables inside a heredoc with extra escaping (`\\$`), so
`basename` never expanded. The checksum block below it is usually correct, which is why this
goes unnoticed. Treat it as a defect in the workflow, not in the artifacts, and check the
comma-count of the matrix in `release.yml` at the same time as its `wc -l -eq N` assertion.

`download_count: 0` on every asset is a distribution finding, not a build finding.

## 4. Distribution and deployment are separate checks

- **Published?** Search the platform, do not assume: Modrinth
  `curl -s "https://api.modrinth.com/v2/search?query=<name>"`, the CurseForge author page,
  and `curl -s https://docs.vonix.network/llms.txt | grep -i <name>`. A private GitHub
  release is not distribution.
- **Deployed?** Survey the live servers read-only (see `pterodactyl-game-server-ops`) and
  match on the artifact filename across every loader cell of every panel.

Report build, publication, and deployment as three separate states; a green CI matrix and a
verified checksum say nothing about either of the other two.

## 5. Check the gating prerequisites actually exist

For a permission-gated mod, the jar being absent is only the first finding. Verify the
prerequisite is real:

- Is the permission provider (LuckPerms et al.) actually loaded? Filename absence in `/mods`
  is not enough — confirm from boot evidence (`PermissionAPI]: Unable to find configured
  permission handler ...` is definitive).
- Do the groups/gates the config expects actually exist? A `config/<mod>/` directory present
  with a live DB does **not** mean the provider is installed, and a store containing only
  `admin/default/mod/owner` proves the rank groups named in the config were never created.

Without both, the mod is inert even after a correct install — report that as a prerequisite
blocker, separate from the jar's own defects.

## Reporting shape

Lead with the highest-consequence finding (a live security/permission degradation outranks "a
mod is unreleased"), then location, then a status block, then defects, then a numbered
recommended order, then the owner-authority actions you did not perform. Keep evidence
commands inline; do not paste whole logs.
