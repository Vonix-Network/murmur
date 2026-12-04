# Vonix Agent Team (local candidate)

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

Copy [`examples/vonix-agent-team`](../../../examples/vonix-agent-team) into a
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

## Offline harness

Run the deterministic disposable fixture harness with:

```text
cargo test --test test_system system::vonix_agent_team_harness -- --nocapture
```

It creates a temporary Git/Cargo repository, commits an orchestrator plan,
applies a builder change, runs the fixture tests, and performs a reviewer read
without changing the fixture. The harness emits commit and test evidence in
the disposable fixture and the candidate's build report records the command
result. No live provider or Discord request is made.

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
