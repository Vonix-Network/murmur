<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Conflict 2: autonomous external effects vs. owner-authorization gate

- `registry:git-assistant` and `hermes-oro:software-development/github` allow the agent to run `gh repo create`, `git push`, `gh pr merge`, `gh release create`, `gh secret set`, etc., subject only to user confirmation for destructive operations.
- `hermes-oro:github/github-repo-management` and `hermes-oro:github/github-pr-workflow` require "a separate named owner authorization covers the exact repository, action, and target" before any of those effects, and put secrets fully outside agent access.

Both rules are kept above (the default posture and the owner-authorization posture).
