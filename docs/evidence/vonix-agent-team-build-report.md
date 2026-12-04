# Vonix Agent Team local build report

Date: 2026-12-04
Candidate: `vonix-agent-team-build` at commit
`439661fd7fb97b2eabb1de5177605d3555c69e06` (based on
`0aa0ae724903738d29fff76e2dfc0ea3cc885777`, with the original
ZeroClaw foundation pinned to `6c78ba59bce6a3d5079cf0c0310488770e264ad4`)
Scope: WP1-WP4 implementation plus successor repairs; no external effect

## Commands

| Command | Result |
|---|---:|
| `cargo fmt --all` | 0 |
| `cargo fmt --all -- --check` | 0 |
| `cargo check -p zeroclaw-config` | 0 |
| `cargo check -p zeroclaw-channels --features channel-discord` | 0 |
| `cargo test -p zeroclaw-channels --features channel-discord --lib mode_bindings_persist_and_isolate_threads_and_dm_users` | 0 — 1 passed, 0 failed |
| `cargo test -p zeroclaw-channels --features channel-discord --lib bound_thread_bypasses_mention_only_admission` | 0 — 1 passed, 0 failed |
| `cargo clippy -p zeroclaw-channels --features channel-discord --lib -- -D warnings` | 101 — pre-existing `zeroclaw-providers/src/lib.rs:1121,1125` `needless_borrows_for_generic_args` |
| `rustfmt --edition 2024 --check tools/vonix_agent_team_harness.rs tests/system/vonix_agent_team_harness.rs` | 0 |
| `rustc --edition 2024 tools/vonix_agent_team_harness.rs -o /tmp/vonix-agent-team-harness-final && /tmp/vonix-agent-team-harness-final` | 0 — 1 fixture test passed, 0 failed |
| `scripts/ci/docs_quality_gate.sh` | 0 |
| `scripts/ci/docs_links_gate.sh` | 0 |
| `git diff --check` | 0 |

The standalone harness generated the ignored local artifact
`target/vonix-agent-team-harness-evidence.json` containing fixture commit IDs,
test status, and `reviewer_read_only: true`; its disposable fixture was deleted
after the run. The workspace integration test contains the same behavior but was
not used as the acceptance proof because the earlier offline attempt was blocked
by uncached dependencies (`accessory v2.1.0` and `assert-json-diff v2.0.2`).

The strict clippy failure remains attributable to pre-existing provider code at
`crates/zeroclaw-providers/src/lib.rs:1121` and `:1125`; Vonix channel warnings
were addressed. The build/check paths emit the unrelated pre-existing
`fetch_update` deprecation warning in `crates/zeroclaw-runtime/src/rpc/upload.rs:90`.

## Local evidence

- Canonical named-agent and runtime/risk references: `examples/vonix-agent-team/config.toml`.
- Six credential-free persona starters: `examples/vonix-agent-team/personas/`.
- Persistent mode binding, operator authorization, live refresh, and thread/DM isolation: `crates/zeroclaw-channels/src/orchestrator/mod.rs`.
- Discord alias presence, configured-bot isolation, bound-thread admission, and routing: `crates/zeroclaw-config/src/schema.rs`, `crates/zeroclaw-channels/src/discord/mod.rs`.
- Disposable Git/Cargo flow: `tools/vonix_agent_team_harness.rs` and `tests/system/vonix_agent_team_harness.rs`.
- Setup, secret storage, lifecycle, binding, mode, harness, and limitations: `docs/book/src/contributing/vonix-agent-team.md`.

## Successor repair history

