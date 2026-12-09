# Surveying a tree another agent may be editing

Use when you are asked to inspect, audit, or write a handoff about a shared repository, and
another agent or session may be working in it at the same time. The failure this prevents is
reporting a feature as absent, or pinning a design against a commit, while the tree moves
underneath you.

## Establish concurrency before concluding anything

Run these three before forming a conclusion. They are cheap and each one invalidates a
different claim.

```bash
git worktree list                 # detached worktrees are where parallel work hides
git log --all -S "<symbol>"       # search EVERY branch/ref, not just HEAD
pgrep -af "cargo|npm|pytest"      # a build running in the tree is a writer
```

A detached worktree (`/tmp/wt-<hash>`) is easy to miss entirely with `git status` and is
exactly where a sibling agent does its work. A feature that "does not exist" on `master` may
exist on that pin.

## Scope absence claims to what you actually searched

A statement like "the config has no voice settings" is a claim about `HEAD` at one moment. If
another agent is working, say precisely that:

> good: "`SETTINGS` has 34 entries at `<commit>`; no `voice.*` key exists in `HEAD`."
> bad:  "voice settings do not exist."

And route the reader to the resolver rather than leaving the claim standing:

> "Check `<worktree>` and `git log --all -S <symbol>` before building a surface that may
> already exist."

That converts an unverifiable claim into a named check someone can run in fifteen seconds.

## Re-read HEAD before any commit, deploy, or handoff serialize

Reading `git status` once at session start is not a lock. On a tree another session also
commits to, HEAD can advance and files can become dirty **while you work**. Before you commit,
deploy, or freeze a document that cites a commit:

```bash
git log --oneline -3
git status --porcelain
```

If HEAD moved, name the commits that are not yours, explicitly, in the report. A deploy or a
pinned plan silently carrying unreviewed commits is the thing the owner most needs warned
about — "my change is in here" and "only my change is in here" build identically.

Do not revert or "tidy" files that are not yours. If the tree is dirty with someone else's
work, leave it dirty and say so.

## Handoff documents in a shared tree

- **Leave the handoff uncommitted and say so**, so the owning agent commits it alongside their
  own work rather than racing you for the index.
- **State non-goals in the document itself.** A handoff that does not say "no code written,
  nothing deployed, nothing restarted" will be misread as work already done.
- **Cite a commit for every config/code fact** so a reader can tell whether the document has
  gone stale, which for a shared tree is a matter of minutes, not days.
- Where a design needs a decision that belongs to the owner, collect those into a numbered
  "open questions" section instead of guessing. Two or three blocking questions at the top
  save the reader from building on a wrong premise.

## Cheap de-duplication before building a settings or config surface

Before designing a new block of keys, check whether the registry already has it under another
name. Dump the whole key set and read it, rather than grepping for the one name you expect:

```bash
grep -oE '"[a-z_.]+"' path/to/settings.rs | sort -u
```

Also check for a test that asserts the registry's size. A count assertion (`SETTINGS.len()`)
means adding keys is a deliberate, visible change — and it tells you the true current count
faster than counting by hand.
