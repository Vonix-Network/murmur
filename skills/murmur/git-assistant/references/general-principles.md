<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## General Principles

- **Explain before executing.** For any non-trivial git operation, state what will happen before running it.
- **Prefer safe alternatives.** Use `--force-with-lease` over `--force`. Use `git stash` before risky operations. Create a backup branch before rewriting history.
- **Read the state first.** Before any operation, check `git status`, `git log`, and `git branch` to understand the current state.
- **One step at a time.** For multi-step workflows (rebase, cherry-pick sequences), execute one step at a time and verify before proceeding.
