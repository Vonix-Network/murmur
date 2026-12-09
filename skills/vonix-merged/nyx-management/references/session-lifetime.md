# Session lifetime: why per-user was right and TTL/idle were dead

Owner requirement (2026-11-14): **per-user sessions, 1h TTL, reset after 55 min
of inactivity**. Per-user already worked. The other two did not fire at all.

## The two dead behaviours

### `session.idle_reset_s` was never read in production

It was declared in `SessionCfg`, had a default, had a range in the admin
settings allowlist, and appeared in the settings UI. But
`SessionStore::sweep_idle` had exactly **one caller** — a unit test:

```bash
grep -rn "sweep_idle" crates/ --include=*.rs
# crates/nyx-core/src/session.rs:161   the definition
# crates/nyx-core/src/session.rs:371   a test
```

So a conversation lived until the process restarted, whatever the config said.
This is the same class as `max_tool_result_chars` being hardcoded: **a knob that
is declared, validated, and exposed is not a knob that is read.** Verify with
a grep for the field name outside `config.rs` / `settings.rs`.

### There was no conversation-lifetime concept at all

An idle-only rule is insufficient on its own: **a user who returns every 50
minutes is never idle**, so their conversation survives forever under a 55-min
idle rule. Both bounds are needed and they bound different things:

| Bound | Config | Measures |
|---|---|---|
| Idle reset | `session.idle_reset_s` (3300) | gap BETWEEN messages |
| TTL | `session.ttl_s` (3600) | conversation TOTAL |

## Fix shape

1. `Session::is_expired(now, ttl_s)` — needs a creation timestamp distinct from
   `last_active`.
2. `Session::should_reset(now, idle, ttl)` = idle OR expired.
3. `SessionStore::reset_if_stale(key, now, idle, ttl)` — called by the pipeline
   **before** reading history. This is the reset the player experiences; a sweep
   only frees memory, and without the load-time reset the stale turns are still
   sent to the model.
4. `sweep_stale(now, idle, ttl)` for eviction; `sweep_idle` kept as a
   one-bound wrapper so existing callers/tests still compile.

## Traps that cost a cycle each

- **`clear()` must reset the clocks.** If `created_at` survives a clear, the TTL
  fires on every subsequent message forever and history is silently disabled.
- **Store the timestamp as `Option<f64>`, never a `0.0` sentinel.** 0 is a
  legitimate Unix timestamp; the sentinel form silently disables the TTL for it.
  This was caught only because a sweep test used real 0-based data and returned
  `1` evicted instead of `2`.
- **Add the key to `SETTINGS` AND bump the pinned count.**
  `every_documented_key_is_present` asserts `SETTINGS.len() == 32`; adding
  `session.ttl_s` fails that test until the constant is bumped. That test is the
  parity gate working — bump it deliberately and add the new key to the
  documented list in the same edit.
- **A rate limiter will refuse a fast probe.** A verification script that sends
  several turns back-to-back hits `rate_limited:burst` and reads as a failure.
  Either space the turns out or build the test config with
  `rate_limit.enabled: false`.
- **Verify with a compressed clock, not a 55-minute wait.** Build a test config
  from the live one with `idle_reset_s: 2` and `ttl_s: 6`; the code path is
  identical and the whole matrix runs in seconds.

## How to prove the reset, not just trust it

Prose cannot show whether history survived. **Plant a fact that exists only in
the conversation and ask for it back:**

```
turn 1: "my favourite server is Linggango, just so you know"
turn 2 (immediate):        "what is my favourite server?"  -> must answer Linggango
turn 3 (after idle window): "what is my favourite server?" -> must NOT know
turn 4: stay ACTIVE past the TTL with "ok" every 1.2s (never idle)
turn 5 (past TTL):         "what is my favourite server?" -> must NOT know
```

Measured on the real binary with idle=2s / ttl=6s: `remembered=True`, then
`False`, then `False` after continuous activity. Turn 5 is the case an
idle-only implementation fails.

## Restart domains

`nyx.service` (Discord) and `nyx-control.service` (loopback `/chat`) load the
same binary but are **separate processes**. Restart BOTH after a session or
pipeline change, and read the turn log for the port you actually called:
`/var/log/nyx/turns.jsonl` for the Discord surface,
`/var/log/nyx/turns-admin.jsonl` for `nyx-control`.
