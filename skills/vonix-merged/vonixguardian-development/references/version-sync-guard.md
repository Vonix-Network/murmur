# Version sync guard — gradle.properties vs GuardianAPI

## Trigger

Use this recipe when a VonixGuardian packet asks for a CI-safe guard against release/version drift between Gradle metadata and the public Java API, especially `gradle.properties#mod_version` and `GuardianAPI.PLUGIN_VERSION`.

## Preferred approach

Add a small core JUnit test, not Gradle source generation, for this repo:

1. Create a focused test under `core/src/test/java/network/vonix/guardian/core/api/`, e.g. `GuardianAPIVersionSyncTest`.
2. Locate the repo root by walking upward from `System.getProperty("user.dir")` until both `settings.gradle` and `gradle.properties` exist. This works when Gradle runs the `:core:test` task from the root project and remains robust if the test JVM working directory changes.
3. Load `gradle.properties` with `Properties` through a UTF-8 `Reader`.
4. Assert `gradleProperties.getProperty("mod_version")` equals `GuardianAPI.PLUGIN_VERSION` with an assertion message that names both version sources.
5. Run the targeted test with:

```bash
./gradlew -PbuildProfile=coreonly :core:test --tests "network.vonix.guardian.core.api.GuardianAPIVersionSyncTest"
```

## Why this shape

- Keeps `GuardianAPI.PLUGIN_VERSION` as the explicit public API constant used by diagnostics/API consumers.
- Fails in CI whenever a release bump updates only one side.
- Avoids introducing generated sources or Gradle-time Java rewriting for a single literal, which would be more invasive in this multi-cell mod repo.
- Stays core-only and safe for CI; no Minecraft loader configuration is needed.

## Minimal test skeleton

```java
class GuardianAPIVersionSyncTest {
    @Test
    void pluginVersion_matches_root_gradle_properties_modVersion() throws Exception {
        Path repoRoot = findRepoRoot();
        Properties gradleProperties = new Properties();
        try (Reader reader = Files.newBufferedReader(repoRoot.resolve("gradle.properties"), StandardCharsets.UTF_8)) {
            gradleProperties.load(reader);
        }

        assertThat(gradleProperties.getProperty("mod_version"))
                .as("gradle.properties#mod_version must stay in sync with GuardianAPI.PLUGIN_VERSION")
                .isEqualTo(GuardianAPI.PLUGIN_VERSION);
    }

    private static Path findRepoRoot() {
        Path dir = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        while (dir != null) {
            if (Files.isRegularFile(dir.resolve("settings.gradle"))
                    && Files.isRegularFile(dir.resolve("gradle.properties"))) {
                return dir;
            }
            dir = dir.getParent();
        }
        throw new IllegalStateException("Unable to locate repository root from " + System.getProperty("user.dir"));
    }
}
```

## Every place a version literal hides

`mod_version` and `GuardianAPI.PLUGIN_VERSION` are the two the test above pins, and they
are not the whole set. A bump that updates only those ships an artifact that misreports
itself. Audit all of these in one pass before declaring a version ready:

| Site | How it drifts |
|---|---|
| `gradle.properties#mod_version` | the source of truth; update first |
| `GuardianAPI.PLUGIN_VERSION` | a public constant; the sync test catches it |
| release workflow's CHANGELOG-section extractor | hardcodes `## [x.y.z]`, so the tag ships the *previous* version's notes |
| tests asserting the current release section | pin a literal section name and a section-range end marker |
| docs / catalogue metadata | a `done`/`open` or version figure duplicated in a build script |

```bash
# The release-notes extractor is the one that fails silently: a stale awk pattern
# still produces valid-looking notes, from the wrong release.
grep -nE '## \\\\?\[[0-9]+\\.[0-9]+\\.[0-9]+\\]' .github/workflows/release.yml
```

**Confirm the version inside the artifact, not just in its filename.** The filename is a
Gradle convention; the loader reads the manifest.

```bash
unzip -p <jar> META-INF/mods.toml | grep -m1 '^version'
# fabric:  unzip -p <jar> fabric.mod.json | grep -o '"version": *"[^"]*"'
```

### A version bump legitimately reddens the suite

Expect the sync test and any test pinning the previous release section to fail on a bump.
That is the guard working. Update the *expectations that pin the release identity* — not
the version constants — and say which you changed. Never "fix" a sync failure by reverting
the constant.

Related trap: a docs test that asserts a workflow contains a version literal will keep
passing on a stale workflow if it hardcodes the same stale version. Assert the *current*
section and assert the *absence* of the previous one, so the test fails when the workflow
is not updated:

