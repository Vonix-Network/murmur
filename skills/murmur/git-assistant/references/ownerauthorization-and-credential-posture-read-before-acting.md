<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Owner-authorization and credential posture (read before acting)

Create, clone, fork, configure, and manage GitHub repositories through the approved `gh` route plus plain `git` where no API call is needed. Managing repositories this way keeps every credential-bearing action inside `gh`'s own helper, so no token value is assembled into a shell command by hand. If `gh` is unavailable, STOP and request owner setup outside the skill run.

**Strict posture (applies to every sub-section below):** Creating repositories, pushing commits, changing settings, triggering workflows, creating gists, and cutting releases are external effects. The agent MUST NOT execute them unless a separate named owner authorization covers the exact repository, action, and target.

When the strict posture applies, treat the `gh` and REST examples below as **candidate runbooks**: draft the exact command, show it to the owner, and wait for authorization that names the repository, the action, and the target. Read-only operations (`gh repo view`, `gh repo list`, `gh run list`, `gh run view`, `gh release list`, `gh release download`) remain authorized by default.

> **REST fallback note (strict posture):** where a REST/`curl` fallback follows, prefer the approved `gh` route. If `gh` is unavailable, STOP and request an owner-approved secret-safe wrapper rather than assembling token-bearing `curl` calls yourself.
