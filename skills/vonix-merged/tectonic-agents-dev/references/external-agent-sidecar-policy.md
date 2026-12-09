# External agent software as Tecton sidecars

Use when the owner asks whether to replace Hermes, add Letta / Agent Zero / OpenHands / CrewAI / LangGraph, or bolt memory/sandbox products onto Tectonic Agents.

This is a product-boundary note, not acceptance that any sidecar is wired, deployed, or safe for customers.

## Locked runtime

Tecton is a **Hermes-per-tenant** SaaS. Authority lives in:

- `AGENT-ARCHITECTURE.md` — six tenant roles + platform Researcher
- `docs/PRODUCTION-AGENT-PLATFORM-BLUEPRINT.md` — no extra customer-facing personas
- `tenant-runtime/` — one isolated `HERMES_HOME` + systemd unit per tenant
- control-plane RLS, trust-gate, panel-mcp, metering

`IF` a proposal replaces the tenant Orchestrator, `THEN` reject it.
`IF` a proposal adds a second always-on orchestrator (CrewAI, LangGraph, Letta as the loop, OpenHands as the tenant runtime), `THEN` reject it.
`MUST NOT` give Letta, Agent Zero, OpenHands, E2B, Daytona, Mem0, Zep, or Honcho panel-mcp, `TECTON_KEK`, Stripe, host shell, or `/opt/tecton/tenants/*`.

Workers remain candidates. Hermes owns routing and acceptance. Owner authority is still required for production effects.

## Role → sidecar map

| Tecton role | Allowed sidecar class | Do not give it |
|---|---|---|
| Orchestrator | optional **tenant-keyed memory** (Honcho first; Zep if temporal facts earn it) | effectors, panel, a second loop |
| Server Manager | none | any foreign agent OS |
| Support / RAG | same tenant memory store as Orchestrator | write/effect tools |
| Moderation | cheap filter/triage only | a new agent runtime |
| Developer | **quota’d sandbox** via Hermes backends (Daytona / E2B / Modal / Docker) or OpenHands *inside* that sandbox | host FS, panel, ship authority |
| Code Reviewer | none (stay observe-only) | sandbox write, terminal, ship |
| Platform Researcher | Letta-style sleeptime / dreaming on **public** sources + scrubbed queue rows | tenant homes, raw queue dumps |

## Ranked product bets (candidate only)

1. **Developer Sandbox SKU** — highest ROI. Map onto `scratch_manager.py`, signed artifacts, purge-in-`finally`, and metered scratch minutes. Hermes already lists Docker / Modal / Daytona / Vercel Sandbox as terminal backends.
2. **Tenant Memory add-on** — Honcho is the lowest-friction Hermes-named client. Zep if “this crash started after update X” needs a temporal graph. Mem0 only if self-hosted and tenant-keyed. Never send player names, IPs, panel URLs, or tenant home paths to a shared cloud memory.
3. **Researcher dreaming** — Letta sleeptime idea, platform-only, still behind `docs/RESEARCHER-PRIVACY-CONTRACT.md`.
4. **Agent Zero** — rare isolated GUI/browser worker in its own Docker. Official posture is “full Linux computer”; keep it off this host and off `/opt/tecton`.

## Hard no

- Do not add Architect / Builder / Verifier as customer agent cards.
- Do not run two bosses. Hermes routes; sidecars return candidates.
- Do not treat official marketing pages as live Tecton capability.
- Wiring any sidecar is a separate R3 design packet + owner pin. This file is not that packet.

## Official product shape (2026-08-18 reconnaissance)

Condensed, not a docs mirror. Re-check live vendor docs before implementation.

- **Hermes** — operator + Tecton tenant loop; Discord/Telegram gateway; skills; cron; subagents; MCP; multiple terminal backends.
- **Letta** — memory-first runtime (MemGPT lineage, MemFS, sleeptime). Current product is `letta-code`. Old V1 server is archived/unsupported.
- **Honcho** — memory infrastructure / peer representations; names Hermes as a client; managed or self-host.
- **Mem0** — drop-in memory layer, not a runtime.
- **Zep** — temporal context-graph memory.
- **Daytona / E2B** — isolated execution of AI-generated code.
- **OpenHands** — coding-agent control center. Unsandboxed install has full filesystem access.
- **Agent Zero** — Dockerized Linux desktop + annotated browser. Keep isolated.
- **CrewAI / LangGraph** — competing orchestrators. Out of Tecton tenant scope.

## Owner next step

Design packets only until explicit approval:

1. Developer Sandbox: Daytona vs E2B vs Modal onto scratch + artifacts + metering
2. Tenant Memory: Honcho vs Zep vs Mem0 behind the Researcher scrub gate
3. Both as one additive `docs/` candidate — still not live
