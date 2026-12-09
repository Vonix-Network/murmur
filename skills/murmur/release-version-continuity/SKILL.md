---
name: release-version-continuity
description: Use for cross-project release versioning.
license: MIT
author: Hermes curator
version: 1.2.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/release-version-continuity sha256:8ff9d2285e1aa520; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Release version continuity

Use this class-level workflow for any project that is preparing, accepting, pushing, tagging, publishing, or reconciling a release. It applies across Vonix projects; it is not limited to Minecraft or one release number.

## Contract

- Every project follows **Keep a Changelog 1.1.0** and **Semantic Versioning**.
- Version continuity is a live-state property: reconcile repository metadata, local tags, remote releases/tags, deployed/published state, and relevant durable project/session history before freezing or publishing.
- A candidate, acceptance record, source push, tag, release, deployment, and published artifact are separate states.
- Hermes accepts only the exact candidate supported by fresh deterministic gates and one independent read-only verifier. Acceptance never authorizes push, tag, release, upload, deployment, restart, migration, messaging, or other external effects.
- Workers and reviewers return candidates/recommendations. Hermes owns candidate pins, acceptance, effect separation, and owner-facing continuity records.

## Required workflow

1. **Resolve identity and authority.** Pin project/repository root, default branch, release line, target version, supported artifact matrix, current deployed/published version, dirty-tree policy, allowed paths, forbidden effects, and named owner authority. Read repository instructions and preserve unrelated changes. Confirm the tree is actually a git repository with a live remote: a deployed directory with no `.git` and no remote is not a release surface, and no version or changelog claim about it can be verified or rolled back.
2. **Reconcile version history.** Enumerate local release tags and the live remote release/tag set. Read the relevant project profile/session continuity records. Record the latest development candidate separately from the latest published/deployed release.
3. **Run the changelog gate.** Require `[Unreleased]` first; release headings must be SemVer labels with descending dates; every published version needs a dedicated heading or explicit historical summary; prereleases remain represented; immutable prior release sections remain intact. Check duplicate/continued category drift and ensure release docs describe only observed changes. Write entries for observable behaviour — what a user or operator sees change — not a commit log, and keep a `Known limitations` block so a defect with a known boundary is stated rather than implied fixed. The file must be structurally Keep a Changelog 1.1.0, not merely "a changelog":
   - `# Changelog` title, then the intro sentence plus the two links (Keep a Changelog, Semantic Versioning).
   - `## [Unreleased]` present even when empty.
   - Only the six canonical subsections, in this order: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`. Invented headings (`Not yet ported`, `Known issues`, `Notes`) belong in the README or a docs file, not inside a release entry.
   - A comparison-link block at the bottom, `[Unreleased]: …/compare/v<latest>...HEAD` and one `[x.y.z]: …/compare/v<prev>...v<x.y.z>` per release.
   - `### Fixed` means "defect in released behaviour"; a change of defaults or of a config key goes under `### Changed` even when it was motivated by a bug, because that is what an operator has to react to.
   - Before committing, grep your own new entry for `^###` and delete every heading outside the six. `Notes`, `Known issues` and `Compatibility` are the ones that slip in when a caveat feels important — fold the text into the canonical heading that fits, or move it to the README. The rule above is easy to state and easy to break in the same commit that cites it.
