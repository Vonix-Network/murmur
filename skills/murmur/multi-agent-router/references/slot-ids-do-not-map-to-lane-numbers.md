<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Slot ids do not map to lane numbers

`delegate_task` returns `sa-N` ids that follow the batch, not your partition. Steering
"lane 5" by guessing redirects the wrong worker. Recover the map from the transcripts —
which works only because each task body names its own lane verbatim ("You are LANE 7"):

```bash
for d in deleg_*; do
  for T in ~/.hermes/profiles/<p>/cache/delegation/live/$d/task-*.log; do
    slot=$(basename "$T" .log | sed 's/task-//')
    lane=$(grep -o 'You are LANE [0-9]*' "$T" | head -1 | grep -o '[0-9]*$')
    [ -n "$lane" ] && printf 'slot%-3s lane%-3s %s\n' "$slot" "$lane" "$d"
  done
done | sort -k2 -n
```
