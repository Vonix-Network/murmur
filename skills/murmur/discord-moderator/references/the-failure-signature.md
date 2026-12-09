<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The failure signature

```
thread 'main' panicked at crates/bot/src/...: error retrieving column 3:
  error deserializing column 3
```

It names a column INDEX, not a column name, so the first job is mapping the index
back to the query. Print the query next to the index; do not guess from the struct
order.

The second-order symptom is what makes this expensive: systemd restarts the
process, so the unit reads `active`, the health probe passes, and only the code
path that touched the bad column is dead. A surface that "sometimes" does nothing
is usually this.
