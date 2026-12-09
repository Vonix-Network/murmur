# Worker Lane Playbook

> Extracted from SKILL.md 2026-07-25 to cut always-loaded cache-write cost.
> Load via skill_view(name='hermes-model-routing', file_path='references/worker-lane-playbook.md').

## Actual Codex invocations

Invoke the requested model, changing only the model suffix:

```bash
codex exec -m openai/gpt-5.6-terra -c model_provider=routera \
  --dangerously-bypass-approvals-and-sandbox -C /absolute/repo "$(< .workflow/task.md)"

codex exec -m openai/gpt-5.6-luna -c model_provider=routera \
  --dangerously-bypass-approvals-and-sandbox -C /absolute/repo "$(< .workflow/task.md)"

codex exec -m openai/gpt-5.6-sol -c model_provider=routera \
  --dangerously-bypass-approvals-and-sandbox -C /absolute/repo "$(< .workflow/read-only-verification.md)"
```

Observed 2026-07-23: use direct `codex exec`; the historical `/tmp/run-codex-routera.py` wrapper is absent. Add `--skip-git-repo-check` only for an explicitly pinned unversioned isolated candidate.

The commands above are the **default and preferred** Routera path for Terra, Luna, and Sol. Grok 4.5 planning/delegation uses `routera_openai`; G0I inventory does **not** authorize routine substitution. Sol prompts must explicitly deny file mutation, deploy, publish, destructive action, credential access, and billing activation. The host flag removes the Codex sandbox; it does not grant policy authority.

Use G0I Codex (Terra/Luna/Sol) **only** when Routera is unavailable **or** no good Routera model fits the task. Record the fallback and reason (`E-PROVIDER` / no-fit). Use only an environment-verified G0I Codex invocation; do not mutate provider config or assume the Routera wrapper supplies a G0I credential.

Never use:

- `sol chat`;
- the Hermes `sol` profile;
- `delegate_task` while labeling the child “Sol”;
- bare Routera IDs such as `gpt-5.6-sol`;
- invented flags such as `--reasoning-effort`;
- any G0I model for sensitive content.

`delegate_task` uses its configured Hermes delegation model only. A role name in a prompt does not select a provider/model.

Before describing the topology as active, audit live state rather than relying on this policy table: inspect `hermes profile list`, the active model/provider, any `delegation.model`/`delegation.provider` overrides, and provider/model availability. If native delegation has no explicit model/provider override, children inherit the parent route unless a per-call override is supplied. Report documented target topology and observed live topology separately; an elevated or legacy profile is not evidence that the default face/worker split is active.

## Kimi K3 specialist lane

When **Kimi K3** is configured and its data route is approved, treat it as a temporary **non-sensitive R1/R2 UI/frontend candidate worker**, not a replacement control plane:

- Best initial fit: design-to-code, dashboards, landing surfaces, responsive layouts, visual refinements, and browser-render → inspect → repair loops.
- It may be used as a competing candidate against GrokBuild or Opus on a pinned UI ticket. Parent selection must compare browser evidence, accessibility/semantic behavior, responsive containment, and maintainability—not an Elo claim or worker self-report.
- K3 is a temporary non-sensitive UI candidate lane only; it does not own risk classification, R3/R4 state, effect authority, or Sol-style independent acceptance. Under the current Grok-main topology, Grok plans/delegates and Luna remains the correctness builder.
- UI preference evidence is not full product-engineering evidence. A visually strong candidate must still clear keyboard/a11y, state/error handling, repository integration, deterministic build/type checks, and multi-viewport browser QA.
- Before dispatch, structurally confirm the exact configured provider/model identifier and run a non-sensitive no-tool route probe. Provider inventory/HTTP availability does not establish data-class approval.
- If the owner requests K3 but its approved route is unavailable, preserve the K3 ticket/contract and mark the lane `E-PROVIDER`; do not silently substitute another model and call its result “K3.” A separately approved live worker may continue on a disjoint lane.
- **Interrupted K3 recovery:** an upstream/provider error can arrive after K3 has already written partial or even gate-passing files. Treat its self-report as absent: stop any preview/dev processes it left behind, inspect the exact changed scope, rerun deterministic frontend gates as parent evidence, and keep the K3 candidate unaccepted until a valid packet and independent UI review exist. After repeated upstream failures, issue a successor pin and hand off only pinned artifacts, contracts, and observed visual defects to the primary SuperGrok worker; tell the owner this is a `plan_replacement`, not a K3 completion.
- Route K3 at a task boundary. Do not transplant a partial multi-turn agent history between model families; hand off pinned artifacts, explicit API contracts, and fresh evidence instead.