4. **Inventory all version surfaces.** Check build properties, embedded metadata, artifact filenames, README/comparison/release notes, loader metadata, tags, release title, and any project-specific version constants. Do not infer an artifact count from an older release; derive it from the pinned supported-cell matrix.
5. **Freeze last.** Make all source, test, documentation, changelog, and version edits before building the final candidate. Generate a canonical successor pin only after the tree is quiescent. Bind source manifest, artifact manifest, hashes, gates, verifier packet, and release notes to the exact commit/tree.
6. **Invalidate on material change.** Any change to source, documentation, changelog, version metadata, support files, generated artifacts, scope, or requirements after a manifest/hash/runtime/verifier gate invalidates dependent evidence. Issue a successor pin; rebuild affected artifacts; regenerate manifests/hashes; rerun affected deterministic gates; obtain a fresh independent review. Never edit frozen evidence in place or reuse a prior verdict by assumption.
7. **Verify exact identity.** Parent checks recompute the canonical pin digest, commit/tree, source path set, dirty-tree exclusions, artifact count, metadata, archive validity, raw-byte hashes, and all required test/build matrix results. The independent verifier reads the exact candidate in a separate read-only execution and returns a structured recommendation with `mutations_made: false`.
8. **Record separate states.** Write Hermes acceptance with candidate/pin/verifier hashes and explicit unavailable runtime evidence. Update durable coordination/project handoff with latest development and published/deployed versions. Do not call a candidate released because it is accepted locally.
9. **Apply authorized publication effects only.** Before push/tag/release/upload, reread the live remote target and existing release/tag state immediately before the effect. Require explicit owner authority naming repository, branch, tag/version, and effect. Freeze the final release title/body and exact asset basenames before the write. Afterward, independently read back remote refs, release metadata, asset count, sizes, hashes, bytes, and the exact release body. If a docs-only title/body mismatch occurs while the tag and assets are exact, use the provider's in-place metadata edit under the same owner authority and read it back; never re-upload artifacts or create a duplicate release for a metadata-only defect.

## Choosing the version: behaviour change is a MINOR bump

**Declare the public interface, then the bump becomes mechanical.** Write into the changelog intro and
the README what counts as this project's public interface — for a plugin, the artifact plus the
configuration file it generates; for a service, its HTTP/API contract plus env keys. State the rule that
follows from it: *a new or changed config key or default is MINOR; a backwards-compatible fix is PATCH*.
Without that declaration every release re-litigates the bump from feeling, and a config-key rename ships
as a patch while operators' files silently change meaning.

**A published tag is never rewritten to correct a mis-bump.** If a release already shipped under too low
a number, record the deviation inside that release's entry (what changed and which number it should have
carried) and apply the rule from the next release on. Rewriting history makes every later "fixed in
x.y.z" report unresolvable, and the honest note costs one line.

### Crossing `0.y.z` → `1.0.0` is a policy statement, not a big patch.

