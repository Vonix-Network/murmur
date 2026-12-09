# Production-readiness capability audit

Use when the owner asks what a codebase still needs to be dependable, shippable, or their "main
employee". The deliverable is a graded gap list with `file:line` evidence, not an opinion.

## Why a keyword sweep is not an audit

Grepping for a feature name in the crate you *expect* to hold it produces false absence. Confirm
every dimension by one of three exclusive tests before calling anything missing:

1. **Production caller search** across the whole workspace:
   `grep -rn "SYMBOL" crates/*/src/*.rs | grep -v test` — a type whose only callers are in tests
   is `WIRED-NOWHERE`. Read the constructor sites too (`Type::new`, `builder(&config)`); a subsystem
   can be fully built and constructed by the service while its *action* entry point has no caller.
2. **Read the module header.** Disciplined codebases write `//!` docs stating the design and the
   deliberate refusals. A scheduler whose header explains its overlap and missed-run policies is
   present; the absence of the word `cron` in `service.rs` does not mean it is missing.
3. **Distinguish `false` default from `<absent>`.** `cron_enabled: bool = false` with a live driver
   is an unenabled feature; reporting it missing is a false finding. Check whether a driver/loop or
   `tick()` call site exists before grading.

## Dimension matrix

Grade all of these. Group findings by *what breaks unattended operation*, not by crate.

| Dimension | What to probe |
|---|---|
| Agent loop | iteration cap, deadline, tool-error feedback to the model, cancellation |
| Orchestration / fan-out | fleet/agent-pool start+guard APIs, `Semaphore`, worker pool, queue, a `delegate`-style tool, spawn route |
| Scheduling | scheduler module, tick driver, durable run log, overlap and missed-run policy, config gate |
| Cost control | token accounting, pricing table, spend ledger, hard budget cap, per-run ceiling |
| Context management | transcript trimming, compaction/summarisation, window management |
| Tool surface | count and effect classes; presence of `edit`/patch, `delegate`, `todo`, multi-read, web *search* |
| Memory | retrieval mode (lexical vs embedding), decay, supersede, cap, scope isolation |
| Provider coverage | number of presets; whether adding one requires editing Rust |
| Observability | structured logs, request ids, `/metrics`, tracing export, counters |
| Durability / recovery | journal, `recover()` on boot, session restore, torn-write handling |
| Resilience | retry/backoff, fallback provider, circuit breaker, idempotency, backpressure, graceful shutdown |
| Security boundary | path jail, sandbox, secret redaction, allowlists, untrusted-input handling |
| Approvals / audit | durable ledger, payload digests, TTL, deny patterns, audit writer |
| Evaluation harness | bench/judge/self-improvement modules |

## Probe recipes

```bash
# LOC and file counts per crate, to know what you are looking at
for d in crates/*/; do printf "%-26s %6s\n" "$(basename $d)" \
  "$(find "$d" -name '*.rs' | xargs wc -l 2>/dev/null | tail -1 | awk '{print $1}')"; done | sort -k2 -rn

# Callers outside tests — the core WIRED test
grep -rn "SYMBOL" crates/*/src/*.rs | grep -v "fn SYMBOL" | grep -viE "test|#\["

# Constructor sites: is the subsystem actually built by the service?
grep -rn "Type::new\|Type::build" crates/*/src/*.rs | grep -v test

# Dimension presence counts, to find where to read rather than to conclude
for k in cron schedule fleet budget cache metrics compact sandbox; do
  printf "%-12s %s\n" "$k" "$(grep -rl "$k" crates/*/src/*.rs 2>/dev/null | wc -l)"; done

# Live capability truth, if the service runs
curl -s localhost:PORT/api/<capability> | python3 -m json.tool
```

A live endpoint that reports its own honest state ("no agent spawn API", `cron_enabled: false`,
`count: 0` audit) outranks any source inference. Prefer it where available.

## Reporting standard

- Open with corrections to any earlier claims this deeper pass disproved, naming what was wrong.
  A report that silently revises itself is worse than one that never claimed.
- One line per dimension: **grade**, then the exact evidence (`file:line`), then why it matters.
- Rank by unattended-operation risk. Autonomy without a cost ceiling, or a workforce before a
  stop, is an ordering mistake worth stating explicitly.
- Name what is already strong. An audit that lists only gaps cannot be distinguished from a
  wishlist, and the owner cannot tell what to protect.
- Close with a recommended sequence and the reason for the order, not just a list.

## Pitfalls

- **Grading a dimension from one grep in one crate.** The work you are looking for is often in a
  sibling crate (`runtime` rather than `server`). Search the workspace.
- **Reading a `Vec`/`HashMap` in a store and concluding "in-memory, so it is lost on restart".**
  Check for a journal and a `recover()`/restore call on the boot path first; a cache over a durable
  log looks identical in the struct definition.
- **Treating a config flag's absence as a feature's absence** when the flag exists and defaults off.
- **Stopping at six dimensions.** The rejection risk is proportional to what you skipped.
