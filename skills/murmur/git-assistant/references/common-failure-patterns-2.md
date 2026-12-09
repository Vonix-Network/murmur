<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Common Failure Patterns

### Permission / Auth Failures

**Signatures in logs:**
```
fatal: could not read Username for 'https://github.com': No such device or address
Error: Resource not accessible by integration
403 Forbidden
```

**Diagnosis:**
1. Check whether the workflow needs special permissions; do not inspect token values or scopes from Hermes.
2. For secret/configuration failures, report metadata only and route any secret changes to the owner outside Hermes.
**Common fixes:**
- Add `permissions:` block to workflow YAML
- Verify workflow metadata and repository settings through `gh`; do not list or mutate secret values from Hermes.
- For fork PRs: some secrets aren't available by design
---