```java
assertThat(workflow).contains("## \\[2\\.3\\.0\\]").doesNotContain("## \\[2\\.2\\.0\\]");
```

## Publishing the release: three things that silently ship wrong

**1. Link to the asset name that exists.** Release assets are the uploaded filenames, not
a convention. A docs page that links `…/download/v<ver>/SHA256SUMS` 404s when the uploaded
file is `SHA256SUMS.txt`, and nothing in the build or the gate notices because the prose
reads correctly. When updating install links, re-derive every filename from
`gh release view <tag> --json assets` rather than from the previous release's markup.

**2. Prove the release is reachable, not just created.** `gh release create` printing a URL
is request evidence. Verify the artifact the way a user will fetch it:

```bash
curl -sL -o /tmp/dl.jar -w '%{http_code} %{size_download}\n' \
  https://github.com/<org>/<repo>/releases/download/v<ver>/<exact-asset>.jar
sha256sum /tmp/dl.jar   # must equal the published SHA256SUMS entry
```

A download whose hash matches the published checksum is the only proof that the asset
uploaded intact; a size match alone is not.

**3. A version string can live in the site builder, not the markdown.** A docs generator
that holds the release version in a `MODS` table renders the header, page title and footer
from *that*, so editing the install page's links leaves every page still advertising the
previous release. Grep the rendered page for the old version after deploying and expect
zero hits; if the page still shows it, fix the builder's data, not the prose.

**4. Re-listing assets after `gh release edit` catches strays.** Editing notes is not a
pure text operation in practice — a release can end up holding both `SHA256SUMS` and
`SHA256SUMS.txt`, or the same jar twice. A duplicate checksum file is worse than a missing
one: it lets a reader verify against the wrong data. After any release edit, re-read
`gh release view <tag> --json assets` and confirm the set is exactly what you intended.

## Renumbering a release line is a new release, not a relabel

When asked for a different version number on already-published content, **confirm the
target before touching anything.** A request to "make it X.Y.Z" can mean a fresh line, a
correction to a typo, or a misremembered number — and the three have different fallout:

- Renumbering **rewrites release identity**. The old tag, GitHub release, and every
  CurseForge file under the previous number stay live and now describe content that also
  exists under a new number. Two public version numbers for one byte-identical build is a
  support problem, not a cosmetic one.
- Renumbering **is not a fix release.** If the new number is meant to carry additional
  work, that work needs its own entry, its own tests, and its own artifact check — a
  renamed build is not evidence the extra fix is in it.
- The changelog gains an entry **for the new number** even when the content is identical;
  say plainly that it is a renumber of an existing release so nobody reads it as new work.

Check `grep -nE '^## \[[0-9]' CHANGELOG.md` and `git tag --sort=-v:refname` first. If the
requested number skips several minor versions with no entries behind them, that is the
signal to ask which content belongs where — not to invent intermediate release sections.

## Hotfix vs version bump: decide by blast radius

The owner's rule, applied without asking:

- **Fix touches every lane -> bump the version** (proper patch release, full artifact set).
- **Fix touches one lane -> ship a `.hf` file under the current version** and leave the
  other lanes' artifacts untouched.

Determine the radius from the tree, not from the symptom. A mixin or a mutator helper
lives in a per-cell directory, so a defect there is one lane even when the *class* of bug
could have been duplicated. Check the actual file:

```bash
find . -name '<TheClass>.java' -not -path '*/build/*'          # how many cells
find . -name '<TheClass>.java' -not -path '*/build/*' | sed 's|/src/main.*||'
grep -rl '<TheClass>' --include='*.mixins.json' . | grep -v build   # registered where
```

A `.hf` file keeps the internal version string at the released value and carries the
marker only in the filename:

```
vonixguardian-forge-1.18.2-2.3.1hf.jar     # manifest still says 2.3.1
```

Reasons this shape is right: the other twelve artifacts are byte-identical and nobody
should re-download them; the changelog gets a separate `[<ver>hf]` section with its own
verification block; and the owner can tell the two 1.18.2 Forge files apart at a glance,
which is exactly the ambiguity that makes someone install the broken one.

State explicitly in the notes that the fix covers one lane and the rest are unaffected —
otherwise a reader assumes they need all thirteen again.

## Session note

Packet 03 in `/tmp/vg-ultracode-20260704T043113Z/03-version-sync` shipped exactly this as a test-only guard. Targeted run passed: `BUILD SUCCESSFUL`; `GuardianAPIVersionSyncTest > pluginVersion_matches_root_gradle_properties_modVersion() PASSED`. Existing rollback tests emitted unrelated unchecked Mockito varargs warnings during `compileTestJava`.
