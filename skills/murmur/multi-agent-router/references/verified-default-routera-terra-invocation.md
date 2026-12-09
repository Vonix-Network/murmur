<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Verified default Routera Terra invocation

The verified VonixGuardian route on 2026-08-26 used Codex `0.149.1`, default provider `routera`, and prompt-contained JSON:

```bash
codex exec \
  -m openai/gpt-5.6-terra \
  -c model_reasoning_effort=xhigh \
  -s read-only \
  --skip-git-repo-check \
  --ephemeral \
  -C /absolute/candidate \
  -o /absolute/verdict.json \
  - < /absolute/review-brief.md > /absolute/review.log 2>&1
```

Use `-o` as the tested parent-owned final-message capture. Put the complete JSON contract in the prompt and validate it parent-side. Do not add `--output-schema` to a substantive Routera request by default; prove schema enforcement with a bounded same-route probe first.

Expected header:

```text
model: openai/gpt-5.6-terra
provider: routera
sandbox: read-only
reasoning effort: xhigh
```

The successful recipe had no explicit `model_provider` override. An explicit provider selector is a separately recorded fallback, not the first step when default Codex works.
