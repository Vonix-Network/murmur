<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Verification reporting

Report the candidate digest, deterministic test result, independent verdict, changed paths, commit/PR identifiers, pending checks, and effects separately. Distinguish a queued/advisory check from a required gate, and never imply merge, deployment, or production effect from a pushed branch or open PR.

# Merging a stack of dependent PRs and shipping it

Use when the owner says "merge all the open PRs and deploy". The hard part is not the merge commands; it is the dependency graph between bases, and the fact that a successful merge is not a deployment.
