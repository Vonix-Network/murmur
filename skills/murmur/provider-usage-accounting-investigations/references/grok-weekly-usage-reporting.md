# Grok weekly usage and reset reporting

Use this reference when the owner asks how much authenticated Grok CLI activity occurred during a week or when the weekly allowance resets.

## Safe local audit

1. Define the local observation window explicitly in UTC. A calendar week is only a reporting window; do not assume it is the provider's billing week.
2. Run read-only `grok --version`, `grok --help`, `grok inspect --json`, and `grok du`. These establish CLI/configuration context, not quota.
3. Aggregate only `/root/.grok/sessions/**/summary.json` and sibling `signals.json` metadata. Deduplicate session IDs and report session count, model, reasoning effort, message/tool/error/compaction counters, and context counters.
4. Do not treat `contextTokensUsed`, message counts, disk usage, or compactions as billed tokens. Local counters are activity evidence only.
5. Do not read `auth.json`, cookies, environment files, prompts, transcripts, memtrace, or credential stores. Never print session summaries or payload bodies.

## Reset and quota boundary

The local CLI does not prove provider percentage used, remaining allowance, ledger debit, or reset time. Never infer a weekly reset from session timestamps, model metadata, compaction fields, or disk usage.

The authoritative account-facing surface is **Grok → Settings → Usage**, which shows the weekly percentage, product breakdown, reset date/time, and extra credits. If that surface was not inspected, report the reset as unknown and give the owner that exact next action.

## Report shape

Keep the owner report short: UTC window, local activity totals, quota/reset status, exact reset evidence or unknown, and one next action. Do not claim a percentage saving or remaining allowance without provider-ledger evidence.
