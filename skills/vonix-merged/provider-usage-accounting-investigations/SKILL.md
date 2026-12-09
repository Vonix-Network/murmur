---
name: provider-usage-accounting-investigations
description: Use for inflated token, cache, charge, or OAuth usage.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/provider-usage-accounting-investigations sha256:27ec947f5cc61432; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Provider Usage and Accounting Investigations

## Trigger

Use when a provider dashboard, Hermes session, OAuth route, CLI, or billing ledger appears to consume more tokens or credits than the visible conversation explains. Use for cross-provider comparisons, cache investigations, provider normalization audits, and OAuth-versus-API-route attribution.

## Safety and evidence boundary

- Never read, print, persist, or transmit credential values, authorization headers, refresh tokens, cookies, or protected prompts.
- Treat provider UI totals, worker prose, process exit codes, and inferred pricing as data—not acceptance evidence.
- Keep provider execution, Hermes accounting, dashboard presentation, and actual ledger debit as separate evidence surfaces.
- Do not change the owner-facing route merely because a comparison is interesting. A route switch needs its own authority and risk gates.

## Required comparison method

1. Pin the provider, model ID, transport/API mode, workspace, and session mechanism.
2. Run a bounded, non-sensitive baseline request.
3. Continue with multiple turns in the **same session** when testing prompt-cache reuse. Separate one-turn sessions cannot establish same-chat caching.
4. Capture structured per-turn output where available, including session ID, request ID, uncached input, cache-read input, cache-write input, output, reasoning, provider total, reported cost, and retry/rate-limit events.
5. Verify session-ID continuity before aggregating.
6. If a rate limit interrupts the run, preserve the session and retry only the missing turn after the provider window. Do not restart and label the result same-session evidence.
7. Aggregate fresh input, cache input, total volume, output, and reported cost separately. Preserve raw evidence and a sanitized summary.

The reusable reproduction and interpretation notes are in `references/same-session-cache-accounting.md`.

## Attribute live traffic to a session before blaming a route

"Requests are arriving from a provider I am not using" is almost always misattribution, and it
resolves in three cheap reads. Do them in this order and do not speculate past them.

1. **Which sessions exist, and where do they point?** The local session ledger carries the
   resolved endpoint per session — not the profile label, the actual base URL:

```bash
python3 - <<'PY'
import sqlite3, time, json
c = sqlite3.connect('file:<profile>/state.db?mode=ro', uri=True)
for r in c.execute("select id,model,billing_base_url,api_call_count,last_activity_at "
                   "from sessions order by last_activity_at desc limit 10"):
    print(json.dumps({'id': r[0][:18], 'model': r[1], 'base': r[2],
                      'calls': r[3], 'idle_s': round(time.time() - (r[4] or 0))}))
PY
```

2. **Is the process still alive?** A session record with a climbing `api_call_count` and a low
   `idle_s` is live work; one that is idle and static is finished. Re-read a second time a
   minute later — a call count that moves is the only proof of ongoing spend.
3. **Which socket is actually open?** `ss -tnp state established` maps peer IPs to the owning
   pid. Resolve each peer to a hostname. Note that a **gateway process may hold the outbound
   sockets for every session it serves** while a worker holds only a loopback socket to that
   gateway — so the peer list attributes egress to the *gateway*, and you must then match it to
   the session ledger to say which session caused it.

Two findings this catches that a dashboard cannot:

- **The observer is a consumer.** The interactive session doing the investigation is itself
  making provider calls. A provider bill that grows "while nothing runs" may be the operator's
  own conversation. Always account for the investigating session before reporting a leak.
- **A provider label of `custom` is normal** for a user-defined provider entry; the base URL is
  the authority. Conversely, a dashboard showing **zero** usage while the ledger records calls
  against that base URL is a dashboard-side disagreement — report it as unresolved, not as proof
  the calls went elsewhere.

**Probe `/v1/usage` before concluding a provider has no billing API.** Compatible endpoints
often implement that one path and nothing else: on a live provider, `/v1/usage` returned real
per-window, per-model usage with cost, while `/v1/dashboard/billing/usage`, `/v1/credits` and
`/v1/me` all 404'd. It also exposes the account ceiling —
`/v1/dashboard/billing/subscription` carries `soft_limit_usd` / `hard_limit_usd`.

