<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Conflict 1: REST/`curl` fallback allowed vs. `gh`-only routing

- `registry:git-assistant` and `hermes-oro:software-development/github` (the merged auth/issues/PR/review/repo sections) instruct: "**With git + curl:**" everywhere, with full token-bearing `curl` examples and a `gh-env.sh` helper that sources a `$GITHUB_TOKEN` into the shell.
- `hermes-oro:github/github-repo-management` and `hermes-oro:github/github-pr-workflow` instruct: "> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper. … do not source credential helpers or place token values in shell commands."

Both appear above: the default posture supplies the REST fallback; the strict posture omits it. Neither is deleted.
