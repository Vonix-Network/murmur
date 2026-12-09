<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## When print mode hangs with zero output, probe the endpoint before blaming the CLI

`claude -p …` returning nothing until timeout has three very different causes, and guessing
between them wastes an hour: a first-run prompt waiting on stdin, an auth/route failure, or a
**provider-side plan/quota limit**. Distinguish them by bypassing the CLI entirely and hitting
the messages endpoint the launcher configured:

```bash
T=$(python3 -c "import yaml;print(yaml.safe_load(open('<hermes config>'))['providers']['<prov>']['api_key'])")
BASE=$(python3 -c "import yaml;b=yaml.safe_load(open('<hermes config>'))['providers']['<prov>']['api'];b=b.rstrip('/');print(b[:-3] if b.endswith('/v1') else b)")
curl -s -D /tmp/h.txt -X POST "$BASE/v1/messages" \
  -H "x-api-key: $T" -H "anthropic-version: 2023-06-01" -H "content-type: application/json" \
  -d '{"model":"<model>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}' -o /tmp/b.json
grep -iE '^HTTP|retry-after|x-ratelimit' /tmp/h.txt; head -c 400 /tmp/b.json
```

A `429` carrying a plan-limit body and a `retry-after` is **provider exhaustion, not a broken
CLI and not a bad flag** — report the limit, the window and the reset time, and stop. A `404`
with `{"detail":"Not Found"}` usually means the base URL is doubled: Anthropic clients append
`/v1/messages` themselves, so a configured api ending in `/v1` must have that segment stripped
before export. Never conclude "Claude Code is broken" from a hang without this probe.