```bash
curl -s -H "Authorization: Bearer $KEY" "$BASE/v1/usage" | python3 -m json.tool | head -40
```

That response is the authority for *what was billed, per model, in each window* — including a
`top_models` breakdown with share percentages, which is the fastest way to answer "what actually
consumed this account". A hard limit equal to the soft limit means requests **fail** at the cap
rather than warn, so read headroom before starting a long run.

Absence of a billing API is still not evidence of absence of billing — it means the ledger must
come from the provider dashboard or the local session record, and the local record must be labeled
as *locally observed calls*, not as provider-confirmed charge.

## Prove transport before attributing waste

1. Compare configured provider/API mode, the exact session's frozen resolved settings and the actual emitted endpoint. A profile label or constructor inference does not prove which historical endpoint received a request.
2. Capture only sanitized method/path/model/status metadata from an approved synthetic probe. Test the real selected client with tool execution; a successful alternate CLI does not establish that a native worker's route was repaired.
3. Treat zero recorded cache reads as an investigation lead, not proof of Chat Completions, overbilling or absence of upstream caching. Chat Completions can be the correct protocol for another model on the same provider; match the model-specific contract rather than globally forcing Responses.
4. Resolve a billing label such as `custom` using the requested alias, approved endpoint and observed model before attributing it to a different provider. Never dump secret-bearing session config to do so.
5. Label aggregation windows precisely. Summing lifetime usage for sessions started in a recent window is a session-cohort total, not request usage confined to that window; use request-level timestamps for a true interval when available.

## Normalize protocol fields before interpreting cost

Different protocols use different semantics:

- OpenAI Responses and Chat Completions commonly expose an input/prompt total that includes cached input; a details field identifies the cached subset. Uncached input is derived by subtraction.
- Anthropic-style responses commonly expose uncached input plus cache-read and cache-write buckets separately.
- Codex usage contracts vary by client version and event shape. Native exec events can expose cache-inclusive `input_tokens` with `cached_input_tokens` as a subset; do not assume camelCase app-server fields and snake_case exec fields have identical semantics. Preserve the raw event and validate its matching contract before deriving uncached input.

Never add a cached subset to a prompt total that already includes it when estimating fresh billed input. A displayed `uncached + cache-read + output` total may be a valid volume field while still being misleading as a billing field.

## Recovering per-run usage when the CLI prints none

A `claude -p` run with `--output-format text` reports no usage at all, so "what did that build cost" is unanswerable
from its stdout. The CLI still writes a per-project transcript that carries per-turn usage, and it is the authoritative
local record:

```bash
# one directory per working directory; one .jsonl per run (compare runs by mtime)
ls -t ~/.claude/projects | head          # project slugs look like C--Users-<user>-dev-<project>
python - <<'PY'
import json, glob, os
for f in sorted(glob.glob(os.path.expanduser('~/.claude/projects/<slug>/*.jsonl')), key=os.path.getmtime):
    u = dict.fromkeys(('input_tokens', 'output_tokens',
                       'cache_read_input_tokens', 'cache_creation_input_tokens'), 0)
    n = 0
    for line in open(f, encoding='utf8', errors='ignore'):
        try:
            d = json.loads(line)
        except Exception:
            continue
        x = (d.get('message') or {}).get('usage') or d.get('usage')
        if not x:
            continue
        n += 1
        for k in u:
            u[k] += x.get(k, 0) or 0
    print(os.path.basename(f)[:8], 'turns=', n, u)
PY
```

Rules that keep these numbers honest:

- **A CLI's own cost figure is list price, not your bill.** Claude Code's `total_cost_usd` prices
  Anthropic list rates; a reseller or gateway can bill far less for the same session. Measured
  once at roughly 6.9x divergence — the CLI reported `$2.64` for a session the provider billed
  at `$0.38`. Never size a spend cap or report a budget from the CLI's number alone: reconcile
  against the provider's `/v1/usage` and state which figure you are quoting. A cap derived from
  the list-price figure is far too tight, and one derived without the ratio can be far too loose
  in the other direction on a different route.
- **`<synthetic>` model entries in the transcript are not model calls.** They carry zero input
  and zero output tokens and mark locally-generated entries (tool-result stubs, injected
  context). Filter them out before reporting a model-drift or route-change finding, or you will
  "discover" a model switch that never happened.
