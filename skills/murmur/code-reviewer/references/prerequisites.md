<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Prerequisites

- Authenticated with GitHub (see `github-auth` skill)
- Inside a git repository

### Setup

Use `github-auth` for safe route selection. **Do not read `.env`, inspect credential stores, extract tokens, or place credentials in commands/URLs.** If `gh auth status` is not authenticated, stop and request owner setup outside Hermes. Continue only with metadata-only repository identity checks.
