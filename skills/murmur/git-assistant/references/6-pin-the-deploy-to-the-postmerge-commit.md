<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## 6. Pin the deploy to the post-merge commit

Build the deploy artifacts from a worktree checked out at **that exact sha**, not from
a branch name that may move, and not from a working tree that still holds the
pre-merge state:

```bash
git worktree add -q /tmp/deploy-pin -b tmp/deploy-<short> <full-sha>
```

Record `sha256` for every artifact and confirm the fixes are in those exact bytes
before shipping (a `strings` grep for a new log line, error code, or constant that
only the merged code emits). A build succeeded is not a build contains-the-fix.