### Host path (verified 2026-08-02) — G0I OpenAI + Kimi Code CLI

**Live inventory / responsiveness on `g0i_openai` (`https://api.g0i.ai/v1`):**
- `kimi-k3` — listed and chat-responsive (direct + Hermes)
- Also listed: `kimi-k2.5`, `kimi-k2.6`, `kimi-k2.7`, `kimi-k2.7-code`, `moonshot-v1-*`
- `kimi-k2.7-code` was **503 unavailable** at probe time — prefer `kimi-k3` for Code work
- Hermes config `providers.g0i_openai.models` should include `kimi-k3` (and siblings) so the IDs are first-class; inventory alone is not enough if only `grok-4.5` is registered

**Hermes one-shot (non-sensitive):**
```bash
hermes chat --provider g0i_openai -m kimi-k3 -q '…' --max-turns 1 --quiet
```

**Kimi Code CLI (official Moonshot agent — preferred for repo coding):**
- Package: `@moonshot-ai/kimi-code` (global `kimi` binary). **Not** the third-party npm `kimi-code` Anthropic-proxy package.
- Config: `~/.kimi-code/config.toml` (mode 0600)
- Provider type for G0I chat-completions: `openai` with `base_url = https://api.g0i.ai/v1`
- Model alias shape: `g0i_openai/kimi-k3` (`default_model` pins this)
- Import path: `kimi provider add <registry-url> --api-key <g0i key>` where registry is models.dev-style `api.json` (`id`, `name`, `api`, `type` ∈ {`openai`,`openai_responses`,`anthropic`,`kimi`}, `models.{key}.id`)
- Dispatch:
```bash
cd /path/to/repo
kimi -p "$(cat .workflow/task.md)" -m g0i_openai/kimi-k3 --output-format text
kimi -c   # continue previous session for cwd
```
- Smoke before first real task: `kimi -p 'Reply with exactly: KIMI_CODE_K3_OK' -m g0i_openai/kimi-k3`
- **CLI gotcha:** cannot combine `-p/--prompt` with `-y/--yolo` or `--auto`. Print mode is non-agentic; long tool runs need `tmux` + `kimi --auto -m g0i_openai/kimi-k3` (or parent runs scripts). Mid-turn steer: queue text then `ctrl-s`.
- Session continue: `kimi -c` / `kimi -r <id>` works; stream-json may **not** expose cache/usage. G0I `cached_tokens` may stay 0 — do not block owner-approved bulk solely on missing cache hits when the route is otherwise healthy.
- **Stall rule:** if Kimi Code only explores and does not write artifacts after hard steers, parent completes the bounded generator/script path and labels authorship honestly (`plan_replacement` / parent completion) — not “K3 finished” when it did not.
- Still G0I-logged → **non-sensitive only**. Parent verifies diffs/builds; CLI self-report is not acceptance.
- Full setup notes: `references/kimi-k3-g0i-kimi-code-cli.md`

## UI/build lane economics

For **non-sensitive R1/R2 frontend work**, use this capability ladder after the usual preflight:

