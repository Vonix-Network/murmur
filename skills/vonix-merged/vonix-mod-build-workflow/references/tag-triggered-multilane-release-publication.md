# Tag-triggered multi-lane release publication

Use when a Vonix mod repo publishes through a tag-triggered CI workflow (`.github/workflows/release.yml`) that builds one jar per Minecraft/loader cell and the CI itself creates the GitHub release. Pushing the tag is a publication event (R4): pin it, review it, then push.

## Sequence

1. **Pin the candidate.** Resolve the repo's current release commit, confirm the version is synced everywhere, and confirm no tag/release already exists for that version (check both local `git tag -l` and `git ls-remote --tags origin <tag>`).
2. **Verify version sync across every lane.** Read `mod_version` from every cell's `gradle.properties` (the CI computes each asset name from its own directory's `gradle.properties`, so a single stale lane produces a mixed-version release). Do this name-only, from the pinned commit.
3. **Verify the workflow's failure gates cover every lane the repo contract names** — see the gate-coverage defect below.
4. **Independent read-only review of the pinned commit before tagging.** Clone that exact commit locally (`git init` + `git fetch --depth 1 <url> <sha>` + `git checkout FETCH_HEAD`), remove the clone's remote so no push path exists, and brief a separate-lineage verifier to falsify release readiness. Verify the clone's tree hash matches the remote commit's tree hash.
5. **Push the tag** only after the review clears, asserting the commit sha and tag absence inside the same command. Annotated and lightweight both work; the GitHub API returns the *tag object* sha for annotated tags, so resolve `object.sha`/`git rev-parse` to the commit when reporting.
6. **Verify the run, not just the conclusion.** Fetch the run and its jobs; then read the job logs to prove the gates actually executed (step 4 of the gate check below).
7. **Verify the published artifacts independently.** Count and state the assets, download `SHA256SUMS` plus a spread of jars (at least one per loader family and one standalone lane), run `sha256sum -c`, and read each jar's own `mod_id`/version metadata and any required archive entries.
8. **Replace the CI-generated notes.** Tag-triggered workflows usually emit generic boilerplate. `PATCH /repos/<org>/<repo>/releases/<id>` with the real `name` and the changelog section as `body`, then read the release back.

## Gate-coverage defect (the one that blocked a real release)

A release workflow's archive/regression gate is often keyed on an incidental attribute (`if [ "${{ matrix.loader }}" = "fabric" ]`). When the repo contract requires the check for *every* shaded artifact, that keying silently exempts the sibling lanes: they can publish without ever passing the gate.

- Fix by giving each matrix cell an explicit `shaded: 'true'|'false'` field and keying the gate on that field, so coverage is auditable per cell rather than inferred from a loader name.
- An independent review found this in one round; the parent had already read the same file and missed it. Do not skip the pre-tag review on the theory that the CI is the gate — CI can only enforce the checks it was written to enforce.

## One gate, every lane — with a packaging-appropriate check

"No lane is exempt" is the owner's requirement, and it is easy to satisfy it only on paper. Lanes in the same repo can bundle dependencies two different ways, and a check written for one mechanism silently fails or silently skips the other:

- **shadow/relocated** lanes (Architectury-style): the dependency's classes are rewritten into `network/<group>/shadow/...` inside the mod jar. Check the exact relocated class exists *and* that no unrelocated `org/<dep>/` entry remains — relocation is the contract, so a leaked original path is a defect, not a bonus.
- **jarjar** lanes (standalone NeoForge/ModDevGradle): the dependency is carried as nested jars under `META-INF/jarjar/` (NeoForge's path — Fabric's is `META-INF/jars/`, and a size difference of ~6 MB between sibling lanes is the usual symptom). Check for the nested `…-<dep>-api-*.jar` / `…-<dep>-core-*.jar` entries.

Give each matrix cell an explicit `packaging:` field and dispatch on it in a `case`, with a default branch that fails closed on any unknown value. Verify the classification against the *published* artifacts, not the build files — the build file says what was intended, the jar says what shipped. Then replay the gate locally over every published jar in Python before trusting it in CI.

### Tag/version identity is a separate gate

The artifact filename usually takes its version from `gradle.properties` while the release takes its version from the tag, so nothing links them by default — a repository can publish a release tagged `v2.2.0-rc.1` whose assets are all named `…-2.1.2.jar`. Add both halves:

- in each build cell, fail a tag-triggered run whose `GITHUB_REF_NAME` is not exactly `v<mod_version>` (skip the check for `workflow_dispatch`, which has no tag ref);
- in the release job, reject any staged asset whose filename does not end with `-<tagversion>.jar`, which also catches a lane whose version drifted even under a correct tag.

Also require **exactly one** candidate jar per cell rather than taking `head -n 1` of an ambiguous glob: `find … | head -n 1` under `set -o pipefail` can also fail spuriously on SIGPIPE once `head` exits. Write the candidate list to a file, print it, and assert the count — the printed list is what lets you tell a future "wrong jar shipped" apart from a build failure.

## A green job does not prove a gate ran
A passing gate prints nothing, so a successful matrix does not prove the check executed on the lanes you care about. GitHub echoes each step's resolved script into the job log, so the expanded condition is readable:

```text
gh run view <run-id> --repo <org>/<repo> --log \
  | grep -E 'if \[ "(true|false)" = "true" \]; then' \
  | sed -e 's/\x1b\[[0-9;]*m//g'
```

Expect one line per matrix cell with the job name, and `"true" = "true"` for exactly the cells the gate must cover. Record that as the evidence that the widened gate executed; do not infer it from job success.

## Pitfalls

- `jar tf "$JAR" | grep -Fxq <entry>` inside `set -o pipefail` can false-fail (SIGPIPE aborts `jar tf` once `grep -q` exits). It fails closed, so it cannot publish a bad artifact, but expect a spurious CI failure; the pipe-free form is to write the listing to a file (or use `unzip -l`) and grep the file.
- The release job may assert an exact jar count (`-eq 13`). Adding or removing a lane without updating that assertion fails the publish step after all builds succeeded.
- Verify a *prerelease* lane separately from the stable lane and do not silently mix them: `prerelease: true` on the newest tag is common, and the newest tag is not always the newest stable release (a repo can carry `v2.2.0-rc.1` above a stable `v2.1.2`).
- `sha256sum -c` against a partial download needs a filtered checksum file; do not run the full file against a subset of jars and report the missing-file lines as failures.
