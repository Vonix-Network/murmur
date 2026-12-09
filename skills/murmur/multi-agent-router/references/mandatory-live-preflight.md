<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Mandatory live preflight

```bash
grok --version
grok models
timeout 45 grok -p "Reply with exactly: GROK_AUTH_OK" -m grok-4.6 \
  --reasoning-effort high --cwd /tmp --output-format plain --max-turns 1 --no-subagents \
  --no-plan --permission-mode plan --disable-web-search
grok --help
```

Pin the exact ID returned by `grok models`; never invent `grok-build`. The subscription-backed SuperGrok login and bounded probe are the authority. Use only flags present in the live help. Current verified CLI: `grok 1.0.5`; older recipes are historical and must not override live help.
