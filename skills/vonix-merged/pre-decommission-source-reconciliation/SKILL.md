---
name: pre-decommission-source-reconciliation
description: Use before deleting or decommissioning a source tree.
license: MIT
author: Venix Agent
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/pre-decommission-source-reconciliation sha256:7a0292e5c8217066; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Pre-decommission source reconciliation

## When to Use

- Before `wsl --unregister`, deleting a VM image, or retiring a dev host.
- Before reclaiming space from any working tree you intend to remove.
- When asked "is everything backed up / up to date in GitHub?" before a deletion.
- When two live copies of one project may have diverged and you must pick the canonical one.

Prove, before any irreversible removal, that nothing unique is left and that the copy you intend to
keep is the newest one. "The files are archived" is not the bar.

## The two questions that gate the deletion

1. **Is anything unique?** — commits, branches, and uncommitted files that exist nowhere else.
2. **Is the survivor the newest copy?** — the machine being retired is often *not* the freshest
   source; production servers usually are. Never assume the tree you are deleting is the one to
   promote.

Archive-blob completeness answers neither. It proves recoverability only.

## Step 1 — enumerate every repository, everywhere

Scan all hosts plus the remotes, not just the doomed tree:

```bash
find / -xdev \( -path /proc -o -path /sys -o -path /usr -o -path /var/lib/docker \) -prune -o \
  -type d -name .git -print 2>/dev/null | sed 's|/.git$||' | LC_ALL=C sort
```

A scan that returns **zero** repos is a reachability bug, not a clean result — check identity and
permissions before reporting it. Do not trust a guessed path (`/root/DEV` may not exist on a new
host); scan the whole filesystem.

## Step 2 — branch-level, not HEAD-level

A repo that is clean and level with its upstream can still carry local-only branches. Per repo,
per branch:

```bash
git -C "$r" --no-optional-locks for-each-ref \
  --format='%(refname:short)|%(objectname:short)|%(upstream:short)|%(upstream:track)' refs/heads
git -C "$r" --no-optional-locks rev-parse --verify --quiet "refs/remotes/origin/$b"
git -C "$r" --no-optional-locks rev-list --count "$b" --not --remotes=origin
```

`--no-optional-locks` stops the inspection writing index locks into a tree you may be freezing.
Flag four classes separately: **no remote at all**, **branch absent from origin**, **ahead of
origin**, **uncommitted/untracked work**. "No remote" and "0 commits" are the worst cases — a
project never committed cannot be recovered from GitHub at all.

**A local remote-tracking ref is not proof of remote state.** `refs/remotes/origin/<b>` is a cache
that may be absent, stale, or never fetched. Deciding "this branch is unpushed" from a missing
local tracking ref produced a false finding in practice: one branch reported as unique to the
doomed host was in fact already on the remote at the identical SHA. Confirm every claim about the
remote **against the remote**:

```bash
git ls-remote <url> "refs/heads/<branch>"   # empty output = genuinely absent
```

Do this for each candidate branch before reporting anything as unpushed, and do not mix the two
sources of truth in one table — say which command produced each number.

## Step 3 — choose the survivor by content, not mtime alone

When two live copies have diverged, hash both and diff the hash lists:

```bash
find . -type f -not -path './.git/*' -not -path './node_modules/*' -print0 \
  | xargs -0 sha256sum | LC_ALL=C sort -k2 > /tmp/this-side.sha
```

Compare: identical / diverged / only-here / only-there. For the **diverged** set only, compare
mtimes on both sides and count how many files are newer on each side.

- All diverged files newer on one side → that side is canonical.
- Diverged files newer on *both* sides → genuine fork. Merge file-by-file; do not push either side
  wholesale.
- mtimes on the losing side can reflect the copy, not authorship — confirm with hashes.

## Step 4 — push to the correct places, then read back

**Guard against a vacuously-passing integrity check.** Comparing source and destination counts
testifies to nothing when both are zero. A copy of a repo that has no commits and no tracked files
reports `tracked src=0 dst=0` and passes while the copy was actively failing. Always print the
expected non-zero count and assert on it explicitly, or the gate reads as green on an empty tree.

