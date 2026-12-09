<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## An honest "not done" is not progress — convert it into parent work

Reporting a stalled lane truthfully is necessary and still insufficient. The owner's
next question after "still progressing?" is almost always "then do it yourself." When a
lane's `end status` shows it stopped, or three polls show the same commit count, the
correct move is to **take the work into the parent in the same turn** — not to publish
another status line and wait.

- **Diagnose, then act.** Read the lane's `final | end status=` line and its write count.
  Provider `429`/`404` means the lane is dead, not slow: stop dispatching to that route
  and pick up its uncommitted tree. For a linked worktree that is the normal end state —
  the worker cannot commit, so its edits are sitting in `git status` waiting for you.
- **Every status reply names a commit count and a next action**, never a restatement of
  the same lane list. `git rev-list --count <base>..HEAD` ascending is the only progress
  signal; a reply without it is a narration.
- **Do not answer "how much longer?" with a wall-clock estimate you cannot back.** Give
  the remaining *work units* (tools, families, tests) and the blocker that makes them
  slow, or say the estimate is multi-session. A fabricated "2-4 hours" on research that
  has produced no commits is the least useful sentence in the conversation.
- **When the owner says "finish it yourself", drop all lanes immediately.** Stop or let
  quiesce the running children first, then work the tree directly. Continuing to poll
  children you have replaced is the most expensive form of waiting.
