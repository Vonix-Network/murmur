# Vonix Agent Team (local candidate)

Ticket `WPK-2026-12-07-v0.6-deepseek-successor-4`, based on
`1018c9790a7faaf8e4e479a4a5df4cd522b2bf87` / tree
`6a5ef5e01f503e046197327a18be01ca5dc9a1cc`. This documentation describes an
unaccepted source candidate; review and acceptance remain outstanding.

This candidate uses ZeroClaw's existing named-agent configuration as the
canonical team registry. A team mode is an existing `[agents.<alias>]` entry;
its provider/model reference, runtime profile, risk profile, workspace,
memory, identity, skills, cron jobs, and MCP bundles continue to resolve from
the normal ZeroClaw config lifecycle. The mode binding file stores only the
selected alias for a Discord conversation:

`<data-dir>/vonix/mode-bindings.json`

That file is runtime session state, not a second policy registry. A restart
reloads the alias and resolves the current canonical profile. A thread is
scoped by Discord channel alias, room, and thread ID; a DM is additionally
scoped by user. The binding is atomically replaced and the transition is
logged with old/new aliases without logging credentials.

## Safe starter

Copy `examples/vonix-agent-team` from the repository root into a
disposable local directory. It defines these conservative starter profiles:

- `orchestrator`: supervised planning and bounded delegation
- `builder`: supervised workspace writes and approved shell commands
- `deepseek-worker`: bounded worker profile
- `reviewer`: read-only, with only `file_read`
- `researcher`: read-only local research
- `ops`: supervised operational inspection

The example has six disabled Discord aliases, placeholder provider URI/model
values, relative disposable workspaces, and no credentials. Set provider keys
with `zeroclaw config set` or a protected `ZEROCLAW_...` environment override;
set each Discord token in protected config/env storage before enabling an alias.
Never put a token in an example, persona file, test fixture, log, or commit.

## Profile lifecycle

The existing CLI/config surface is the lifecycle boundary:

```text
zeroclaw agents list
zeroclaw doctor
zeroclaw channel start
zeroclaw service install
zeroclaw service start
```

Disable an agent or channel alias in config to stop only that profile. The
channel supervisor builds independent runtime contexts; a failing profile is
reported without taking down the other contexts. Service installation and
start are operational actions and are not performed by this repository
candidate.

## Discord routing and mode switching

Each enabled `[channels.discord.<alias>]` has its own token reference,
presence, mention policy, and filters. The existing Discord admission path
keeps DMs per profile/user, ignores messages addressed to another bot, and
requires a mention for an unbound guild message. Once a thread is explicitly
bound, every message in that thread routes to the bound profile.

An authorized operator can use:

```text
/mode                 # show the current binding
/mode builder         # bind this DM/thread to builder for the next message onward
/mode default         # clear the explicit binding and restore the channel owner
```

Authorization is the existing agent-scope/peer-group operator check and is
deny-by-default. The switch persists and records old/new aliases. Unknown,
disabled, or non-dispatchable profiles are rejected. The Discord Gateway
presence is sent in the normal IDENTIFY payload for a configured alias; live
Gateway delivery still requires a real enabled bot and portal permissions.

## Modes and restrictions

Mode presets are composed from the existing `runtime_profiles` and
`risk_profiles` references. Provider/model selection belongs to
`providers.models`; prompt/persona inputs belong to the profile workspace
(`IDENTITY.md`, `SOUL.md`, and the persona starter files); tool, path, and
approval restrictions belong to the runtime policy. They are enforced by the
existing tool/path/approval checks, not by prompt text. In particular, the
starter reviewer cannot write and the builder cannot escape its workspace.

Skills, scheduled jobs, and MCP access remain opt-in through their existing
per-agent bundle references. An omitted MCP bundle grants no MCP servers.

## WPK Kanban board

The board is runtime state under the canonical data directory:

```text
<data-dir>/vonix/kanban.json
```

It is not a second agent or policy registry. Each record contains its id,
title, brief, assignee, state, creator, evidence records, timestamps, blocked
reason, and state history. The states are `Backlog`, `Ready`, `In Progress`,
`In Review`, `Done`, and `Blocked`.

Read-modify-write and recovery operations use a sibling `kanban.lock` advisory
file lock and a process-wide gate, so concurrent CLI and Discord mutations across
threads and processes serialize instead of overwriting sibling tasks,
transitions, or history. Each write stages to a unique temporary file and
renames it into place, so a reader never observes a partial board. The previous
committed generation is normally retained as the single bounded backup,
`kanban.json.bak`. The first presentation bind records the same binding in
both copies.

The store refuses a board whose `schema_version` is not the version this build
writes. If the primary file is missing and the single backup exists, the load
recovers the backup and restores it as the primary. Only when both generations
are absent does first-run loading initialize an empty board. If the primary is
malformed, has an unsupported version, or fails structural validation, the load
also falls back to the backup, which must pass the same validation; the
recovered state is written back over the primary. Any backup read or validation
failure, or any other primary I/O failure, fails closed and never silently
continues with an empty board. Recovery restores previously accepted bytes
only; it never invents tasks, grants, or a presentation binding.

