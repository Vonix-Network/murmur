# Agent / face / profile catalog

Observed 2026-08-18. Catalog presence is not a seat. Phase C packages are not installed.

## Faces (conversation)

| Face | When | Good for | Must not |
|---|---|---|---|
| **GPT-5.6 Luna** `openai/gpt-5.6-luna` | **Default cheap orchestrator** (Sol: `KEEP_LUNA_FACE`) | Classification, integration, cheap high-volume implement/refine, Luna one-shots from a Grok session | Accept its own candidate; authorize effects; dump fat prefixes |
| **Grok 4.6** SuperGrok / this Discord session | **Explicit fast face** only | Fast orchestration, eligible non-sensitive first-pass, Grok Build CLI | Default face; verify itself; see protected payloads; classify R3 data |

Same authority in both faces. Prefix hygiene beats a face swap.

## Model workers (temporary)

| Agent | Good for | Must not |
|---|---|---|
| **Grok 4.6 Build CLI** `grok-4.6` | Eligible non-sensitive plan / research / UI first-pass / broad debug | Secrets, R3+ classify, verify, accept, effects |
| **GPT-5.6 Terra** | Narrow typed/schema-bound candidates | Broad design, verification, effects |
| **GPT-5.6 Sol** `openai/gpt-5.6-sol` | Independent read-only R3/R4/locked verify. Reuse one companion session | Write, deploy, implement, accept, set its own trigger |
| **Claude Opus 5** Claude Code CLI | Trigger-only UI/design brief or structure/risk review | Default face; Codex transport; verify its own lineage |
| **Sonnet-class** approved route (owner says **"Sonic"**) | R3 data-class / taint pin; cheap non-sensitive polish | Independence gate; protected work on logged ineligible routes |
| **Fable 5** | — | **Never a seat** |

**The owner names models by nickname, not by route id.** Resolve the nickname to a
model *family* before you search for anything attributed to it.

| Owner says | Means |
|---|---|
| **Sonic** | Sonnet-class (Claude) |
| Luna / Terra / Sol | the GPT-5.6 tier named |

A nickname is **not** a profile name, a Discord bot name, a host, or a branch. Work
the owner attributes to "Sonic" lives in whatever lineage ran Sonnet — so searching
the filesystem, `gh` branches, and profile directories for the literal string finds
nothing, and that empty result reads exactly like "the work was never done". Ask, or
infer from the model family, before concluding an artifact is absent. When the owner
volunteers the mapping ("X is <model>"), record it here rather than re-deriving it.

## Durable profiles (domains)

| Profile | Owns | Must not |
|---|---|---|
| `default` / Oro / this Hermes | System Admin + Dev orchestration, evidence, host-safe admin | Invent a second orchestrator |
| `venix` | Minecraft / Pterodactyl / mods | Web or Tecton ownership |
| `webdev` | Non-Tectonic web artifacts | Discord, creds, deploy |
| `tectonic` | Tectonic Agents product | General host admin (Tecton undeployed until owner says) |
| `vonix-ops` | nginx / host / deploy mechanics after authorization | Changing product requirements |

## Research tools (native, installed)

| Tool | Good for | Must not |
|---|---|---|
| `web_search` + **ddgs** | Keyless search | Treat search as extract |
| `web_extract` + **http-extract** | Public HTML/docs | JS apps, PDFs, private URLs |
| **`jina_extract`** | Explicit public JS/PDF via `r.jina.ai` | Default fallback; localhost; signed/private URLs |

This Discord process may still show Firecrawl extract until the owner reloads the gateway.

## Sidecars (deferred — not installed)

| Name | Intended later role | Hard deny |
|---|---|---|
| Honcho / Zep / Mem0 | Bounded memory sidecar | Hermes secrets, production mounts |
| Letta | Offline/sleeptime research on non-secret notes | Privileged host, second gateway |
| Crawl4AI | Loopback Firecrawl-class extract | Host network, Docker socket |
| Agent Zero | Isolated disposable GUI/Linux worker | `/root`, unrestricted host |
| OpenHands | Sandboxed coding worker | Production mounts, effect authority |
| Daytona / E2B | Disposable compile/test sandbox | Live host bind |
| CrewAI / LangGraph | — | **MUST NOT** become orchestrator |
| Firecrawl Compose | — | Out of scope as a free extract fix |

Install only after a successor pin with version/digest, peak disk, ports, rollback, and predicted free ≥ 9 GiB.

## Public doctrine

- Default flow: `https://share.vonix.network/orchestration_flow.html`
- Dual-face page: `https://share.vonix.network/dual-face.html`
- Agent teams: `https://share.vonix.network/agent-teams.html`
