# Scope-gate refusal regressions: packs the prefilter has never heard of

Two coupled defects, measured in production 2026-11-14. They matter together: the
first turns players away from in-scope questions, and the second makes that
invisible to the operator.

## Defect 1 — the topic prefilter refuses live packs

`looks_offtopic` (`crates/nyx-agent/src/prefilter.rs`) drops a message when ALL of:

- it is `>= 80` chars (the floor), and
- it has no `?` (or has one past 400 chars), and
- it contains no term from the hardcoded `ON_TOPIC_TERMS` list.

`ON_TOPIC_TERMS` shipped `linggango`, `cobblemon`, `stoneblock`, `architects`,
`httyd` — and **nothing** for tensura, all-the-mons, boogaloo, backrooms, exodus,
sunlit, journeys, otherworld, or isle-of-berk.

Measured failure: the player asked

```
Categorize and summarize what you know about tensura
```

52 chars — under the floor, so this form passes. The shipped form was longer:

```
categorize and summarize what you know about tensura in a concise, list-based format
```

**83 chars, no question mark, no keyword** -> canned refusal:

> I can only help with public Vonix.Network questions — website, Discord, or
> Minecraft servers. For anything else, please open a ticket...

Delivered at **0 tool calls, 0 provider tokens, ~0 ms**. A support question about a
live server read as an out-of-scope request.

### Fix shape

1. Ship every live pack name in `ON_TOPIC_TERMS`.
2. Add `trust_gate_public.extra_topic_terms: Vec<String>` so launching a pack is a
   config edit, not a binary rebuild.
3. Make the extra terms reuse the built-in matching rule: a term that is `<= 6`
   chars and all-alphabetic matches on a **word boundary**, anything else on a
   substring. `mons` must not match inside `summons`.

### Trap: the file holds THREE term lists

`crates/nyx-agent/src/prefilter.rs` has `ON_TOPIC_TERMS` (scope),
`SEARCH_TRIGGER_TERMS` (mandatory-search directive), and `LIVE_STATUS_TERMS`
(status questions). Appending to the wrong one leaves `looks_offtopic` unchanged
while a `grep` cheerfully finds the new term.

Observed: the term was added to `SEARCH_TRIGGER_TERMS`, `grep -c tensura`
returned `1`, and the tests still failed. A probe test calling the real function
printed the contradiction directly:

```
len=83 has_kw=false offtopic=true
```

**Verify list edits with the real predicate, never with a grep.** The cheapest
check is a throwaway integration test:

```rust
#[test]
fn probe_term() {
    let t = "categorize and summarize what you know about tensura in a concise list based format";
    println!("len={} has_kw={} offtopic={}", t.chars().count(),
        nyx_agent::prefilter::has_on_topic_keyword(t),
        nyx_agent::prefilter::looks_offtopic(t));
}
```

## Defect 2 — refusals are never logged

`record` was called inside `run_model_loop`, so only a COMPLETED model loop wrote a
row. The prefilter, the scope gate and the injection gate all return early via
`simple()` and wrote nothing.

Measured in the same window:

```
journalctl -u nyx | grep -c 'reason=refused'   -> 3
grep -c 'refused:' /var/log/nyx/turns.jsonl    -> 0
```

The turn log is the only machine record of what players asked. A refusal
regression is therefore undetectable from the log, and "zero rows" reads as "no
traffic" rather than "everyone was turned away".

### Fix shape

Split the entry point so recording happens exactly once, on every path:

```rust
pub async fn handle(&self, inc: Incoming) -> Outcome {
    let session_key = SessionStore::key(&inc.surface, &self.cfg.session.scope,
                                       &inc.channel, &inc.user_id);
    let outcome = self.run_turn(&inc).await;
    self.record(&inc, &session_key, &outcome);
    outcome
}

async fn run_turn(&self, inc: &Incoming) -> Outcome { /* the decision tree */ }
```

**Remove the `record` call inside `run_model_loop`** when doing this, or every
successful turn logs twice.

## Diagnosis order for "the bot refused a real question"

1. `grep -i <topic> /var/log/nyx/turns.jsonl` — is there a row?
2. **No row** -> `journalctl -u nyx --since "2 hours ago" | grep 'reason=refused'`.
   A refusal line plus an absent row means a pre-gate dropped the turn; do not
   blame the model or the corpus.
3. Row present with tools -> a real retrieval/answer problem; see the main skill.

## Verification

Write the tests RED first, against the reverted term list, and require them to
fail with the production string:

```
failures:
  a live pack was refused as off-topic: categorize and summarize what you know about tensura ...
  the 84-char form is the one that was refused in production
```

Then restore the fix and require green. A test that was never red proves nothing.

Gates that pass on the candidate: `cargo test --workspace` (538), `cargo clippy
--workspace --all-targets -- -D warnings`, `cargo fmt --check`.

## Process hazard on this host

**Never `pkill -f 'cargo build'`.** Sibling worktrees build concurrently
(`/home/vibegonex/DEV/vonix-webapp` runs `cargo build -p bot`), and a pattern kill
takes out another session's build. Target the exact PID from `process_manage`, or
match the full unique command line including the crate name.
