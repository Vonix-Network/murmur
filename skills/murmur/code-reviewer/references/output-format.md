<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Output Format

```
### Review Summary
[1-2 sentence overall assessment: is this ready to merge, needs minor fixes, or needs significant rework?]

### Findings

#### [blocker] [Short title]
**File:** `path/to/file.ext` line N
**Issue:** [Describe the problem]
**Suggestion:** [How to fix it, with code example if helpful]

#### [warning] [Short title]
...

#### [suggestion] [Short title]
...

### What Looks Good
- [Brief note on what was done well]
```

---

# Part B — GitHub and git review mechanics

Source: hermes-oro:github/github-code-review. The source's `# GitHub Code Review` title becomes the part title above and is kept verbatim as the first heading below; every other heading is the source's own.

# GitHub Code Review

Perform code reviews on local changes before pushing, or review open PRs through the approved `gh` route. Direct REST fallback instructions are intentionally absent because they create an operational credential-handling path. If `gh` is unavailable, STOP and request owner setup outside Hermes.
