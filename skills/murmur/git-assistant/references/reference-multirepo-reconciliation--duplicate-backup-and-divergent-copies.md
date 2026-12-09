<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Reference: Multi-repo reconciliation — duplicate, backup, and divergent copies

Use when an account, org, or local workspace holds more than one copy of the
same project (naming variants like `<project>` vs `<project>-backup`,
`-vps-backup`, `-archive`, `-snapshot`, or a swept/rsynced copy), and the owner
wants "the latest version of each, one copy".

### The default the owner actually wants

**Default to CONSOLIDATE AND DROP, not preserve-and-reconcile.** When an owner
says a folder list has duplicates and asks for the latest version, they want
the end state to be one canonical copy per project with the redundant copies gone.
They generally do NOT want a merge history, a recovery branch, or a preserved
twin.

Proposing to preserve both copies, graft histories, or keep a recovery ref reads
as refusing the request. Do the simple thing first; escalate complexity only for
the specific cases that provably cannot be consolidated, and say plainly which
those are.

Sequence that matches the request:
1. Determine which copy is LATEST per project (not which is older).
2. Make the canonical copy current by fast-forwarding it from the newer copy.
3. Prove the newer copy's content is contained in the canonical copy.
4. Delete the redundant copy.

Only where step 2 is impossible (unrelated histories) keep a second artifact,
and scope the caveat to that project alone.

### Containment proof before any deletion

Never delete a duplicate on a name or date heuristic. Prove the soon-to-be-removed
copy's tip is reachable from the kept copy, then remove.

```bash
# containment: is the backup tip an ancestor of (or equal to) the kept repo's HEAD?
cb=$(git -C "$backup" rev-parse HEAD)
git -C "$keep" merge-base --is-ancestor "$cb" HEAD && echo CONTAINED || echo NOT-CONTAINED
```

Also treat a fetched ref as containment: if the backup tip equals a ref already
present in the kept repo (`refs/heads/recovery/*`), its content is preserved even
when it is not an ancestor of HEAD.

Record each removal with the bytes freed and the kept tip, so the operation is
reportable and auditable.

### Latest-version detection — do not trust names or dates

Backup/snapshot copies are frequently NEWER than the clean-named repo, because a
sweep re-initialised a fresh repository instead of pushing to the existing one.
Rank by commit ancestry and content, never by name:

```bash
# commits the candidate has that the other lacks, and the file impact
git -C "$a" rev-list --count "$b..$a"
git -C "$a" diff --stat "$b" "$a" | tail -5
```

A "backup" holding dozens of files and thousands of lines the clean repo lacks is
live development, not a snapshot. Volunteer this finding — an owner who believes
the backup is disposable will otherwise lose that work.

### Fast-forwarding a canonical repo from a sibling local clone

`git fetch <path>` treats a bare relative name as a REMOTE name. Use an ABSOLUTE
path, or the fetch fails with `does not appear to be a git repository` even though
the directory exists:

```bash
# WRONG: resolved as a remote named "proj-backup"
git -C "$keep" fetch "$backup_basename" "$branch"
# RIGHT: absolute path
cbhead=$(git -C "$backup" rev-parse HEAD)
git -C "$keep" fetch "/abs/path/to/$backup" "$(git -C "$backup" rev-parse --abbrev-ref HEAD)"
git -C "$keep" merge --ff-only "$cbhead"
```

Log the pre-merge SHA for every fast-forward so each one is individually
revertible (`git reset --hard <old-sha>`).

### Unrelated histories (a sweep re-initialised the repo)

When `git merge-base` reports no common ancestor, the two trees are independent
projects that merely share a name. They cannot be merged or fast-forwarded.

Do NOT hand-merge source trees. Attach the orphan's history as an explicitly
named ref on the canonical repo so nothing is lost and no branch is overwritten:

```bash
git -C "$keep" fetch "/abs/path/to/$orphan" "\
  $(git -C "$orphan" rev-parse --abbrev-ref HEAD):refs/heads/recovery/<sweep-or-date>"
```

Then report the recovery ref by name and tip commit. Promoting it to the default
branch is a separate, deliberate graft that requires the owner's explicit call —
never do it silently as part of a cleanup.

### Private repositories: 404 means unauthorized, not absent

An unauthenticated HTTP check (`curl https://github.com/<org>/<repo>`, or an
unauthenticated GitHub API call) returns **404 for a private repo that exists**.
False "missing repository" reports follow directly from this.

Always verify existence through the authenticated `gh` on a host that holds the
credentials:

```bash
gh api repos/OWNER/REPO --jq '.full_name + " | pushed=" + .pushed_at'
```

Keep read-only remote checks (existence, pushedAt, visibility) on `gh`; reserve
`curl` for genuinely public endpoints. State a false-missing correction plainly
when your earlier report was wrong.

Batch the checks: collect distinct origin slugs locally, copy one list to the
authenticated host, and loop `gh api` there in a single call. One SSH round-trip
per slug is slow enough to time out on a few dozen repos.

### Slug parsing pitfall

Stripping `github.com/` from a remote URL with a greedy pattern can leave a
trailing `.git`, producing a slug that does not resolve and looks like a missing
repo. Strip the suffix explicitly:

```bash
sed -E 's#.*github\.com[/:]([^/]+/[^/.]+)(\.git)?#\1#'
```

### Reporting shape for this class of work

Separate the three outcomes, and never let one imply another:
- **consolidated** — redundant copies removed, with containment proof;
- **needs a decision** — unrelated histories / no counterpart, with the exact ref
  or path that preserves the work;
- **unverifiable** — remotes whose existence could not be confirmed.

Flag work that exists ONLY locally (uncommitted trees, no remote) as at-risk when
a machine cutover is coming; that is the part a migration silently loses.
