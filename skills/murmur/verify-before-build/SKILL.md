---
name: verify-before-build
description: Before writing code for multi-hour builds that depend on external SDKs/APIs/accounts, verify the dependency actually exists at the version/shape claimed. Dispatch research subagents with web tools. Present a grounded design to the operator for sign-off before committing to implementation.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/verify-before-build sha256:ba437eff78091bd5; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Verify Before Build

When a user says "build X using the official Y SDK" or "wire it into the Z platform," the failure mode is **inventing an SDK / API / endpoint that doesn't exist, or assuming a service has a feature it doesn't**. Hours of code against an imagined surface. Hard to recover from.

This skill is the pre-build verification + design-review pattern. Load it before non-trivial integrations, broker/exchange wiring, "official agentic" anything, third-party SDK choices, or any "build me a bot for [service]" request where the service's agent/API surface isn't your verified knowledge.

## The trigger list (when to STOP and load this)

- "build me a [bot/agent/tool] for [service X]"
- "use the official [vendor] [SDK/MCP/API]"
- "wire this into [platform]"
- "[service] just released [agent feature], use it"
- Any architecture call where wrong path = hours wasted
- Multi-hour build estimates where >50% of the work depends on a vendor surface you haven't personally verified this session

## What this skill IS NOT

- NOT a substitute for `spike` (throwaway code to validate an idea you'll keep building on).
- NOT a substitute for `plan` (writing the implementation plan after you've validated).
- NOT for tiny tasks. A 10-minute script doesn't need this.
- NOT for things you've personally verified in the current session via direct tool calls.

## The pattern (in order)

### 1. Pause and acknowledge the verification need

When the trigger fires, do NOT write code yet. Reply with:
1. What you'd build if you took the request at face value
2. What you'd need to verify first (specific assertions: "Robinhood has a public agentic MCP at URL X" / "Service Y SDK supports OAuth flow Z" / "Vendor W's MCP server is on the official list")
3. Offer to dispatch research before committing

The operator can override ("just build it"), but the offer is the gate.

## 2. Dispatch parallel research subagents — RULES

This is the load-bearing step. Read these rules carefully.

### Use `delegate_task` with `tasks=[...]` for parallel dispatch

Up to 3 concurrent subagents per user (config-dependent). Each one handles ONE research domain. Don't pile everything into one agent.

### EVERY research subagent MUST have `toolsets=["web", "terminal"]`

This is the most-bitten gotcha. A subagent dispatched without web tools will return a hollow summary (or a literal call to `skill_view` like it was trying to invoke a tool) instead of actual research. Symptoms of a no-web dispatch:
- Subagent summary is "I'll research this systematically. Phase 1: Broker APIs" repeated 10 times (the agent looped on its own plan)
- Or it's a short JSON-shaped tool-call that never executed
- Or it's confident-sounding markdown with NO cited URLs

If you see those symptoms, **re-dispatch with `toolsets=["web", "terminal"]`** before trusting anything. Don't just accept the first response.

`terminal` is included alongside `web` because curl / web_extract via terminal is the fallback when web_search rate-limits or page is JS-rendered.

### Specify deliverable format with citations REQUIRED

In each subagent's `context` field, demand:
- Numbered findings, each with at least one cited URL (DOC, BLOG, GITHUB, or PRESS-RELEASE)
- "No verified source found" wherever you can't cite — explicit, not silent
- Ranked recommendation at the end
- Honest uncertainty over confident guesses

Without this framing, subagents will pad with plausible-sounding inventions. With it, they say "no verified source" cleanly when something doesn't exist.

### Pass current state into `context` so subagents don't recommend what we already have

If we already have X, Y, Z, list them. Otherwise the subagent will list the same things as "recommendations" and waste a slot.

### Split by domain, not by question count

Good split:
- Subagent A: "Does vendor X's claimed feature exist? Verify."
- Subagent B: "What's SOTA in domain Y? What signal sources / patterns?"
- Subagent C: "Alternative vendors / fallbacks if A returns nothing."

Bad split (all into one):
- Subagent A: 50 questions across vendor existence + SOTA survey + alternatives + regulatory landscape

## 3. Synthesize before designing

When the subagents return:
1. Read the citations. Click through anything important (curl the URLs yourself if web_extract didn't already capture them).
2. Find conflicts and uncertainties — call them out explicitly.
3. List what's verified, what's still uncertain, what's blocked on the operator (account, key, etc.).
4. Estimate the build (hours, not days; phases, not phases-within-phases).
5. Identify decision points the operator must make BEFORE you commit hours.

## 4. Present design + decision matrix BEFORE writing code

Use `clarify()` with 3-4 concrete options:
- "Path 1: build with verified vendor, phased, operator unblocks first phase"
- "Path 2: alternative vendor with stronger API but less brand fit"
- "Path 3: hybrid (start with verified, layer alternative later)"
- "Path 4: pause and let operator gather more inputs"

Include cost/effort honest estimates. Include explicit "I don't have your API key yet" / "you need an account at X" type blockers.

## 5. Only AFTER sign-off, start P1

Then push autonomously per the operator's "never ask to resume" rule, checkpointing between phases.

## Anti-patterns to avoid

### Inventing an SDK

Symptom: "I'll use the official Vendor SDK at `vendor.com/agent/sdk`" — without ever having verified that URL exists.

Recovery: When the operator says "use the official Y" for any service you don't have personal verified knowledge of, this skill triggers. Always.

### Citing your training data as fact

Symptom: "Robinhood has an OAuth API at .../oauth/token" — quoting from memory.

Recovery: When the operator references a feature you only know from training, treat it as a hypothesis to verify, not a fact to code against. Cite docs you fetched THIS session.

### Single mega-prompt subagent

Symptom: One subagent with 30 questions across 5 unrelated domains. Returns shallow on everything.

Recovery: Split by domain. 3 parallel subagents each focused.

### Subagent without web tools

Symptom: Long, confident-sounding output with NO cited URLs. The looped-plan symptom.

Recovery: Always `toolsets=["web", "terminal"]`. Verify the subagent's `api_calls` count is > 5 and `tool_trace` shows actual `terminal`/`web_search` calls. If it shows 1 api call and no trace, re-dispatch.

### Skipping the design-review step

Symptom: Subagents return findings → you start writing code immediately → 3 hours in, operator says "wait, I wanted Y not X."

Recovery: Always present design + clarify() decision matrix BEFORE phase 1 of code.

## Real-world verified example (2026-06-21 session)

Operator said: "I need a Robinhood-focused stock bot using the official agentic setup."

Naive path: assume Robinhood has an "agentic setup," write code against an imagined SDK, fail.

Verify-before-build path:
1. Acknowledged: "by 'official agentic setup,' do you mean a specific product?"
2. Dispatched 3 parallel subagents — A on Robinhood, B on crypto-trader SOTA (existing bot), C on stock-trader landscape — ALL with `toolsets=["web", "terminal"]` + citation-required deliverables.
3. Subagent A returned VERIFIED: Robinhood Agentic Trading MCP launched May 27, 2026, endpoint `https://agent.robinhood.com/mcp/trading`, OAuth via Streamable HTTP, NOT a REST API. With citation URLs.
4. Subagent B and C dispatched without web tools the first time → returned looped-plan hollow output → **re-dispatched with web tools** → returned with citations.
5. Synthesized findings → presented architecture + cost estimates + decision matrix via `clarify()` → operator chose phased order.
6. Started P1 code only after sign-off.

Receipts: see `references/verified-2026-research-patterns.md` for the actual subagent dispatch prompts, deliverable format, and synthesis structure that worked.

## Capability discovery: probe the provider before declaring a capability dead

When a *first-party Hermes capability* fails — `image_generate` returns `auth_required`, `vision_analyze` returns a 401, TTS refuses — do NOT conclude "image gen is broken / needs Codex OAuth" and stop. The default backend for that capability is often a SEPARATE auth from the model/inference provider, and the configured **custom LLM provider may itself expose the capability** through an OpenAI-compatible sub-route. Route around the broken default instead of blocking the build.

Verification recipe (structure-only, no secrets printed):
1. Read the active provider base_url + api_key from `~/.hermes/config.yaml` `model:` block (or providers block). Never echo the key.
2. `GET {base_url}/models` with `Authorization: Bearer <key>` and grep the returned ids for capability markers:
   - images: `image|dall|flux|sd|imagen|gpt-image|diffus`
   - audio/tts: `tts|audio|speech|whisper`
3. If a capable model id exists, hit the OpenAI-compatible sub-endpoint directly with urllib/curl:
   - images: `POST {base_url}/images/generations` `{model, prompt, n, size}` → read `data[0].b64_json` or `data[0].url`
   - (same idea for `/audio/speech`, `/audio/transcriptions`)
4. Distinguish error classes — they mean different things:
   - `401/404` → wrong auth or endpoint doesn't exist → this route is genuinely unavailable, fall back.
   - `502 service_unavailable` / `429` → endpoint + auth are CORRECT, upstream is transiently down → **retry with backoff; do NOT rewrite config.** Getting a well-formed JSON error (not an HTML 401 page) confirms your wiring is right.
5. If transiently down, launch a background watcher that polls the probe endpoint every ~30s and generates the full asset set the moment it recovers (`terminal(background=true, notify_on_complete=true)`), then continue the main build. Don't sit blocked on someone else's outage.

The lesson generalizes: a failing default capability backend is a *routing* problem to diagnose, not a hard "feature unavailable" wall. See `references/capability-discovery-via-provider-models.md` for the exact probe + generator script pattern.

## Version-port toolchain verification (Minecraft/NeoForge and similar ecosystems)

For a multi-version port, treat the target toolchain as an external API surface even when the source project already builds on an older lane. Verify the target's actual published metadata before copying or mutating source:

1. Query the target platform's Maven metadata, POM, and Gradle module file. Record the exact target version, published capabilities, JVM attribute, and any tool/plugin version evidence.
2. Read the official toolchain repository or documentation for the target branch. Prefer the target branch's own wrapper and properties over the older project's wrapper.
3. Create a fresh target lane beside the baseline. Do not mutate the working version lane to make it compile.
4. Build a minimal viable target first: one entry point, target metadata, resources, and the smallest dependency set. Run Gradle task discovery and a clean build before moving the full source tree.
5. Port source in explicit adapter layers. If compiler errors show structural API changes (for example factories replacing constructors, renamed permissions, or removed lifecycle abstractions), quarantine the unported source in a clearly named pending tree rather than claiming a full port.
6. Use the target toolchain's supported packaging mechanism. For NeoForge ModDevGradle 2.x, use `jarJar(implementation(...))` and inspect `META-INF/jarjar/metadata.json`; do not carry over Shadow/Loom assumptions without verifying equivalent tasks.
7. Report scaffold-build success separately from full-port success. Include exact commands, exit codes, artifact paths/hashes, and unresolved adapter blockers.

A reusable evidence recipe and the observed NeoForge 26.1.x metadata/toolchain transition are in `references/version-port-toolchain-verification.md`.

## When to skip this skill

- The user's request is literally "explore" or "spike" something throwaway — use `spike` instead.
- You've personally verified the vendor surface earlier in this session via direct tool calls (don't re-research).
- The build is <30 min, single file, no external SDK risk.
- The user explicitly says "skip the research, I know X exists" and accepts the risk.

## Files

- `references/verified-2026-research-patterns.md` — actual subagent context blocks + deliverable formats from a session where this worked. Copy-adapt for new domains.
