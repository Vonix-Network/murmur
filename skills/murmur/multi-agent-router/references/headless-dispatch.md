<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Headless dispatch

```bash
grok --prompt-file /absolute/repo/.workflow/task.md \
  -m grok-4.6 --reasoning-effort high --cwd /absolute/repo --always-approve \
  --max-turns 100 --disallowed-tools Agent --output-format plain \
  > /persistent/path/worker.log 2>&1
```

Use `--reasoning-effort medium` only for bounded mechanical/static lanes. Omit `--disallowed-tools Agent` only for explicitly approved native disjoint fan-out; the parent remains responsible for integration and gates.

Launch as a Hermes background process with completion notification, not shell `nohup`/trailing `&`. Prefer `--continue`/`--resume` for same-lineage repairs. There is no direct Routera/G0I Grok fallback under this policy. If the authenticated SuperGrok route is unavailable or the fresh route-proof probe fails, use same-contract Luna/native delegation or stop and report the failure; never silently change the owner-facing model or send protected data.