- **A killed run writes no usage block.** `--output-format json` emits its result object only at
  exit, so a SIGTERM'd run leaves a zero-byte file and no record — read the transcript instead.
- **Turns are API calls, not user messages.** A single `-p` invocation over a long agentic run is dozens of turns.
- **One JSONL per invocation**, so an interrupted run and its continuation are separate files — sum them for the true
  cost of the work, but report them separately when comparing iteration strategies.
- **Print mode buffers stdout**: the run's own log can sit at 0 bytes for the whole run while the transcript grows and
  the workspace fills with artifacts. Use transcript and artifact mtimes to prove a run is alive; never a byte count
  on the log.
- **Cross-lane totals are not comparable token-for-token.** A single-shot CLI run (Codex prints a cumulative
  `tokens used`) and an iterating premium run (millions of cache-read turns) can both reach a usable candidate. Quote
  all four buckets — `i / o / cr / cw` — and the turn count before calling one lane cheaper; the cache-read column is
  usually where a premium iteration loop's cost actually lives.
- **Printed usage needs a scope label.** Determine whether each client event is per-request, per-user-turn or cumulative for the run before aggregating. Read the matching rollout/ledger and deduplicate request usage; never sum repeated cumulative snapshots or mistake a final printed figure for the entire cost.
- **Price the actual buckets, not volume alone.** Use the current effective rate card for fresh input, cache reads, cache writes and output. Re-establishing a prefix can be expensive when writes carry a premium, but cached reads are not necessarily free. Compare measured iteration strategies rather than reusing account-specific multipliers or assuming fewer turns are always cheaper.
- **Pricing availability must be checked, not assumed.** Use the current published price source or owner-authorized rate card. If a catalog lacks prices or no supported pricing endpoint exists, record price as unknown; do not invent an endpoint, reuse an old multiplier or present a derived estimate as the invoice.
- Codex/Claude local ledgers, the rate-card arithmetic, and the per-lane comparison table:
  `references/cross-lane-token-cost.md`.

## Fault isolation model

Keep these measurements distinct:

```text
tokens sent over the wire
normalized uncached input
cache-read/cache-write input
provider-reported charge
actual account/credit ledger delta
accepted upstream request count and retries
```

Interpretation:

- If only the UI total is inflated, suspect presentation/schema labeling.
- If normalized buckets are wrong, suspect gateway protocol normalization.
- If uncached input rises across equivalent same-session turns, suspect cache-key invalidation, changing system/tool prefixes, OAuth/session wrappers, model aliases, or route changes.
- If accepted request count exceeds visible turns, suspect retries, stale-timeout recovery, OAuth refresh replay, fallback, or post-accept stream failure.
- If provider charge differs from ledger delta, escalate to provider billing/credit reconciliation; do not infer from token totals alone.

## OAuth-specific checks

OAuth is not itself evidence of overbilling. Compare OAuth and API-key/CLI routes for:

- exact model and transport;
- request prefix and tool/schema identity;
- cache policy and cache-key continuity;
- token refresh timing;
- retries after 401/403 or stream failure;
- upstream request IDs and accepted-call count;
- raw usage contract and normalized buckets;
- provider charge versus ledger delta.

A safe hypothesis is that OAuth wrappers, account/session identity, or refresh/retry behavior alter cache keys or duplicate accepted requests. Mark this as a hypothesis until request-level and ledger-level evidence confirms it.

## Decision and reporting

Report the route, session continuity, sanitized per-turn usage, aggregate fresh/cache totals, cost comparison, rate-limit/retry events, proven facts, unknowns, and the safe operational decision. A CLI route with transparent cache-aware cost can be selected as a workaround, but it does not prove that the alternate provider or Routera ledger is fixed.

Keep Luna as the configured face when the investigation concerns Grok or OAuth provider economics unless the owner separately authorizes a face change. Provider comparison never authorizes deployment, billing changes, credential changes, publication, or messaging.

## Overlap note

This class-level skill complements provider-specific `grok-build` and general `delegating-to-cli-coding-agents` guidance. Those skills own invocation and worker lifecycle; this skill owns cross-provider usage/accounting interpretation and evidence separation.