Per unique artifact pick one target: existing repo (push the branch), new private repo (create,
then push), or local project folder (copy the tree *with* `.git`). **Pushing a stale snapshot to
`main` is worse than leaving it unversioned** — it makes stale bytes look authoritative. Send
historical work to explicitly named branches.

Verify with `git ls-remote <url> <ref>` and read the ref back; never report a push from the push
command's exit status alone. Then check the *pushed tree*, not just the ref: compare the working
file list against `git ls-tree -r --name-only HEAD` and confirm every difference is gitignored
generated output. A ref that exists proves a push happened, not that the snapshot is complete.

## Bundles: the cheap complete transfer (when the destination is not GitHub)

When work must leave a retiring host but its home is a drive or another server rather than a
git remote, ship one **git bundle** per repo instead of copying trees:

```bash
git -C <repo> bundle create <name>.bundle --all      # every branch, tag and worktree ref
git -C <repo> bundle verify  <name>.bundle; echo $?  # READ THE EXIT CODE
git -C <repo> bundle diff --binary HEAD > <name>.dirty.patch    # uncommitted, tracked
git -C <repo> status --porcelain | grep '^??' > <name>.untracked.txt   # then tar those bytes
```

A bundle of a whole service repo is a few MB against hundreds of MB of tree, and it carries the
versioned part — the irreplaceable part. Regenerable build output is not worth transporting.

- **`--all` also captures `worktrees/*/HEAD` refs.** Branches living in abandoned worktrees, which
  you expected to lose, come across for free; check `git bundle list-heads` before declaring a
  worktree unrecoverable.
- **Read `bundle verify`'s exit code, never its stdout.** Grepping the output for the word "ok"
  fails a perfectly good bundle — the phrase actually printed is "The bundle records a complete
  history." This reported three false failures in one sweep and briefly made a complete backup look
  broken. A relative bundle path after `git -C <repo>` also resolves against the repo, so pass an
  absolute path.
- **Verify on every destination**, via `sha256sum -c SHA256SUMS`, and separately confirm the bundle
  is still readable there (`git bundle list-heads`). Transport success is not artifact validity.
- **A commit SHA is its own content proof.** Once the remote reports the same SHA as local `HEAD`,
  the trees are byte-identical by content-addressing — that is the read-back, and it beats
  comparing file counts. Provider metadata (`size`, `pushedAt`) can lag for minutes and reads
  `0`/`null` on a repo that is fully pushed; report that as cache lag, not failure.
- **Never let a backup push ride on an existing `origin`.** A tree's `origin` may point at a
  *public* mirror of the same project, so a convenience `gh repo create --source . --push` can
  publish private work. Create the repo, add an explicitly named remote, push only that, and record
  the public repo's head before and after to prove it did not move. Scan for credentials over the
  content being pushed first, even to a private repo.

## Step 5 — only then delete

`wsl --shutdown` is reversible and is the correct stopping point; `wsl --unregister` is not.
Confirm the VHDX path from the registry
(`HKCU\Software\Microsoft\Windows\CurrentVersion\Lxss` → `BasePath`), state its byte size, and
require separate named owner authority for the unregister.

## Decommissioning a live SERVICE, not just a tree

"Retire this service" is a bigger gate than "delete this tree", and the difference is
not effort — it is that a running service has *consumers* no file inventory reveals. A
390-line module and a 41k-line one look the same in a `wc -l`; what matters is who
proxies to it.

**Map consumers before agreeing to any shutdown.** Three checks, all cheap:

```bash
# reverse proxy: which vhosts point at the service's port
for f in /etc/nginx/sites-enabled/*.conf; do
  echo -n "$(basename $f .conf): "; grep -h proxy_pass "$f" | grep -oE '127.0.0.1:[0-9]+' | sort -u | tr '\n' ' '; echo
done
# other consumers of its port, including agents/dashboards
ss -ltnp | grep <port>
grep -rn '<port>' /etc/systemd/system/*.service /etc/*.env <agent-config-dir> 2>/dev/null
```

