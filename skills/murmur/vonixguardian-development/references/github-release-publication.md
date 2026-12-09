# Publishing a GitHub release for a multi-cell mod

Companion to `release-gate-audit-recipe.md` (is it shippable?) and
`vg-release-state-verification.md` (did a prior turn already ship it?). This file is
the act of publishing: getting main, the tag, the assets, and the notes consistent.

## The main-worktree collision

`git checkout main` in the feature worktree fails when another worktree already has
it:

```
fatal: 'main' is already used by worktree at '/path/to/original-checkout'
```

That original checkout usually has the owner's own uncommitted work in it. **Do not
clean, stash, or reset it to free the branch** — those are the owner's changes and
resetting them is destructive beyond any authority you have.

Push the finished branch straight onto `main` from the feature worktree instead:

```bash
git push origin feat/<branch>:main --force-with-lease
```

`--force-with-lease` is required when the remote has commits the local branch does
not (an earlier merge, a bot commit); a plain push is rejected as non-fast-forward.
The feature branch must contain everything on `main` or you will drop those commits —
check first:

```bash
git fetch origin main && git rev-list --count origin/main..HEAD   # commits you add
git rev-list --count HEAD..origin/main                            # commits you would DROP - must be 0
```

## Notes come from the CHANGELOG section, not the commit log

Generate the release body from the `## [<version>]` section of `CHANGELOG.md`, the same
source the release workflow extracts. Deriving it from commit subjects publishes a
list of chores instead of a changelog.

```bash
python3 - <<'PY'
import re, pathlib
s = pathlib.Path('CHANGELOG.md').read_text()
m = re.search(r'## \[<version>\].*?(?=\n## \[)', s, re.S)
pathlib.Path('/tmp/rel-notes.md').write_text(m.group(0).replace(m.group(0).splitlines()[0], '').strip())
PY
```

Prepend a short orientation block (what the release is, why it exists, what is and is
not verified, which jar to pick) to the extracted section. The owner reads the top of a
release page; a wall of fix bullets with no summary buries the one thing they need.

Create, then edit:

```bash
gh release create v<ver> <dir>/*.jar <dir>/SHA256SUMS.txt \
  --title "<Name> <ver>" --notes-file /tmp/release.md
gh release edit v<ver> --notes-file /tmp/release.md     # after any changelog correction
```

## A release edit can duplicate an asset

Re-running `create`-style asset arguments against an existing release can leave both
`SHA256SUMS` and `SHA256SUMS.txt` attached. Two checksum files is worse than none: it
makes it likely someone verifies against the wrong one.

```bash
gh release view v<ver> --json assets --jq '[.assets[].name] | map(select(startswith("SHA")))'
gh release delete-asset v<ver> SHA256SUMS -y
```

Always finish by verifying against the published file itself:

```bash
cd <dir> && sha256sum -c SHA256SUMS.txt
```

## Move the tag if the changelog changed after tagging

Tagging before the final changelog commit leaves the tag pointing at a tree whose
`CHANGELOG.md` contradicts the published notes. That is a real inconsistency a reader
can find, and source is what people cite.

```bash
git tag -f -a v<ver> -m "<Name> <ver>" HEAD
git push -f origin v<ver>
git show v<ver>:CHANGELOG.md | grep -m1 '^## \[<ver>\]'
```

**Force-moving a published tag is acceptable only in the window before anyone could
have consumed it** — a release minutes old with no downstream fetch. Once players or a
mirror may hold it, an amended release is the correct move, not a rewritten tag. Say
which you did and why.

## Verify the published artifact, not the local file

A green local build and a `200` from `gh release create` are both transport evidence.
Download the thing a user would download:

```bash
curl -sL -o /tmp/dl.jar \
  https://github.com/<owner>/<repo>/releases/download/v<ver>/<exact-asset-name>
sha256sum /tmp/dl.jar
gh release view v<ver> --json isDraft,isPrerelease,assets --jq '{draft:.isDraft,pre:.isPrerelease,n:(.assets|length)}'
```

Compare that hash to the `SHA256SUMS.txt` you published. This is the only check that
proves the bytes a player receives match the bytes you tested.

## Doc pages hardcode the previous version in three places

After a release, grep the docs source for the old version and expect several
independent hits — install commands, the catalogue/mod entry that feeds the page
header and footer, and the published-API coordinate:

```bash
grep -rn '<old-version>' <docs>/content/ <docs>/scripts/
```

The page header and footer version usually comes from the builder's mod-metadata list,
**not** the markdown, so fixing the install links alone leaves every page still
advertising the previous release. Rebuild, redeploy, then re-grep the live page rather
than the source:

```bash
curl -s https://<host>/<page>/ | grep -c '<old-version>'   # must be 0
```
