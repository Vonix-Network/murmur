# Dirty-tree candidate pinning

Use this pattern before parent gates and again before independent verification.

```bash
ROOT=/path/to/repo
cd "$ROOT"
git rev-parse HEAD
git rev-parse HEAD^{tree}
git diff --binary | sha256sum
git status --short --porcelain=v1
```

The diff hash covers tracked modifications only. Build a canonical path manifest from `git status`; for every untracked/new in-scope file, hash its bytes separately with `sha256sum -- path`. Store those hashes in the pin. Compare the sorted live path manifest and pinned manifest with a symmetric-difference check.

Canonical pin digest:

```python
import hashlib, json
with open(pin_path, encoding="utf-8") as f:
    pin = json.load(f)
pin.pop("pin_digest", None)
canonical = json.dumps(pin, sort_keys=True, separators=(",", ":")).encode()
print("sha256:" + hashlib.sha256(canonical).hexdigest())
```

If any source or artifact changes after pinning, issue a successor pin and rerun affected gates. Do not accept a pin merely because its embedded digest matches itself.

## Declare a freeze the reviewer can independently reproduce

A freeze is only as strong as the reviewer's ability to re-derive it. Two failure modes make a pinned
candidate unverifiable even when nothing was tampered with:

- **Define the aggregate hash method exactly.** An ad-hoc digest over "every java file under these three
directories, hashed and sorted" cannot be reproduced by a reader who chooses a different file set, a
different relative-path convention, or a different sort key. The reviewer reports the aggregate as
unreproducible and its whole hash verdict becomes `false` for a reason unrelated to any defect. Prefer
hashing each declared file individually and listing the per-file digests, or state the aggregate recipe
literally (file set, path form, separator, sort order) beside the value.
- **Hash individual files, not just the tree.** A tree/index hash (`git write-tree`) does not move when a
working-tree file is edited after staging, so a reviewer comparing a tree hash sees no drift while the
bytes it actually read have changed. Publish per-file hashes for the candidate files you name.

Both halves matter: name per-file digests *and* state the recipe. Then a mismatch is actionable drift
rather than an argument about method.

## A freeze the parent breaks is not a freeze

Any parent-side write to the candidate invalidates the reviewer's evidence — including a mutation test.
Disabling a fix to prove a negative control is a write, so sequence it correctly:

- Run mutation/negative controls **before** dispatching a reviewer, or against a **separate copy** of the
tree, never against the frozen candidate while a reviewer is reading it.
- If a reviewer reports per-file hash drift, treat the review as **findings-usable but freeze-invalid**:
the reported defects are still real and worth acting on, but a fresh review of the corrected bytes is
required before acceptance. Do not discard a reviewer's findings merely because the freeze broke, and do
not accept them as verification of the current tree either.
- State the drift explicitly in the owner-facing report. A reviewer that volunteers "hashes did not match"
is the mechanism working; silence about it is how an unpinned candidate gets accepted.

## Never discard a tracked file you have edits in

`git checkout -- <path>` and `git restore <path>` revert the file to HEAD, which deletes your uncommitted
work with no prompt and no recovery. The trap is that the command is fleetingly reasonable: you want to
undo a *generated* side effect, and you reach for the quickest reset.

- **Revert only the build-generated paths, listed explicitly by name.** A Rust `build.rs`-style generator
  rewriting an asset-version file is the common case: `git checkout -- crates/web/web/asset-versions.json
  crates/web/web/asset-versions.rs`. Never run it on the file you are editing.
- **Commit before any bulk reset.** If you need a clean tree while holding edits, commit them (a local
  WIP commit on the candidate branch is fine — amend or keep it) so the reset cannot reach them.
- **Copy before reformatting.** Any command that rewrites a file in place may be followed by a reset that
  wipes your work; keep a `/tmp` copy of the edited file so recovery is a `cp`, not a redo.
- **Verify the edits survived, not just that the tree is clean.** After any revert, grep for a symbol you
  added (`grep -c <new_fn> <file>`). A clean `git status` is equally consistent with "edits reverted" and
  "edits committed", and the difference is a lost hour.

## Formatting a file whose baseline is not clean

Running a whole-file formatter on a legacy file that is not formatter-clean produces a large diff of
pre-existing code, mixing unrelated churn into the candidate and inflating the reviewed bytes. Do not
"fix" it by formatting the whole file, and do not accept it by claiming the noise is harmless.

- **Measure the baseline first**: run the checker against the committed version
  (`git show <base>:<path> > /tmp/base.rs && rustfmt --check --edition 2021 /tmp/base.rs`) and capture its
  diff set. Then run it on your version. `comm -23` the two hunk-line sets: the result is *your* new debt,
  and it should be empty even when the file has dozens of pre-existing complaints.
- **Format only your own added line ranges.** Derive added ranges from the diff hunks
  (`git diff -U0 <base> -- <path>`), run the formatter over the file, and splice back **only** hunks whose
  original lines lie entirely inside those ranges — skip hunks touching pre-existing lines. Then re-run the
  baseline `comm -23` check to confirm zero new debt and an untouched legacy region.
- **State the parity explicitly in the report**: "8 formatting diffs, byte-identical to baseline; zero new"
  is a much stronger claim than "rustfmt is clean", and it is checkable by the reviewer.

## Isolated compatibility/build probes from a dirty checkout

1. Freeze the canonical branch, HEAD, tree, tracked-diff hash, and a per-file path/size/SHA-256 manifest before copying. Recompute them immediately before staging; a pinned historical manifest is not proof that the live dirty checkout still matches.
2. Verify the exact target toolchain from primary sources: game/loader coordinate, plugin version-list or changelog support, Java level, dependency coordinate, wrapper version, and official wrapper-distribution checksum. Plugin-marker resolution or version recognition is not a compile result.
3. Copy only the manifest-listed inputs into a disposable workspace, excluding `.git`, ignored outputs, and build caches. Preserve executable modes (`cp -a` or `shutil.copy2`) as well as bytes; verify every staged path, size, and SHA-256. If executable mode was not preserved, use `bash ./gradlew` and record the deviation rather than changing the canonical checkout.
4. Route `GRADLE_USER_HOME`, `TMPDIR`, and `-Djava.io.tmpdir` to probe-local directories, select the pinned JDK explicitly, then run the exact wrapper command `./gradlew --no-daemon --console=plain clean test build` (or `bash ./gradlew` when the staged wrapper lacks execute permission). Capture full output, exit code, test XML counts, toolchain versions, artifact path/size/hash, and expanded metadata.
5. Inspect the packaged JAR—not only source properties—for loader metadata, target dependency ranges, stale version strings, expected classes/resources, and its SHA-256. A successful build proves compile/package behavior only; keep resource-pack format, client rendering, dedicated-server runtime, and world behavior as separate gates.
6. Preserve Gradle-expanded templates. A raw `neoforge.mods.toml` may contain `${...}` substitutions and `[[dependencies.${mod_id}]]`, which generic TOML validators reject before Gradle processing. Do not quote/rewrite those placeholders to satisfy a pre-build parser; make count-asserted text edits when necessary, run `processResources`, then parse and verify the expanded packaged metadata.
7. Freeze the post-build source manifest, reports, logs, tests, and exact artifact as a successor candidate. Have one independent verifier rehash the candidate and rerun the build in a separate copy/cache; never edit the reviewed candidate, and never carry a predecessor verdict across a material source, metadata, or artifact change.
