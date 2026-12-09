---
name: git-history-blob-purge
description: Use to remove a file or blob from git history safely.
license: MIT
author: Venix Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/git-history-blob-purge sha256:6053cd0576e8afac; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Purging a file or blob from git history

## When to Use

- A flagged, secret-bearing, or otherwise poisonous file must be removed from *history*, not just
  from HEAD, so a clone of an old commit cannot reintroduce it.
- After remediating HEAD, when `git log --all --find-object=<blob>` still returns commits.
- Any force-push to a shared branch whose purpose is eradication rather than feature work.

## Establish the blast radius before touching anything

```bash
B=<full-40-char-blob-sha>
git log --all --oneline --find-object=$B          # commits that CHANGE it (add/remove)
git for-each-ref --format='%(refname:short)' refs/heads refs/remotes/origin | while read -r r; do
  n=$(git log "$r" --oneline --find-object=$B 2>/dev/null | wc -l); [ "$n" -gt 0 ] && echo "$r $n"
done
```

`--find-object` lists only commits that add or remove the blob. The blob is still present in the
**tree of every commit in between**, so a path-level or blob-level rewrite will touch all of them.
Check which refs are involved before assuming it is only one branch.

Also record: fork count, open PR count, and branch tips' trees. A repo with 0 forks has no
third-party copies inside the host to chase.

## Always build the undo first

```bash
git clone --mirror <url> repo-mirror            # all refs
cd repo-mirror && git bundle create ../pre-purge.bundle --all
git bundle verify ../pre-purge.bundle           # must run INSIDE a repo
```

Record the old tip SHA. Do not proceed until the bundle verifies as "a complete history".

## Rewriting: what actually works

- **`git filter-repo`** is the purpose-built tool; use it when available and trusted.
- **`git filter-branch` is unreliable under MSYS/git-bash on Windows.** It sets `GIT_DIR` to a
  POSIX-style `/c/...` path that native `git.exe` cannot resolve, and fails with
  `fatal: not a git repository: '/c/...'`. It changes nothing when it fails, so the failure is
  safe but easy to miss. Prefer real Linux git, or plumbing.
- **Plumbing rewrite** (portable, no extra tooling): walk `git rev-list --reverse <branch>` and for
  each commit rebuild a tree and use `git commit-tree` with the original author/committer
  name/email/date and message, mapping old parent SHAs to new ones.

## Traps that produce a silently wrong result

- **`git update-index --force-remove` refuses in a bare repo** (`fatal: this operation must be run
  in a work tree`). If stderr is suppressed, the strip silently does nothing and you push an
  unchanged tree. Bare-safe removal:
  `printf '0 %s\t%s\n' 0000000000000000000000000000000000000000 "$path" | git update-index --index-info`
- **An unmapped parent silently truncates history.** If a parent lookup misses (multi-parent merge
  commits, quoting), that commit becomes a root and everything before it becomes unreachable. Assert
  every parent resolves and abort if not.
- **Path-level stripping deletes the *current* file too.** If HEAD already holds a clean version at
  the same path, strip by BLOB: remove a path from a commit's tree only when that path's blob equals
  the poison blob. Otherwise you purge the fix along with the problem.
- **Never suppress stderr of the strip step.** That is precisely the command that fails quietly.

## Assertions to run before pushing

```bash
NEW=$(git rev-list --count <rewritten-tip>)   # MUST equal the original count
[ "$NEW" -eq "$OLD" ] || abort
git log <rewritten-tip> --oneline --find-object=$B | wc -l   # MUST be 0
git ls-tree <rewritten-tip> -- <paths>                        # clean blobs still present
```

Then prove the rewrite changed **history only**: compare the tip *tree* SHA before and after. If
build/binary content is unchanged, the tree SHA is identical — that single comparison rules out
accidental content edits.

## Push, then verify from the other side

### Never push out of a `--mirror` clone (this deleted 76 branches in one command)

A `--mirror` clone sets `remote.origin.mirror=true`, which makes **any** push a *mirror* push: the
remote is forced to match the local refs, so every remote ref the local clone lacks is **DELETED**.
Measured on a live repo: `git push --force --tags origin` from a mirror deleted **76 of 77 branches**
in one command, leaving only `main` (GitHub refused to delete the default branch). Nothing about the
command looks destructive.

- Push with **explicit refspecs only**: `git push origin --force 'refs/heads/*:refs/heads/*'`, and
  first `git config --unset remote.origin.mirror` and `git config --unset push.mirror` so mirror
  behaviour cannot creep back in. `--mirror` cannot be combined with refspecs — if you see
  `fatal: --mirror can't be combined with refspecs`, the *next* command is the dangerous one.
- **Keep a pre-push bundle taken from a fresh fetch of the authoritative remote**
  (`git clone --mirror <url> tmp && git bundle create pre.bundle --all`). That bundle turns ref
  deletion into a one-minute recovery instead of permanent loss.
- **Recovery**: `git clone --bare pre.bundle restore.git`, unset mirror, push the explicit refspec
  back. Verify the restore is **exact, not merely a matching count** — equal counts hide swapped
  tips. Diff the sets and tips: `comm -23`, `comm -13`, and a `join` on ref name comparing SHAs.
- **Never take a push's exit status through a pipe.** `git push ... | tail -6; echo rc=$?` reports
  `tail`'s status, so a hard-failed push reads as `rc=0`. Redirect and read `$?` on the next line.

```bash
git ls-remote <url> > refs-before.txt
git push --force <url> refs/heads/<branch>:refs/heads/<branch>
git ls-remote <url> > refs-after.txt
diff refs-before.txt refs-after.txt      # only the intended refs should differ
```

### A blobs-API 200 is not proof the blob is reachable

Test reachability with an independent fetch, and validate the test with a control:

```bash
git clone --quiet --mirror <url> verify && cd verify
git rev-list --objects --all | grep -c "^$B"      # 0 => no ref reaches it; a clone cannot get it
curl -s -o /dev/null -w '%{http_code}' -H "Authorization: token $T" \
  "https://api.github.com/repos/<o>/<r>/git/blobs/1111111111111111111111111111111111111111"  # expect 404
```

The control matters: the GitHub blobs endpoint returned **200 for the purged payload and 404 for a
nonexistent SHA**, so it *does* discriminate — it serves unreachable-but-retained objects from the
host's object store. Concluding "still in history" from that 200 was wrong, and acting on it wasted a
rewrite and caused the branch-deletion incident above. Reachability = what a fresh mirror can reach,
not what the API will hand back by SHA.

Then **fresh-clone and check** — never trust the pusher's own object store:

```bash
git clone --quiet <url> verify && cd verify
git log --all --oneline --find-object=$B | wc -l   # 0
git cat-file -e $B && echo present || echo absent  # absent
```

## Report honestly about residual copies

- **A force-push removes the blob from reachable history; it does not guarantee erasure from the
  host's internal storage.** Unreachable objects can persist server-side until garbage collection,
  and may remain fetchable by exact SHA for a period. Say this rather than claiming total removal;
  a definitive purge may need a host support request.
- **Your own undo backup still contains the payload.** That is the point of it, but it means the
  file is not gone from your disk. State that, and delete the backup once the result is accepted —
  otherwise the eradication is not complete.
- Purge the local clones too: probe/no-checkout clones carry the blob as *objects* with no working
  file, so a filename-based sweep will not find them. Test with `git cat-file -e <blob>`.
