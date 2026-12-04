# Vonix Agent Team local build report

Date: 2026-12-04
Candidate: `vonix-agent-team-build` at commit
`105442b78bb484fbbd3efecc2e776173122e9176` (based on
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
added a focused test. A fresh Sol review of that successor found a separate terminal concurrency defect: separate `ModeBindingStore` instances could lose one command's update during concurrent read-modify-write persistence. Commit `943eb50b2697053ab0d6e278aeddc73c04d1495f` adds a process-wide per-path lock held across refresh, mutation, and atomic rename, plus a shared-lock regression assertion. A fresh Sol review of that successor found a third terminal configured-bot isolation defect: when `listen_to_bots` was enabled, a configured bot author could pass admission and mention another configured bot. Commit `17fcb3e88a00db443e5b25d0646086753ac759df` rejects every known configured bot author before the `listen_to_bots` exception and adds a focused regression test. A fresh Sol review of that successor found a fourth terminal top-level conversation defect: the admission resolver only checked thread IDs, so an explicitly bound top-level guild conversation could not admit ordinary unmentioned follow-ups. Commit `00a801c6df9794b1c93a69d8cde4c17177158c7b` resolves both thread and sender-scoped conversation bindings before mention-only admission. A fresh Sol review of that successor found a fifth terminal inactive-binding defect: a persisted alias could be disabled after binding, but the admission resolver still bypassed mention-only filtering and the router could fall back to the channel owner. Commit `4b248c5d9bac08f3ced538db7cd5efa945cb3172` validates the bound alias against the live enabled/dispatchable agent registry before bypassing admission. A fresh Sol review of that successor found a sixth terminal thread-lookup failure defect: a REST failure returned no thread parent, but the admission resolver could still waive mention-only filtering using the persisted thread binding; normalized routing then lost the thread scope and could fall back to the channel owner. Commit `105442b78bb484fbbd3efecc2e776173122e9176` makes the resolver distinguish confirmed threads from top-level conversations and fails closed for an unresolved thread lookup. A fresh final Sol review of this exact report commit remains required before Hermes acceptance.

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
