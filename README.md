<p align="center">
  <img src="assets/brand/murmur-logo.png" alt="Murmur" width="640" />
</p>

<h1 align="center">Murmur — the murmuration agent runtime</h1>

<p align="center">
  <strong>Own the agents. Own the data. Own the machine they run on.</strong>
</p>

<p align="center">
  <a href="LICENSE-APACHE"><img src="https://img.shields.io/badge/license-MIT%20OR%20Apache%202.0-blue.svg" alt="License" /></a>
  <img src="https://img.shields.io/badge/status-1.0.0--dev-orange" alt="Version: 1.0.0-dev" />
  <img src="https://img.shields.io/badge/Rust-1.99%2B-orange?logo=rust" alt="Rust" />
  <img src="https://img.shields.io/badge/skills-357-8A2BE2" alt="357 skills" />
</p>

---

Murmur is a single Rust binary that runs a **team of agents** on your machine: an
orchestrator that routes work, builders and workers that produce it, a reviewer
that verifies it, and a Kanban control plane that keeps every handoff
evidence-gated. It is built on the [ZeroClaw](https://github.com/zeroclaw-labs/zeroclaw)
runtime (MIT OR Apache-2.0) and extends it with agent-team orchestration, a
Kanban engine, and a 357-skill library.

Nothing here pretends to be released. `VERSION` says **1.0.0-dev**; the
[changelog](CHANGELOG.md) tracks the honest path from fork to final state under
`[Unreleased]`.

## What Murmur adds on top of ZeroClaw

- **Commander, the setup-first orchestrator** — one profile that stands up a
  whole team: it configures providers and keys, assigns skill bundles and
  tools, writes risk/runtime profiles, and provisions new agents for any
  agentic or coding task. A ready-to-clone example flock ships in
  [`examples/vonix-agent-team/`](examples/vonix-agent-team/) (builder, worker,
  reviewer, researcher, ops).
- **Kanban control plane** — boards, autonomous task claims, evidence-gated
  completion, and **cross-profile check-off** (the profile that finishes work
  never verifies it). Board mutations serialize across threads and processes;
  schema-versioned state with bounded backup/recovery.
- **357-skill library** (`skills/murmur/`) — 343 skills carried verbatim from
  the Hermes and ZeroClaw source trees + 14 merged expert skills, authored
  **reference-based**: a lean `SKILL.md` router plus deep `references/` files
  loaded on demand. 100.0% source containment, measured and republished in
  [docs/skills-merge/SKILLS-COVERAGE.md](docs/skills-merge/SKILLS-COVERAGE.md).
- **Pluggable model routes** — any OpenAI-compatible endpoint, per-agent
  routing, fallback chains, and live context-window metadata (no silent 32K
  truncation).
- **Evidence-gated everything** — task completion requires evidence records;
  check-off requires a different profile; the merge pipeline ships its own
  reproducible gates ([docs/skills-merge/](docs/skills-merge/SKILLS-INVENTORY.md)).

## Quick start

### Build from source

```bash
git clone https://github.com/Vonix-Network/murmur.git
cd murmur
cargo build --release -p zeroclaw
```

### Configure a team

```bash
./target/release/zeroclaw quickstart            # one-shot: provider, first agent
```

Or start from the full agent-team example — config plus the six personas:
[`examples/vonix-agent-team/`](examples/vonix-agent-team/).

A minimal working shape (full reference: [provider configuration](docs/book/src/providers/configuration.md)):

```toml
schema_version = 4

[providers.models.custom.my-provider]
kind = "openai-compatible"
uri = "https://<host>/v1"
model = "<model-id>"
context_window = 200000            # take it from the provider's /models metadata
wire_api = "chat_completions"

[agents.orchestrator]
model_provider = "custom.my-provider"
risk_profile = "orchestrator"
skill_bundles = ["murmur"]

[risk_profiles.orchestrator]
level = "supervised"
workspace_only = true
```

### Run

```bash
./target/release/zeroclaw agent -a orchestrator    # interactive chat
./target/release/zeroclaw task list                # the Kanban CLI
./target/release/zeroclaw service install && \
./target/release/zeroclaw service start            # run it always-on
```

Full walkthrough: [Quick start](docs/book/src/getting-started/quickstart.md) ·
[Channels](docs/book/src/channels/overview.md) ·
[Security model](docs/book/src/security/overview.md) ·
[Architecture](docs/book/src/architecture/overview.md).

## Skills

Every skill ships with provenance: where its content came from, what was
merged, and what was redacted. The merge evidence — inventory, cluster map,
coverage metrics, conflict ledger, and the reproducible pipeline — lives in
[`docs/skills-merge/`](docs/skills-merge/SKILLS-INVENTORY.md).

Write skills **reference-based**: a router in `SKILL.md`, depth in
`references/`. The doctrine and the budgets are documented in
[REFERENCE-BASED-SKILLS.md](docs/skills-merge/REFERENCE-BASED-SKILLS.md).

## Roadmap to 1.0.0

Per [ADR-0001](docs/adr/ADR-0001-engine-combination.md), 1.0.0 combines three
engines: the **ZeroClaw kernel** (runtime, channels, control plane), the
**Oh My Pi edit engine** (line-anchored patching, builtins, TUI, MCP), and
**Hermes doctrine** (skills, evidence gates, multi-profile dispatch). In
progress: the Messages wire protocol beside Chat Completions/Responses, guided
setup (`zeroclaw init`), provider/key management in UI + CLI, and the Murmur
guides. See [CHANGELOG.md](CHANGELOG.md) for the complete path.

## Contributing

Start with [how to contribute](docs/book/src/contributing/how-to.md). Skills
merge through the evidence pipeline (inventory → cluster → coverage → conflicts
→ operator decision) — never silently. Durable work tracking is on
[GitHub issues](https://github.com/Vonix-Network/murmur/issues).

## Security

Do not file public issues for security vulnerabilities. See
[SECURITY.md](SECURITY.md) for the full policy. Secrets live in the local
encrypted store (`enc2:` entries in the deployment config); keys are entered
interactively and never stored in the repository.

## License & attribution

Dual-licensed: [MIT](LICENSE-MIT) OR [Apache 2.0](LICENSE-APACHE) — you choose
either. Murmur is a fork of [ZeroClaw](https://github.com/zeroclaw-labs/zeroclaw)
and stands on the shoulders of its community; the **ZeroClaw** name and logo
remain trademarks of ZeroClaw Labs. Skill content carries per-skill provenance
in [skills/murmur/](skills/murmur/).