Board permissions resolve from the selected agent's existing risk profile
`allowed_tools` list. The starter config names the capabilities explicitly:
`kanban.task.list`, `kanban.task.add`, `kanban.task.ready`,
`kanban.task.claim`, `kanban.task.complete`, `kanban.task.checkoff`,
`kanban.task.block`, `kanban.task.unblock`, and
`kanban.task.present`. An empty `allowed_tools` list does not grant these new
capabilities.

The local CLI route is:

```text
zeroclaw task --profile orchestrator add WPK-1 --title "Bounded change" --brief "Proof required"
zeroclaw task --profile builder list --state Ready
zeroclaw task --profile builder state WPK-1 claim
zeroclaw task --profile builder state WPK-1 complete --evidence "commit=<sha> tree=<tree> tests=cargo test --offline --quiet: passed"
zeroclaw task --profile reviewer state WPK-1 checkoff
```

Discord reserves the same operations before link enrichment and model routing as
`/task add`, `/task list`, and `/task state`. Authorization and transition
checks are runtime checks: claiming requires `Ready`, completion requires the
assigned worker and non-empty evidence, and checkoff requires `In Review` plus
a different profile from the worker. Blocking and unblocking require a
non-empty reason. Blocking an already blocked task is refused. A malformed or
unauthorized `/task` command receives a refusal. If a value begins with `--`,
quote it to pass it as literal text.

An Orchestrator profile with `kanban.task.present` can create one editable
board message scoped to its Discord thread. The first-presentation reservation
is stored in `kanban.presentation.reserve` beside `kanban.json` under the
cross-process board lock. The lock is released while Discord processes the
create request. Only the reservation owner can bind the returned message ID
to the reserved scope. The store clears the reservation only after it reads
and validates that binding in both the primary and the bounded backup. If the
primary is then lost, recovery restores the same message ID from the backup.
An ambiguous send, failed write, or failed read-back during binding retains
the reservation and prevents a second create across restarts, even if
recovery yields an unbound board. Operator reconciliation must establish
whether the message exists before clearing an unresolved reservation.

The first bind re-renders the current board and edits the same message to
include mutations accepted during creation. Later accepted mutations in that
scope edit the bound message. A different thread cannot adopt it. Acting-profile
notes are sent as normal threaded replies.

The board text is rendered to fit the transport's 2000-character message
limit. Rather than truncating, the renderer keeps the leading rows that fit and
appends `_+N more tasks not shown; run /task list._`, so a large board stays
inside one message, keeps every rendered row whole (no split character or
partial task line), and states how many rows it withheld. The Discord adapter
applies the same character-count limit to both the initial send and later edits,
preserves tag-like task text as rendered, and refuses oversized content. The
adapter, route, and persistence tests operate offline.

## Offline harness

Run the deterministic disposable fixture harness with:

```text
cargo test --test system system::vonix_agent_team_harness --features agent-runtime -- --nocapture
```

It creates a temporary Git/Cargo repository, creates the board task through
`zeroclaw::task_cli::handle_task_command` (the handler the `zeroclaw task`
binary dispatches, not a test-only copy), promotes it through Ready, expresses
the builder and reviewer verbs as the `/task` command text the Discord ingress
reserves and parses with `kanban::parse_discord_command`, refuses completion
without evidence, applies a builder change, runs the fixture tests, records the
real commit/tree/test payload, moves the task through In Review to Done by a
different reviewer profile, and performs a reviewer read without changing the
fixture. No live provider or Discord request is made, and live Gateway
behavior is not claimed.

The in-crate route tests in
`crates/zeroclaw-channels/src/orchestrator/mod.rs` additionally drive
the inbound command handler against an editable-channel double that
records the production `send_editable`/`update_editable` calls, their bodies,
and the recipient/thread scope, including concurrent first-delivery behavior.
The tests verify the local path through dispatch and delivery. Live Discord
Gateway and REST behavior require separate verification.

When workspace test dependencies are unavailable offline, the same proof can
be run without the workspace test graph:

```text
rustc --edition 2024 tools/vonix_agent_team_harness.rs -o /tmp/vonix-agent-team-harness
/tmp/vonix-agent-team-harness
```

That run writes `target/vonix-agent-team-harness-evidence.json` and removes
the disposable fixture afterward.

## Limitations and blocked evidence

This candidate does not possess Discord Developer Portal credentials, a real
bot token, provider credentials, a Vonix production repository checkout, or
authority to publish/deploy. Therefore live Gateway presence, real Discord
thread behavior, provider completion, external repository commits, GitHub
review, systemd installation, and publication remain **BLOCKED**. Local
routing, persistence, policy enforcement, configuration, and fixture evidence
must not be presented as live proof.
