<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## For Local (Pre-Push) Review

When reviewing locally before push, use the same structure but present it as a message to the user instead of a PR comment. Skip the PR metadata header and just start with the severity sections.

---

# Part C — Pre-commit verification pipeline

Source: hermes-oro:software-development/requesting-code-review. The source's `# Pre-Commit Code Verification` title becomes the part title above and is kept verbatim as the first heading below; other headings are the source's own.

# Pre-Commit Code Verification

Automated verification pipeline before code lands. Static scans, baseline-aware
quality gates, an independent reviewer subagent, and an auto-fix loop.

**Core principle:** No agent should verify its own work. Fresh context finds what you miss.
