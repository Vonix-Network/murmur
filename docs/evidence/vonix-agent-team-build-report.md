# Vonix Agent Team local build report

Date: 2026-12-07
Candidate: `vonix-agent-team-build` WPK candidate, based exactly on
`c508fee52b218ee1727189d03ceaf85a6cdf5afb` / tree
`9f7f1d6674fe7a809827313e50134363387c7073`
Ticket: `WPK-2026-12-07-v0.6`
Scope: WP1-WP4 preservation plus WPK board implementation and local trial; no external effect

## Commands

Rows marked *(predecessor)* belong to the previous candidate and were not
re-executed here; unmarked rows were run against this handoff's bytes.

| Command | Result |
|---|---:|
| `cargo fmt --all` *(predecessor)* | 0 |
| `cargo check -p zeroclaw-config` *(predecessor; subsumed by the CLI check below)* | 0 |
| `cargo check -p zeroclaw-channels --features channel-discord` *(predecessor)* | 0 |
| `cargo test -p zeroclaw-channels --features channel-discord --lib mode_bindings_persist_and_isolate_threads_and_dm_users` *(predecessor; included in the full lib suite below)* | 0 — 1 passed, 0 failed |
| `cargo test -p zeroclaw-channels --features channel-discord --lib bound_thread_bypasses_mention_only_admission` *(predecessor; included in the full lib suite below)* | 0 — 1 passed, 0 failed |
| `cargo clippy -p zeroclaw-channels --features channel-discord --lib -- -D warnings` *(predecessor)* | 101 — pre-existing `zeroclaw-providers/src/lib.rs:1121,1125` `needless_borrows_for_generic_args` |
| `cargo fmt --all -- --check` | 0 |
| `cargo test -p zeroclaw-channels --features channel-discord --lib kanban::tests` | 0 — 19 passed, 1 ignored, 0 failed |
| `cargo test -p zeroclaw-channels --features channel-discord --lib` | 0 — 2093 passed, 0 failed, 3 ignored |
| `cargo test -p zeroclaw --lib --features agent-runtime task_cli::tests` | 0 — 3 passed, 0 failed |
| `cargo test --test system system::vonix_agent_team_harness --features agent-runtime` | 0 — 1 passed, 0 failed, 0 ignored |
| `cargo check -p zeroclaw --features agent-runtime --bin zeroclaw` | 0 |
| `cargo check -p zeroclaw --no-default-features --bin zeroclaw` | 0 |
| `cargo check -p zeroclaw --lib --tests --features agent-runtime` | 0 |
| `rustfmt --edition 2024 --check tools/vonix_agent_team_harness.rs tests/system/vonix_agent_team_harness.rs` | 0 |
| `rustc --edition 2024 tools/vonix_agent_team_harness.rs -o /tmp/vonix-agent-team-harness-final && /tmp/vonix-agent-team-harness-final` *(predecessor; the workspace system test above now covers this ground)* | 0 — 1 fixture test passed, 0 failed |
| `scripts/ci/docs_quality_gate.sh` | 0 |
| `scripts/ci/docs_links_gate.sh` | 0 |
| `git diff --check` | 0 |

The WP4 workspace system test (`system::vonix_agent_team_harness`) ran to
completion in this handoff: 1 passed, 0 failed. It drives the production CLI
handler and the reserved `/task` grammar against a disposable Git/Cargo fixture
and asserts real commit/tree/test evidence, the no-evidence refusal, and a
different-profile checkoff. The earlier candidate's uncached-dependency blocker
(`accessory v2.1.0`, `assert-json-diff v2.0.2`) no longer applies because the
harness no longer needs those test-only dependencies.

Gate logs for this handoff: `<scratch>/wpksucc2/{gates.log,kanban-tests.log,`
`channel-lib.log,check-agent-runtime.log,check-no-default.log,task-cli-tests.log,`
`system-harness.log,check-tests.log}`. One intermediate attempt aborted with an
environmental `rustc` SIGSEGV while compiling the third-party `chrono-tz` crate
(suggested remedy: larger rustc stack); the rerun with `RUST_MIN_STACK=33554432`
compiled the same unchanged source cleanly, so that abort is infrastructure, not
a code failure.

The strict clippy failure remains attributable to pre-existing provider code at
`crates/zeroclaw-providers/src/lib.rs:1121` and `:1125`; Vonix channel warnings
were addressed. The build/check paths emit the unrelated pre-existing
`fetch_update` deprecation warning in `crates/zeroclaw-runtime/src/rpc/upload.rs:90`.

## WPK board evidence