While the major version is 0 there
is no promised stability and only the project's own convention restrains the bump; the moment the owner
declares the artifact stable, rewrite the changelog intro *and* the README to say so explicitly ("breaking
change is MAJOR, new key/feature is MINOR, fix is PATCH") and name the public interface it applies to. A
breaking config or command change after that point is a MAJOR bump — the initial-development cover that
allowed it earlier no longer applies, and a 1.x minor that breaks operators is a broken promise rather
than a convention slip.

**Do not argue against a version the owner has already named.** When the owner says "this is 1.0.0", the
version is decided; SemVer gives them the right to declare stability at any time, and the skill's job is
to carry the *consequences* of the decision into the release artefacts, not to re-open it. Raise the
counter-argument at most once, in one short paragraph with the reason (usually: what a 1.0.0 promise now
forbids), then comply and record that the call was the owner's. A spec that keeps re-litigating a settled
version wastes a turn per release and reads as an assistant that will not take an instruction.

The consequence that actually needs writing down: **declaring 1.0.0 is a promise about breakage going
forward, not a claim that the product is finished.** If the release note says 1.0.0 while the known-gaps
section lists missing capabilities, both can be true — but the note must state the public interface the
number now guarantees, or the next breaking change has no contract to break.

When the owner names a version, check it against what the change actually does
before writing it into metadata. The common error is under-bumping a
**behavioural fix** to a patch, because it feels like a bugfix.

- **A change to observable behaviour is MINOR.** Fixing a data-loss defect by
  changing write durability, altering a default, or removing an opt-out all
  change what the artifact *does*. That is `x.H+1.0`, not `x.y.P+1`. Say so and
  give the reason — the owner may have proposed the patch number.
- **Patch (`x.y.P+1`) is for fixes that restore intended behaviour with no new
  observable contract**, plus docs/packaging.
- **Removing a user-reachable setting is behaviour, not cleanup.** It changes the
  configuration surface, so it is MINOR at least; if it also changes a default a
  user relied on, state that the old behaviour is gone rather than silently
  dropping it.

### A version that was ever published, deployed, or rolled back is spent

Never re-issue a materially different artifact under a version string that has
already left the machine. Once a build has been published, deployed to a live
server, or rolled back, its version number now denotes a *specific* set of bytes in
someone else's history — the incident record, a support thread, a player's report.
Shipping different bytes under that same number makes every later reference
ambiguous: "it was broken on 1.1.1" can no longer be resolved to an artifact, and a
re-test of the "fixed 1.1.1" cannot be distinguished from a re-test of the one that
failed.

- **Any material re-cut takes the next version, including a same-day repair of an
  unreleased-but-deployed build.** A behaviour or packaging change is not a
  "rebuild"; the previous number is already spent.
- **Identify a hand-off artifact by hash, never by version, when the version string
  is unavoidably shared.** State both and say which one to trust (`sha256 704dda0f…,
  1,086,964 bytes`), and warn the operator that a same-named jar already exists on
their side so a stale copy is not mistaken for this one.
- **Raise the bump in the hand-off, not after the test.** Tell the owner that the
  next artifact should carry a new version, why the current string is ambiguous, and
  what a bump costs (rebuild plus a fresh gate and review, because a rebuild is a new
  artifact identity). Leaving it silently on the old number means the incident
  record and the next test both lose their anchor.

### Stale version pins in tests are a gate, not noise

A project that pins its own version (CI artifact-name consistency, a product
identity contract, a `gradle.properties` assertion) will **fail its gate the
moment you bump**. Expect these failures and treat them as real work:

1. Run the full gate and enumerate every failure before assuming they are only
   version pins. One of them will be something else.
2. Patch each version fixture to the new value — do not delete or weaken the
   assertion; the pin is what keeps artifact names coherent.
3. **Read every non-version failure closely: a stale test may be asserting the
   exact defect you just fixed.** A contract test that checks for the old, weaker
   implementation is not incidental breakage — it is the encoded old behaviour,
   and it must be replaced with an assertion of the new invariant, not merely
   re-pointed at a renamed symbol.

Report the corrected test count honestly (e.g. "N tests, 0 failures" after fixing
M pre-existing fixture breakages), and name which assertions you changed and why.

## Contract scope versus milestone scope

At planning and freeze time, record three separate matrices: `PROGRAM_TARGET_MATRIX` (what the release line promises), `MILESTONE_MATRIX` (what the current implementation slice changes), and `RELEASE_ARTIFACT_MATRIX` (what this exact tag will publish).

- Never let a narrower implementation milestone silently become the release target. If the program target is broader than the milestone, the candidate is partial and must be labeled partial.
- A partial-matrix publication requires explicit owner authority naming the exact cells, tag/version, and preview status. Do not infer that authority from “ready,” milestone acceptance, a successful one-cell build, or source/version metadata changes in other cells.
- If the owner expectation, plan contract, milestone scope, and release matrix disagree, stop before publication and reconcile them against the plan, candidate manifest, release pin, and supported-cell inventory.
- Metadata-only edits in other cells do not count as completed cell updates; each published cell needs its own build, artifact identity, and required gates.
- A valid partial preview must state the omitted cells and must not be presented as satisfying the broader release contract. Do not append unverified artifacts to an immutable release; create a successor candidate with the complete matrix, fresh gates, and fresh independent verification.

## Multi-artifact release rule

For a matrix release, define primary artifacts from the exact supported cells at freeze time. Exclude sources and derivative outputs such as `-sources`, `-slim`, `-all`, `-shadow`, or documentation jars unless explicitly part of the release contract. The source manifest, artifact manifest, local upload set, remote asset set, and read-back verification must agree on count and identity.

## External publication closure

For GitHub or another artifact host, treat the immutable tag/ref, release metadata, remote asset names, downloaded bytes, and checksum file as separate read-back properties. Verify the peeled tag commit/tree, public/non-draft state, exact title/body, declared asset count, final basenames, byte sizes, and independent downloads. Use downloaded-byte hashes plus the frozen `SHA256SUMS` as the artifact identity check. If an API-provided digest or size conflicts with an independently downloaded file whose bytes, size, and checksum match the frozen candidate, preserve the discrepancy in the effect record and do not silently replace or re-upload the asset; the provider metadata field is inconsistent, not permission to create a duplicate.

For downstream catalogs such as CurseForge, resolve the live Minecraft-version group, loader group, and client/server environment group separately. Same-named versions can belong to different dependency groups. Run a no-effect metadata preview when the exact route shape is not already proven; treat invalid-dependency or missing-version-group responses as metadata-only failures, issue a metadata successor, and do not retry the rejected tuple. After a successful bounded batch, preserve every returned file ID, hash, and size; never re-upload an existing artifact to repair only its changelog or display metadata. A public page/download `403` means provider creation is confirmed but public visibility is unverified; report that boundary explicitly.

When publishing a matrix release, write a separate public changelog for each artifact/cell when the owner asks for per-version detail. Make each one readable as a short devlog with the exact Minecraft/loader cell, `Added`, `Changed`, `Fixed`, and `Compatibility` sections, concrete implementation areas, verification scope, and known limits. Keep Hermes paths, internal candidate pins, verifier machinery, credential details, and unsupported production claims out of public copy.

## Evidence and reporting

Report:

```text
STATUS=CANDIDATE_COMPLETE|BLOCKED|NEEDS_ESCALATION|FAILED
PROJECT=<canonical project or NONE>
CANDIDATE=<path, ID, commit/tree, canonical pin digest>
LATEST_DEVELOPMENT=<exact candidate/version>
LATEST_PUBLISHED_DEPLOYED=<exact version/ref or NONE>
EVIDENCE=<parent gates, manifests, hashes, verifier, continuity records>
BLOCKERS=<exact authority/evidence/runtime blocker or none>
OWNER_ACTIONS=<separate named effects only>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
```

Never report remote publication, deployment, or a latest-version claim from source presence, a local tag, a successful process, a worker report, or a release API success alone.

## Pitfalls

- **Do not rewrite an existing CHANGELOG to add a release; cut it.** A project that has been in development has a long `[Unreleased]` block that is real content. Overwriting the file to insert a version heading destroys it. Insert the new `## [x.y.z]` heading *above* the existing `[Unreleased]` body (moving that body under the new heading), or append the new section — never `write_file` over a changelog you have not read end to end. If a write tool refuses for staleness, that refusal is correct: read the file, then patch.
- **A release note that lists only what works is a sales document.** Pair the release entry with an explicit known-gaps/know-limitations block naming what this version does *not* do, and — where the project's own internal audit was wrong — a corrections line stating what was previously claimed and disproved. A changelog that admits a defect costs one line; a release that hides one costs the operator's trust in every other line.
- **Verify the push by read-back, not by the CLI's exit code.** Compare the local commit to the remote one (`git rev-parse HEAD` against the host's commit API), confirm the visibility is what you intended (`gh repo view --json visibility`), and count the remote tree rather than trusting the local one — a `.gitignore` that under-matched shows up as a remote file count in the thousands. Confirm the excluded directories are absent remotely, not merely ignored locally.
- Claiming changelog or version continuity for a tree that is not under version control: deployed content with no `.git` and no remote cannot be diffed, tagged, or rolled back, and until an initial commit exists the `CHANGELOG.md` file is the only history there is. Say that plainly instead of reporting a release state.
- Repairing a missing historical changelog section after review and continuing to use the old artifact hashes/verdict.
- Treating `[Unreleased]` placement or missing remote-version coverage as cosmetic when release notes are part of the candidate.
- Shipping a changelog with invented subsection headings, a missing `[Unreleased]` section, or no comparison-link block: reviewers and tooling read the file structurally, and a free-form file is not a Keep a Changelog file no matter how accurate its prose.
- Reusing an old release's artifact count for a changed matrix.
- Confusing the latest local development commit with the latest published/deployed version.
- Treating acceptance as owner authorization for GitHub or downstream publication.
- Creating a new public tag over an immutable prior tag instead of using the next SemVer release.
- Trusting a remote release/tag listing without reading back the exact target ref, release metadata, assets, and downloaded bytes.
- Preserving credentials or protected payloads in manifests, briefs, logs, or continuity records.

## Reusable reference

See `references/successor-pin-and-changelog-reconciliation.md` for the condensed r59-derived recipe, validation checklist, and failure/recovery boundaries.