The first independent Sol review of commit `92f0f1deb97d8d2324a4f9913ca93741954565db`
found a terminal Discord ingress defect: mention-only admission dropped ordinary
messages in explicitly bound guild threads. Commit
`2e0cc13e2df45738213988b81caaf5f7ae28db7d` resolved admission before the gate and
added a focused test. Successor Sol reviews found and drove these repairs: a concurrency defect in `ModeBindingStore` fixed by commit `943eb50b2697053ab0d6e278aeddc73c04d1495f`; configured-bot admission isolation fixed by `17fcb3e88a00db443e5b25d0646086753ac759df`; top-level conversation binding admission fixed by `00a801c6df9794b1c93a69d8cde4c17177158c7b`; inactive/disabled binding validation fixed by `4b248c5d9bac08f3ced538db7cd5efa945cb3172`; and thread lookup failure fail-closed handling fixed by `105442b78bb484fbbd3efecc2e776173122e9176`. The latest Sol review found a seventh terminal thread-lookup status defect: collapsing REST failure and confirmed non-thread results into the same `None` state could still lose thread scope and route a mentioned follow-up to the owner profile. Commit `604f9ea93ff73f6bc457d20c5e206f11defe8c4e` preserves explicit `Thread`, `NotThread`, and `Failed` lookup states through the shared cache and fails closed on `Failed`. The targeted thread-cache regression and all prior targeted routing tests pass. The subsequent Sol review found that mention-only `/mode` messages retained the bot mention, so `<@bot> /mode builder` failed runtime command parsing and `/mode builder <@bot>` treated the tag as part of the alias. The successor repair strips the configured bot's normal and nickname mention forms before command parsing and adds a focused regression test. Existing non-command admission semantics remain covered: ordinary message bodies and mention-only attachment captions retain their original mention text. A final review also found that caching `Failed` thread lookups permanently prevented recovery after a transient Discord/API failure. The successor removes failed classifications before the next lookup, preserving fail-closed behavior for the current event without poisoning the channel instance. The next review found that a failed lookup was still reinterpreted as a top-level channel for admission/dispatch. The successor now drops the event immediately on `Failed`, retries on the next event, and never routes unresolved thread context to a profile. The latest review found that a missing or malformed authoritative mode-binding file left a previously cached binding active. The successor clears the in-memory binding map whenever refresh cannot parse/read the file, so admission and routing fail closed. The next review found a listener/router race: a message admitted under a valid binding could be cleared before routing and fall through to the channel owner. The successor records the exact active bound agent in an internal Discord-only subject marker and the router honors that admission snapshot, preventing cross-profile fallback. The latest review found that a top-level guild binding was sender-scoped, so another allowed participant could not continue the selected mode. The successor carries DM-versus-guild scope through the resolver, keys top-level guild bindings by room, and keeps DMs sender-scoped. The next review found that a failed Discord metadata lookup dropped an explicitly addressed message before admission. The successor preserves explicitly mentioned messages as top-level admissions when lookup fails, while still dropping unmentioned messages fail-closed; later events retry the failed metadata lookup. It also refuses `/mode` persistence while thread scope is uncertain, preventing a temporary lookup failure from writing a top-level binding. The prior agent-scoped history and autosave repair remains part of this candidate: runtime history and memory keys include the resolved agent alias. The latest repair probes the durable thread binding when metadata lookup fails for an explicitly addressed message, restores the thread scope and admission snapshot when a binding exists, and otherwise preserves top-level admission; unmentioned messages still fail closed. Guild messages use room-scoped history only while an active mode binding exists; unbound guild mentions retain sender-scoped history, preventing cross-user transcript sharing. The final local V14 validation passed: formatting, channel check, five targeted tests, and `git diff --check`. The singleton webhook compatibility regression found by Sol is now also covered: legacy webhook history and autosave keys remain unchanged when the bare singleton webhook entry is active. Unbound routes also retain their pre-candidate history and memory keys; agent-scoped namespaces are used only for messages admitted under an explicit mode binding. A fresh final Sol review of this exact successor remains required before Hermes acceptance.

## Latest successor verification

The V19 repair addresses the final Sol finding: queued Discord messages now re-resolve the current durable binding at execution time, while retaining the admission marker only as a safe fallback when the binding was cleared. A queued follow-up therefore observes a mode switch that persisted before its execution rather than running under a stale profile context. Local V19 gates passed: `cargo fmt --all -- --check`, Discord channel `cargo check`, six targeted tests, and `git diff --check`. Exact candidate HEAD is `439661fd7fb97b2eabb1de5177605d3555c69e06`. A fresh final Sol review of this exact successor is required before Hermes acceptance.

## Blocked evidence

Live Discord bot creation, Developer Portal intents, invitation, Gateway
round-trip, provider authentication/completion, real Vonix repository work,
GitHub fork/PR/review, systemd installation, deployment, restart, and publication
are unavailable or unauthorized. They remain `BLOCKED`; local compile, routing,
persistence, policy, and disposable-fixture evidence is not substituted for those
proofs.

## Effects

`EFFECTS=NOT_PERFORMED`. Local candidate commits were created; no push, credential
change, live message, external service call, deployment, or publication was
performed.
