<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## How to Run

Use `read_file`, `search_files`, and `write_file` to inventory and author files; use `patch` for targeted changes. Use `skill_view` for the applicable safety, routing, and verification procedures. Use `web_search` or `web_extract` for current external research when configured; use `browser_navigate` and `vision_analyze` for browser/UI inspection when required. Use `execute_code` for deterministic aggregation and structured evidence reduction. Invoke scripts and service probes through the `terminal` tool. Use `delegate_task` only for bounded candidate work, `cronjob` for durable scheduled work, `memory` for stable facts, `image_generate` and `text_to_speech` only when the product requires media, and `write_file`/`patch` for scoped artifacts—not for secret values.

Canonical control-loop shape:

```text
observe → classify → lease → plan → bounded action/proposal → verify → commit outcome → emit metrics/audit → retry or escalate
```