Then count the target's coverage of each consumer **before** promising a cutover. A
single port can be simultaneously: the website's origin, an API subdomain's origin, a
preview host, a social surface, AND the MCP tool backend for a support bot. Measured: one
service fronted **7 nginx vhosts** and served **18 of a bot's 32 tools**. Shutdown would
have taken the front page and most of the support bot with it, while the source tree
looked like one module.

- **Distinguish port-bound consumers from config-bound ones.** nginx and env files name a
  port; a bot names a tool lane. Enumerate both or you miss the second half.
- **State the blast radius as a number of features, not files.** "Stops the site and 18
  tools" is actionable; "removes 41k lines" is not.
- **A migration is not a decommission.** Porting a service's responsibilities elsewhere
  and switching off the service are two separate effects with two separate authorities,
  and the second one needs the first one finished and verified.
- **Never shut off a service to "simplify" while a caller still reaches it.** If the
  inventory shows uncovered consumers, the answer is a staged migration plan naming what
  must be ported first — not a partial cutover.

### Size a port by counting both sides, never by estimating

Before quoting effort, count surface and overlap with a script, not by reading code:

- routes on the incumbent side (parse `.get(`/`.post(`/`.route(` with a normalising regex
  that collapses `:id`/`{id}` so paths compare);
- routes on the target side the same way;
- the intersection, per area (group by first path segment).

Measured this way: **310 incumbent routes, 153 target routes, 5 overlapping** — i.e. the
port is ~305 routes, not "mostly done". Report the overlap explicitly, because "we already
have a lot of it" is the assumption that makes a migration under-scoped.

## Pitfalls

- **Archived is not placed.** A working `.git` inside the archive (verify by running `git log` and
  `git for-each-ref` in the archived copy) proves nothing is lost, but placement needs a proper
  home: GitHub lineage *and* the correct project folder. Report preservation and placement as two
  gates.
- **The retiring host is often the stale one.** Observed: GitHub `main` ~3 months old, WSL ~1 day
  old, live server current — three vintages of one project. Pushing WSL would have regressed
  production source.
- **Production source is frequently not a git repo.** Deployed directories edited in place (look
  for `.rollback-*` siblings) need versioning, not copying.
- **A sync job makes a remote look current.** Commits titled "Sync working tree to deployed state"
  mean someone copies a live directory into git on a schedule — check the live directory's own
  mtimes, not the repo's newest commit date.
- **Count unique commits per branch.** Overlapping tips (two branches on one SHA) make repo-level
  totals meaningless.
- **`cp -a` aborts or half-finishes on dangling symlinks.** JavaScript trees built on Linux carry
  `node_modules/.bin/*` links to targets that do not exist on the destination; `cp -a` emits
  `cannot create symbolic link … No such file or directory` per link. Depending on ordering it may
  stop the copy entirely (so the subsequent push silently never happens) or continue with an
  incomplete dependency tree. Use `tar cf - --exclude=./node_modules . | (cd dst && tar xf -)`, or
  exclude the tree, and verify by counted file lists afterwards.
- **Do not shell-quote another language inside `$( )`.** A PowerShell `-replace` placed in a bash
  command substitution is executed by bash, so the path conversion never happens and the copy tool
  receives an empty or wrong argument. The failure looks like "source is a directory" plus
  "destination does not exist" — a silent no-op copy. Convert paths in the calling shell
  (`${p//\//\\}`) or put the whole operation in a `.ps1`.
- **Never assume — always verify against the authoritative source.** A copied tree can carry a
  remote-tracking ref its origin never had (or lack one origin does have), so the same check run
  on two copies of one repo can return opposite answers. Resolve every remote claim with
  `ls-remote`, every liveness claim with service state, and every "file X is newer" claim with
  hashes — then state which command produced the number.

## Report shape

Per artifact: what it is, where the newest copy is, where the older copies are, what is unique in
it, its proper destination, and the read-back proving it landed. Keep the irreversible deletion on
its own line with its own effect authority.