- Runtime activation path: `zeroclaw task --profile <alias> ...` in
  `src/main.rs` resolves the selected `[agents.<alias>]` and its canonical
  risk profile, then uses `Config.data_dir` with
  `zeroclaw_channels::kanban::BoardStore`. Discord ingress reaches the same
  store through `process_channel_message_body` ->
  `handle_runtime_command_for_delivery` -> the reserved `/task` handler in
  `crates/zeroclaw-channels/src/orchestrator/mod.rs`.
- Persistent state path: `<data-dir>/vonix/kanban.json`; mutations use the
  load/validate/atomic-replace runtime state approach and store task fields,
  evidence, timestamps, blocked reasons, history, and the one presentation
  binding.
- Cross-process serialization (WPK successor 2): each read-modify-write runs
  under a sibling `kanban.lock` advisory file lock obtained with
  `File::try_lock` plus a process-wide gate, re-reads the committed state
  *inside* the lock, stages through a unique `create_new` temp file, and keeps
  exactly one previous generation as `kanban.json.bak`. A lock wait is bounded
  (15 s) and fails loud rather than hanging.
- Schema/recovery: `schema_version` must equal the supported version, and the
  backup is validated exactly like the primary. Unusable content falls back to
  the bounded backup and rewrites the primary; unusable primary *and* backup
  fail closed; an I/O read error is never answered from the backup.
- Focused board proof covers persistence and all six states' boundary rules,
  list filtering, malformed command reservation, empty-evidence refusal,
  different-profile checkoff, single-presentation binding, 8-thread concurrent
  mutation pressure, 4 child-process concurrent writers, the
  valid/recoverable/unsupported-corrupt recovery matrix, and bounded rendering.
- The WP4 system harness runs the **production** surfaces against its
  disposable Git/Cargo fixture: `zeroclaw::task_cli::handle_task_command` (the
  handler `src/main.rs` dispatches) for the orchestrator add/ready verbs, and
  `kanban::parse_discord_command` for the builder claim, completion, and
  reviewer checkoff command text. The earlier candidate's direct-BoardStore-only
  harness is replaced, not supplemented. Whether the harness executed in this
  handoff is recorded in the gate table below.
- WPK successor handoff (2026-12-07) gated the in-crate implementation on this
  host: `cargo test -p zeroclaw-channels --features channel-discord --lib
  kanban::tests` ran 5 tests, 0 failed; the full
  `cargo test -p zeroclaw-channels --features channel-discord --lib` ran 2070
  tests (2 ignored), 0 failed. The CLI surface in `src/main.rs` compiles under
  both `--features agent-runtime` and `--no-default-features`. The system
  harness execution status above still stands unchanged.
- Discord editable-message integration is offline-only in this candidate:
  `Channel::send_editable`/`update_editable`, Discord REST send/edit, and the
  Orchestrator single-binding/update path are implemented. Initial send and
  later edits both pass through `fit_editable_content`, which counts characters
  and refuses oversized content instead of truncating it; the board body itself
  is rendered by `render_board_with_limit`, which withholds whole trailing rows
  behind an explicit `+N more tasks not shown` footer. Route-level tests in
  `crates/zeroclaw-channels/src/orchestrator/mod.rs` drive the production
  `handle_runtime_command_for_delivery` path with an editable-channel double and
  assert the recorded create/update bodies, the bound message id, and
  thread scoping. No bot token, Gateway round trip, live thread message, or live
  board edit was performed.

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

The V25 repair addresses the final Sol finding: autosave keys preserve the established singleton-webhook key, while multi-webhook shared-agent autosaves retain each listener alias and remain distinct. The existing canonical-history identity regression now passes. Local V25 gates passed: `cargo fmt --all -- --check`, Discord channel `cargo check`, seven targeted tests (including the shared-agent webhook autosave regression), and `git diff --check`. Exact candidate HEAD is `347f2957508a597ce221ad9dbde02eb48c6faf64`. A fresh final Sol review of this exact successor is required before Hermes acceptance.

## WPK successor handoff repairs

- `src/main.rs`: the candidate insertion had attached
  `#[cfg(feature = "agent-runtime")]` and the SOP dispatch doc comment to the
  new `handle_task_command`, leaving `sop_admin_dispatch` ungated and calling the
  gated `sop_admin_request` in `--no-default-features` builds. The attribute and
  doc comment are restored to `sop_admin_dispatch`; `handle_task_command` keeps
  its own attribute and an accurate doc comment.
- `crates/zeroclaw-channels/src/orchestrator/mod.rs`: removed a stray blank line
  introduced inside the unrelated Matrix typing task.
- The remaining 13 candidate paths are byte-identical to the pinned
  `candidate-manifest.json` hashes.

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
