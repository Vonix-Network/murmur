# Git worktree and shared-repository deletion safety

Use this reference before deleting any Git tree that may share a repository with another tree — candidate worktrees, release checkouts, scratch clones, and dated build roots in one work directory.

## The pivot rule: a `.git` FILE is a satellite, a `.git` DIRECTORY is a host

A normal checkout has a `.git` **directory**. A linked worktree has a `.git` **file** containing one line of the form `gitdir: /path/to/host/.git/worktrees/<name>`.

Identify the host before deleting anything:

```bash
ls -la <tree>/.git                      # directory = host; regular file = satellite
cat <tree>/.git                          # if a file: prints the gitdir pointer
ls -d <tree>/.git/worktrees/* 2>/dev/null # a host lists its satellites here
```

**Deleting the HOST destroys every satellite's repository metadata, even though the satellite's working files survive.** The reverse is not equivalent: deleting a satellite leaves the host healthy, but you must unregister it or the host keeps a stale `worktrees/` entry.

Commits and branches being shared does **not** imply which tree owns the repository. Two trees can sit at the same commit with one hosting the other. Resolve the pointer explicitly — never infer ownership from path names, directory size, or which tree looks "canonical".

## Why the naive `git -C <tree> worktree list` is a trap

`git worktree list` run from a satellite prints the whole family, including the host's own path, which invites naming the wrong target. Worse, a satellite whose host is already gone makes **every** git command in that directory fail:

```
fatal: not a git repository: /path/to/host/.git/worktrees/<name>
```

A broken pointer poisons `git ls-remote`, `git status`, and `git fsck` alike, so you cannot even query the remote from inside that directory. **Run recovery and remote queries from a clean directory** (e.g. `cd /root`) against the remote URL directly:

```bash
git ls-remote --heads <remote-url>
git ls-remote --tags <remote-url>
```

## Mandatory pre-deletion remote gate

Before deleting any Git tree, verify that every ref the tree uniquely holds is durable at its authoritative remote. Local tracking refs are **not** authoritative — they are stale until fetched. Use fresh `ls-remote` output as the source of truth:

```bash
cd <tree>
git ls-remote --heads origin > /tmp/heads.txt
git ls-remote --tags  origin > /tmp/tags.txt
# every local branch that is NOT on the remote is a deletion blocker
for b in $(git for-each-ref --format='%(refname:short)' refs/heads); do
  git ls-remote --exit-code --heads origin "$b" >/dev/null 2>&1 \
    || echo "LOCAL-ONLY (BLOCKER): $b"
done
```

Push local-only branches, commit or archive uncommitted work, and re-verify before deletion. This gate is what makes an accidental host deletion recoverable: if every ref is confirmed on the remote, the tree can be re-cloned.

## Deletion order for a worktree family

1. Build the allowlist and record, for each tree, whether `.git` is a file or directory and where its pointer resolves.
2. Identify the host. The host is deleted **last**, or retained as the keeper.
3. Unregister satellites from the host before removing their directories, so the host does not retain stale entries:

```bash
git -C <host> worktree remove --force <satellite-path>
git -C <host> worktree prune -v
```

4. A tree that reports `is a main working tree` during `worktree remove` is **itself a host** — it cannot be unregistered from another repository and must be handled as a primary tree.
5. Delete leaf trees first, then the host only if it is not the keeper.

If the intended keeper turns out to be a satellite, **re-parent it before deleting the host**: move the host's `.git` directory to the keeper (or re-clone the keeper from the remote and re-checkout its branch), then verify with `git rev-parse --is-inside-work-tree`, `git fsck`, and a branch-to-remote SHA comparison.

## Recovery when the host is already deleted

1. **Stop.** Do not delete further paths; the state is no longer as classified.
2. Confirm the remote still holds every ref (`git ls-remote` from a clean directory). If it does, nothing is lost.
3. Move the orphaned satellite aside and re-clone the repository into place:

```bash
mv "$KEEPER" "$KEEPER.broken-pointer-$(date -u +%Y%m%dT%H%M%SZ)"
git clone <remote-url> "$KEEPER"
```

4. Recreate each working branch from its remote counterpart and check out the intended branch:

```bash
git -C "$KEEPER" branch "$b" "origin/$b"
git -C "$KEEPER" checkout <intended-branch>
```

5. Verify before discarding the moved-aside tree: `git fsck` reports zero errors, every local branch SHA equals its remote SHA, and the moved tree holds no unique files (compare source-file counts and top-level entries, ignoring `build/` and caches). Only then remove the remnant.

## Reporting

State the repository identity, the host/satellite relationship, every ref confirmed on the remote, the exact paths removed, and any tree retained as keeper. If a host was deleted and restored, report it plainly with the verification evidence rather than presenting the end state as an uncomplicated success.