0. **UI / visual `design_brief` (advisory only)** — designated author is **`anthropic/claude-opus-5` via `routera_claude`** (owner lock 2026-07-25). Opus 5 ≈ Opus 4.8 sticker — **never** route the brief to Opus 4.8 “to save tokens.” Brief is always `advisory_only`; Oro still classifies the build path after. Author is disqualified from accepting/implementing that descendant lineage.
1. **GrokBuild / OAuth-backed `grok` CLI** — primary candidate lane for original large builds, broad non-sensitive repository implementation, and ordinary small UI/CSS changes. It produces a scoped candidate and deterministic/browser evidence; it does not accept its own work.
2. **Claude Sonnet 4.6 through Routera Claude** — default cheap Claude review/polish rung when a non-Grok judgment pass is needed and Routera has a fit model. Sensitive-eligible.
3. **Claude Sonnet 5 on G0I** — **exception only**: compact higher-judgment lane when Sonnet 5 quality is required **and** no good Routera model fits (Sonnet 5 is currently G0I-only inventory). Non-sensitive only; record the no-fit reason.
4. **Claude Opus 5 through Routera Claude** — preferred elevated UI remediation / hard visual hierarchy implementer when the face classifies a specialist build (and the same Opus 5 instance did **not** author the controlling brief for that lineage). Opus 4.8 remains fallback-chain / secondary implementer only when Opus 5 is unavailable or already lineage-disqualified — **not** the default UI brief author.
5. **Claude Opus 4.8 through Routera Claude** — secondary escalation only for persistent E-REPEAT failures after cheaper lanes, or when Opus 5 is unavailable/disqualified. Same-family acceptance still needs Sol or a named human.

For large Grok-built candidates or UI changes with a material quality floor, use a smarter independent reviewer appropriate to risk (Sonnet for non-sensitive R1/R2 visual/logic review; required separate gates for R3/R4). Review is evidence, not automatic acceptance. Never send protected content to the G0I lanes.

For a non-sensitive UI **design brief**, Hermes dispatches **`anthropic/claude-opus-5` through `routera_claude`** (`--max-turns 1`, no tools, capped packet). For a non-sensitive UI **implementation** candidate needing professional visual hierarchy, responsive layout, DOM structure repair, or high-fidelity browser QA after cheaper lanes miss the floor, prefer Opus 5 implementer when not brief-author-disqualified; otherwise Opus 4.8. Before dispatch, structurally confirm `routera_claude` uses `api_mode: anthropic_messages` and confirm the exact model is currently available; do not send protected content through an ineligible route. The worker receives a tightly scoped file/path contract, desktop and mobile viewport requirements, and must return only a candidate plus reproducible browser/test evidence.

Opus is still a candidate worker when implementing: it does not accept its own work, change deployment state, or become the owner-facing orchestrator. Hermes independently reopens the rendered artifact and verifies semantic placement, clipping, horizontal overflow, keyboard interaction, and console errors. For R3/R4 effects, retain the mandatory separate state/verifier/effect-authority gates.


The desired production topology is:

1. default profile planner/orchestrator: **Grok 4.5 via `routera_openai`** — non-sensitive planning/delegation only;
2. **Routera-only workers by default** for all non-face work unless no good Routera model fits the task (record reason);
3. elevated Claude continuity / fallback chain: `opus-5 → opus-4-8 → sonnet-4-6`, all `routera_claude`, no automatic G0I rung;
4. SuperGrok GrokBuild = optional non-sensitive candidate worker only when explicitly selected; no silent fallback;
5. Routera Sonnet 4.6 = default Claude mid-rung + R3 data-class pin; G0I Sonnet 5 = no-fit inventory exception only (non-sensitive);
6. Routera Terra/Luna implementation + Routera Sol independent verifier; G0I Codex only as recorded last-resort;
7. evidence skill for acceptance and effect separation.

Do not edit provider/model blocks as a side effect of loading this skill. A human-approved config change must preserve existing providers and use exact discovered IDs. `patch`/`write_file` refuse to touch `~/.hermes/config.yaml`; `hermes config set` stores complex values as **raw strings** (it does not parse JSON), so a list-valued key such as `fallback_providers` must be written as real YAML — take a mode-0600 backup, edit the file directly, then verify with `hermes fallback list` plus a `yaml.safe_load` type check.
