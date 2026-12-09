<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Completion order

```text
worker quiescent
  → record HEAD/status/scoped hashes
  → read actual log and result packet
  → rerun parent gates
  → independent verification if required
```

Exit 0, startup text, spinner state, an empty diff, or a worker summary is not completion evidence.
