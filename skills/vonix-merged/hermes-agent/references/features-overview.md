# Hermes Agent Feature Map

This is a decision-oriented map of major Hermes capabilities, not a complete API or command reference. Feature availability, providers, integrations, and counts change; for “does Hermes support X?” and exhaustive discovery, start with the generated [official docs index](https://hermes-agent.nousresearch.com/docs/llms.txt), then open the linked page before answering.

## Capability map

| Area | What Hermes provides | Reach for it when… |
|---|---|---|
| **Surfaces** | CLI, Ink TUI, native Desktop, web dashboard, messaging gateway, OpenAI-compatible API server, and ACP editor integration | The user needs a local UI, remote chat, a frontend endpoint, or an editor connection. |
| **Tools and toolsets** | A built-in registry grouped into per-platform toolsets: web, search, terminal, files, browser, vision, media, memory, delegation, cron, code execution, and integrations | The task needs actions beyond text. Use `hermes tools` and the official tools/toolsets references; availability is platform- and credential-dependent. |
| **Context and continuity** | Project context files, `@` references for files/folders/diffs/URLs, bounded memory, session resume/search, skills, and filesystem checkpoints with rollback | The agent needs repo rules, source material, durable facts, prior-session detail, reusable procedure, or a recovery boundary. |
| **Automation** | Cron jobs, loops, session heartbeats, webhooks, lifecycle hooks, `execute_code`, batch processing, and Kanban work queues | Work recurs, reacts to events, coordinates many tasks, or needs durable multi-agent state. Start with one successful manual run. |
| **Agent orchestration** | `delegate_task` for isolated child work, profiles for independent persistent state, Bot Mode for named profile-backed agents, and git worktrees for parallel coding | The work benefits from bounded parallelism or separate agent identities. Never share one profile/home between concurrent Hermes processes. |
| **Web and media** | Web search/extraction, browser automation through cloud or local CDP backends, computer use, vision, image generation, STT/TTS, voice mode, Discord voice, wake word, and native deliverable attachments | The task needs browsing, site interaction, image understanding, generated media, speech, or a file delivered through chat. Provider/model support may be required. |
| **Integrations and routing** | MCP over stdio or HTTP, plugins, custom OpenAI-compatible endpoints, provider routing, fallbacks, credential pools, external memory providers, API Server, ACP, and the Nous Tool Gateway | The task needs external tools, multiple providers, failover, pooled credentials, an IDE/frontend, or web/image/TTS/browser tools without separate keys. |
| **Execution backends** | Local, Docker, SSH, Singularity/Apptainer, Modal, Daytona, and Vercel Sandbox terminal backends | Choose local for trusted work; a container or remote backend for isolation, reproducibility, remote access, or cloud compute. Backend constraints are version- and platform-specific. |
| **Customization and operations** | `SOUL.md` personality, built-in/custom skins, plugins, dashboard extensions, local models, profiles, logs, backups, imports, and security controls | Hermes must be tailored, extended, operated as a service, moved between machines, or exposed to users. |

## Important distinctions

- **Tool vs toolset:** a tool is an action/function; a toolset groups tools and can be enabled or disabled per platform. Do not infer that every tool is enabled everywhere.
- **Skill vs memory:** skills are reusable procedures and reference knowledge loaded on demand; memory stores compact user/environment facts across sessions.
- **Memory vs session search:** memory holds curated durable facts; session search recovers details from older conversations. Memory is bounded and injected as a snapshot at session start.
- **MCP vs plugin vs native tool:** MCP connects external tool servers; plugins extend Hermes with tools/hooks/providers; native tools ship in Hermes. Use the smallest extension that meets the need and review what capabilities it exposes.
- **Profile vs Bot vs subagent:** a profile is an independent persistent Hermes home; Bot Mode gives a profile a named roster/chat presentation; a delegated subagent is a temporary child task. Never run two processes against one profile/home.
- **Gateway vs model provider:** the gateway is how messaging platforms reach Hermes; the provider supplies the LLM. Configure and verify the model first, then the gateway.
- **Automation timing:** cron is durable scheduled work; loops/heartbeats re-enter an active session; webhooks react to external events. Choose according to the trigger, not by name similarity.

## Learning paths by goal

- **Capability question:** fetch the current docs index, open the linked feature page, then confirm local support with `hermes --help` or `hermes <command> --help` through `terminal`.
- **CLI coding assistant:** install → Quickstart → CLI → tools/code execution → project context → checkpoints → verification.
- **Messaging assistant:** working model/chat → gateway setup → platform authorization/security → optional voice or Bot Mode.
- **Recurring task:** run one task manually → create cron → verify delivery and failure handling.
- **Specialist team:** profiles → Bot Mode for persistent named agents; `delegate_task` for temporary parallel work; Kanban only for durable multi-profile coordination.
- **Custom capability:** check for a skill first; use a plugin for Hermes tools/hooks, MCP for an existing external server, and core development only when neither fits.
- **Private or remote execution:** verify model compatibility → select local, Docker, SSH, Singularity, Modal, Daytona, or Vercel Sandbox → run a real tool-using chat.
- **Skill learning:** use `/learn` with a described workflow, local path, URL, or large corpus; large sources become a progressive knowledge-base skill with on-demand references.

## Sources

- [Generated documentation index](https://hermes-agent.nousresearch.com/docs/llms.txt)
- [Features Overview](https://hermes-agent.nousresearch.com/docs/user-guide/features/overview)
- [Tools & Toolsets](https://hermes-agent.nousresearch.com/docs/user-guide/features/tools)
- [Skills and `/learn`](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)
- [Persistent Memory](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory)
- [MCP](https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp)
- [Profiles](https://hermes-agent.nousresearch.com/docs/user-guide/profiles)
- [Quickstart](https://hermes-agent.nousresearch.com/docs/getting-started/quickstart)
- [Learning Path](https://hermes-agent.nousresearch.com/docs/getting-started/learning-path)
