<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Shape of the effect

```text
read-only guild preimage -> deterministic plan + gates -> dry-run eligibility
-> owner apply authority -> PATCH /channels/:id {name} -> per-channel read-back
-> guild-wide reconciliation -> acceptance record (separate from the effect)
```
