# Kimi K3 on G0I + Kimi Code CLI

Verified host path **2026-08-02**. Non-sensitive only (G0I logs requests).

## Probe before claiming available

```bash
# Inventory (structural; do not print keys)
# GET https://api.g0i.ai/v1/models with g0i_openai bearer

# Direct chat
# POST /chat/completions model=kimi-k3 max_tokens small → expect text

# Hermes
hermes chat --provider g0i_openai -m kimi-k3 -q 'Reply with exactly: HERMES_K3_OK' --max-turns 1 --quiet
```

Observed IDs on G0I OpenAI inventory: `kimi-k3`, `kimi-k2.5`, `kimi-k2.6`, `kimi-k2.7`, `kimi-k2.7-code`, `moonshot-v1-8k/32k/128k`.  
`kimi-k2.7-code` returned HTTP 503 unavailable during the same probe window — do not hard-require it.

Register IDs under `providers.g0i_openai.models` in Hermes config if missing (backup mode-0600 first). Listing on `/models` alone does not make Hermes accept `-m kimi-k3`.

## Kimi K3.1 Pro on G0I — verified 2026-12-06

G0I serves `kimi-k3.1-pro` in addition to `kimi-k3` (enumerate
`https://api.g0i.ai/v1/models` with the `g0i_openai` bearer to get exact ids).

`omp` has no Kimi route (`omp models find kimi` → no match), so use the official
`kimi` CLI. Install and wire it:

```bash
npm install -g @moonshot-ai/kimi-code   # binary: kimi (v2.9.0 verified)
# registry api.json served on loopback, then:
KIMI_REGISTRY_API_KEY="$G0I_KEY" kimi provider add "http://127.0.0.1:<port>/g0i-api.json"
kimi -p 'Reply with exactly: KIMI_K31_OK' -m g0i_openai/kimi-k3.1-pro --output-format text
```

Registry entry: provider `g0i_openai`, `type: "openai"`, `api: https://api.g0i.ai/v1`,
model id `kimi-k3.1-pro`, `tool_call: true`, `reasoning: true`,
`limit: {context: 1000000, output: 65536}`.

**Repo editing needs the interactive TUI, not `-p`:** `kimi -p` is print mode and
rejects tool auto-approval. Run `kimi --auto -m g0i_openai/kimi-k3.1-pro` in a PTY
background process, then `process_manage submit` the task prompt. The TUI shows a
"Trust this project?" gate on first run — submit again after it clears.

**`--auto` (Never Ask) is required** for unattended repo work: it auto-approves
tool calls so the worker can edit, test, and commit without an interactive prompt.

**`/init` AGENTS.md tip is noise, not progress** — "Working for N m" with a rotating
spinner can mean the model is still only exploring. Check `git status` in the repo to
confirm real edits landed; treat no-diff-plus-spinner as a stall and steer once.

Do not fall back to `openai-codex/gpt-5.6-luna` when a Kimi route is requested — a
fallback that silently changes family is not the requested route.

## Official Kimi Code (not the proxy package)

| Item | Value |
|---|---|
| Package | `@moonshot-ai/kimi-code` |
| Binary | `kimi` (e.g. `/usr/local/bin/kimi`) |
| Config | `~/.kimi-code/config.toml` (0600) |
| Avoid | npm package name `kimi-code` (third-party Anthropic proxy) |

```bash
npm install -g @moonshot-ai/kimi-code
kimi --version
kimi doctor
```

## Wire G0I as OpenAI-compatible provider

`kimi provider add` expects a models.dev-style **api.json** registry URL + API key (`--api-key` or `KIMI_REGISTRY_API_KEY`).

Allowed registry `type` values: `anthropic` | `openai` | `openai_responses` | `kimi`.

Minimal registry entry for G0I chat-completions:

```json
{
  "g0i_openai": {
    "id": "g0i_openai",
    "name": "G0I OpenAI",
    "api": "https://api.g0i.ai/v1",
    "type": "openai",
    "models": {
      "kimi-k3": {
        "id": "kimi-k3",
        "name": "Kimi K3",
        "tool_call": true,
        "reasoning": true,
        "limit": { "context": 1000000, "output": 65536 }
      }
    }
  }
}
```

Serve the file on loopback (or any fetchable URL), then:

```bash
kimi provider add "http://127.0.0.1:<port>/g0i-api.json" --api-key "$G0I_KEY"
# set default without printing secrets:
# default_model = "g0i_openai/kimi-k3" at top of ~/.kimi-code/config.toml
kimi provider list
kimi -p 'Reply with exactly: KIMI_CODE_K3_OK' -m g0i_openai/kimi-k3 --output-format text
```

## Dispatch patterns

```bash
# one-shot coding agent
cd /repo && kimi -p "$(cat .workflow/task.md)" -m g0i_openai/kimi-k3 --output-format text

# continue / resume
kimi -c
kimi -r session_<uuid>

# Hermes face still owns acceptance
hermes chat --provider g0i_openai -m kimi-k3 -q '…' --max-turns 1 --quiet
```

## Print mode vs agentic tools

- `kimi -p '…' -y` / yolo **rejected** with print mode — cannot auto-approve tools on `-p`.
- For repo coding with tools: interactive/`--auto` (e.g. tmux) or a non-print path that allows tool use.
- Parent still owns acceptance; stream-json may not expose cache/usage fields.

## Bounded review dispatch and stall handling

For a read-only repository review, prefer a bounded prompt that names the exact allowlisted files and requires a short structured verdict. Probe the CLI first with a tiny no-tool prompt. Then use either `kimi -p ... -m g0i_openai/kimi-k3` for a short non-tool response, or an interactive PTY `kimi --auto -m ...` when file tools are required; never combine `--auto` with `-p` because the CLI rejects that combination.

A process that starts, emits repository exploration, or shows a thinking spinner is not a review verdict. Set a wall-clock/turn budget, stop after repeated no-progress intervals, and classify the result as `blocked` unless the exact required final schema is emitted. Partial tool output and self-reported inspection do not clear an independent-review gate. Do not repeatedly widen the prompt or let the CLI roam the entire dirty repository; narrow the scope or have the parent record the provider blocker. Keep Kimi Code candidate-only/read-only and do not convert a timeout into acceptance.

## Stall rule (bulk generation)

If Kimi Code/K3 only explores catalogs and does not write the generator after 1–2 hard steers, **parent implements/runs the work** and reports authorship honestly. Do not block delivery on a stalled explorer or relabel parent output as "K3 hand work."

## Boundaries

- Non-sensitive R1/R2 candidate only
- Not face, not R3/R4 classifier, not Sol, not effect authority
- Parent re-runs gates; do not label substitute workers as "K3"
- Route at task boundaries; do not transplant multi-turn history across model families
- G0I K3 cache hits were **not proven** in probes (`cached_tokens: 0`); do not gate bulk work on cache evidence unless re-measured
