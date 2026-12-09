---
name: codex
description: Invoke Codex CLI for Terra/Luna work or read-only verification: preserve fresh-session default-provider parity, exact model IDs, bounded authority, candidate-only output, and parent gates.
license: MIT
author: Hermes Agent
version: 1.3.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/codex sha256:e9f67fa655439725; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Codex — compatibility shim

> **Codex route guidance is not guaranteed to be the best route for every task.** Use it when live capability, risk, role, independence, and owner direction justify Codex; otherwise select another approved route. Exact model names and route tables never override fresh probes or the task contract.

## When to Use

Use when the actual Codex CLI is selected for Terra/Luna implementation or Terra read-only verification. Load `agent-delegation` first, then `agent-delegation/references/cli/codex.md`; do not load the legacy generic shims for ordinary dispatch.

## Role boundary

- **Terra:** preferred independent read-only verifier for eligible candidate reviews and bounded typed work after live route proof.
- **Luna:** correctness-critical auth/RLS, billing, migrations, money paths, concurrency, and control-plane implementation.
- **Sol:** a valid independent read-only reviewer when the owner authorises it. Sol never implements, deploys, publishes, edits state, or authorises effects. Verify the exact Sol model id live before dispatch — `gpt-6.1-sol`, `gpt-6-sol` and `gpt-5.6-sol` are distinct ids that each need their own marker probe; a working `-sol` does not prove its siblings answer.

Never role-play a model through `delegate_task`, and never treat Codex exit status, transcript prose, or a route marker as acceptance. `evidence-gated-agent-orchestration` owns risk, pins, evidence, acceptance, and effect authority. `hermes-model-routing` owns routing and sensitivity. Credentials remain names/paths only.

## Fresh-session/default-provider parity — mandatory

When the owner reports that a new session works by running plain `codex`, reproduce that path before forcing any provider alias:

1. Verify the live client with `codex --version` and `codex exec --help`.
2. For interactive parity, launch exactly `codex` in a fresh shell/session and select the requested model through the normal CLI.
3. For non-interactive parity, use `codex exec` with **no** `-c model_provider=...` override first.
4. Read the startup banner and record the actual Codex version, model, provider, sandbox, and reasoning effort.
5. Do not diagnose provider balance, entitlement, or model availability until the current client version and default-provider route have been tested.
6. Add an explicit provider override only as a separately recorded fallback after the default route is tested or when the task contract explicitly requires it.

Treat provider, model, and client-version examples in this skill as historical. Re-probe the current Codex client and follow the active owner routing/exclusion policy before selecting a route; a remembered provider success is not authority for a new run.

## Pointing the client at a third-party provider (config.toml, not just flags)

Codex does not take a base URL on the command line. A non-OpenAI gateway needs a
`model_provider` block in `~/.codex/config.toml`, with the key in an env var so no
credential is written to disk:

```toml
model = "<exact-id-from-the-catalog>"
model_provider = "<alias>"
model_reasoning_effort = "high"

[model_providers.<alias>]
name = "<display name>"
base_url = "<gateway>/v1"          # Codex appends its own path; do NOT add /v1 twice
env_key = "<ENV_VAR_NAME>"        # export it for the child only, never on the CLI
wire_api = "responses"
```

Two traps that cost real time:

- **`wire_api = "chat"` is rejected outright by recent clients** with
  `Error loading config.toml: wire_api = "chat" is no longer supported`. Only `responses`
  is accepted. Many gateways expose `/v1/responses` even when `/v1/chat/completions` is
  what the rest of your stack uses — probe it before concluding the route cannot work:

```bash
curl -s -o /tmp/r.json -w '%{http_code}\n' -X POST <gateway>/v1/responses \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"<id>","input":"say OK"}'
```

- **`model` in config is a default, not a pin.** Pass `-m <exact-id>` on every invocation
  anyway, so the config cannot silently serve a different model than the one you proved.

Prove the route with a marker probe before spending a long run on it, and keep it read-only:

```bash
SEVENAPI_KEY="$KEY" codex exec -m <exact-id> -s read-only \
  --skip-git-repo-check --ephemeral -C /tmp -o /tmp/probe.txt \
  "Reply with exactly: ROUTE OK" 2>&1 | tail -5
cat /tmp/probe.txt      # the captured final message, not the log tail, is the evidence
```

`-p` / `--profile` and `-c key=value` overrides also work for one-off runs, but a config
block is the durable form when several dispatches must share one provider.

## `--ephemeral` makes a run unresumable — choose deliberately

`--ephemeral` persists **no rollout**, so `codex exec resume <session-id>` fails with
`thread/resume failed: no rollout found for thread id ...` and `resume --last` silently
picks an unrelated older session from `~/.codex/sessions/`. The session id still appears
in the run log, which makes it look resumable when it is not — do not trust its presence.

Decide before the first dispatch, because it cannot be undone afterwards:

- **Drop `--ephemeral`** for any review you expect to follow up on, deepen, or ask a
  second question about. The owner will ask "why didn't you ask the same model so it
doesn't reorient?" — and re-deriving a long analysis costs more than the disk the
  rollout would have used.
- **Keep `--ephemeral`** only for a genuinely one-shot probe or a throwaway marker check.

When a session is already lost, do not claim continuity you do not have. The honest
substitute is to **re-send the model its own prior verdict as settled context**, labelled
explicitly as already-agreed and not to be re-verified, and to ask only for the delta.
That recovers most of the token saving without pretending the thread survived. Verify
with `find ~/.codex/sessions -name '*.jsonl' -newermt '<run time>'` before concluding
anything either way.

## MCP tool approvals in `codex exec` (the gate that reads as a broken server)

A configured MCP server that enumerates its tools correctly can still fail every
call with `MCP tool call requires approval, but approval policy is never`.
Nothing is wrong with the server. `codex exec` pins `approval_policy=never`, so
any tool the approval layer would ask about is refused outright, and the model
then reports "tool unavailable" — which reads like a transport or config fault.

Fix it per server in `~/.codex/config.toml`. The key is **server-level**, not
under `[mcp_servers.X.tools]` (that table is `McpServerToolConfig`, a struct of
`approval_mode` / `output_token_limit` per tool name, and putting the mode there
fails config load with `invalid type: string "auto", expected struct
McpServerToolConfig`):

```toml
[mcp_servers.blockbench]
command = "node"
args = ["/path/to/dist/index.js"]
default_tools_approval_mode = "approve"   # auto | prompt | writes | approve
```

Choose the mode by what the server actually annotates:

- **`auto`** approves tools whose MCP annotations declare `readOnlyHint=true`.
  A server that declares no annotations (blockbench-mcp: 0 of 86) therefore
  still asks, and `exec` still refuses — `auto` changes nothing.
- **`writes`** behaves the same way here for the same reason.
- **`approve`** is the only value that admits unannotated tools in a
  non-interactive run. It approves *every* tool on that server, including
  destructive ones (`delete_element`, `execute_script`), so scope it to one
  server and say so in a comment above the key.
- Per-tool narrowing, when a server must stay mostly gated:
  `[mcp_servers.X.tools.read_thing]` + `approval_mode = "approve"`.

Verify with a real call and read the transport line, not the prose: a working
run prints `mcp: <server>/<tool> (completed)`, a gated one prints `(failed)`
next to the approval error. Watch the 
captured `-o` file too — the model's summary can contradict the tool line.

Useful companion keys: `enabled_tools` (allowlist), `disabled_tools` (denylist),
`tool_timeout_sec` (default 60s — raise it for slow renderers),
`startup_timeout_sec` (default 10s).

## Candidate-pinned read-only recipe

Use the current owner-authorized Codex provider/model, not a historical route example. For a bounded read-only review through the live configured default provider, first verify the exact banner and marker, then use the tested prompt-only contract:

```bash
codex exec \
  -m openai/gpt-5.6-terra \
  -c model_reasoning_effort=xhigh \
  -s read-only \
  --skip-git-repo-check \
  --ephemeral \
  -C /absolute/candidate \
  -o /absolute/verdict.json \
  - < /absolute/review-brief.md > /absolute/review.log 2>&1
```

The review brief must contain the complete JSON contract and exact candidate identity. Use `-o` as the tested parent-owned final-message capture. Do not add `--output-schema` to a substantive Routera request by default; prompt-contained JSON plus parent-side validation is the known-good path. If schema enforcement is required, prove it first with a bounded probe using the same client, model, provider, and API mode.

The successful header must be read from the current run and include the live client version, requested model, observed provider, read-only sandbox, and requested reasoning effort. Never copy a historical header as route evidence.

The version is evidence, not a permanent pin: re-check it on every new route investigation. A future CLI change requires fresh help/probe evidence before changing flags or diagnosing the provider.

## Sandbox flags, conflicting flags, and linked worktrees

Three launch defects cost a full round each because they fail before the model runs, and the
wrapper still looks like a dispatched job:

- **`-s/--sandbox` cannot be combined with `--approve-for-me`.** The client exits 2 with
  `the argument '--sandbox <SANDBOX_MODE>' cannot be used with '--approve-for-me'`. Pick one:
  `-s workspace-write` for an unattended run, or `--approve-for-me` (which implies
  workspace-write and routes approvals through review).
- **A one-shot launch can die in under a second and still return a session id.** Read the
  first lines of the captured log before reporting a run as underway; `error: the argument …`
  at the top is a launch defect, not a model failure, and re-running the same flags reproduces
  it.
- **A linked git worktree cannot commit inside `-s workspace-write`.** `git worktree add` puts
  the index at `<parent-repo>/.git/worktrees/<name>/index.lock`, which is *outside* the
  workspace root, so the sandbox denies the write with `Read-only file system` and the worker
  finishes with real edits but no commit. Handle it one of three ways: add the parent `.git`
  with `--add-dir <parent-repo>/.git`, grant `-s danger-full-access` for a trusted local
  candidate, or — preferred — **let the parent commit** and brief the worker to stop at the
  edits. Do not read "no commit SHA" as "no work": check `git status --short` in the parent
  before concluding anything.

**Set the reasoning effort explicitly and record what you asked for.** `codex exec` has no
`--reasoning-effort` flag; it is config (`-c model_reasoning_effort=<level>`) or the profile
default. When the owner later asks what effort a model ran at, the answer must come from what
this launch set — an unrecorded default cannot be reconstructed afterwards. Put the level in
the brief header next to the model id.

## Dispatching an implementing (not reviewing) run

The recipes above are read-only reviews. A write-shaped dispatch is different and the
defaults bite:

```bash
codex exec -m <exact-id> -c model_reasoning_effort=xhigh \
  -s workspace-write --skip-git-repo-check \
  -C /absolute/candidate-worktree \
  -o /absolute/worker-report.md \
  - < /absolute/brief.md > /absolute/run.log 2>&1
```

- **Run it in the background and keep working.** A substantive implementation takes tens of
  minutes. Use a tracked background job with completion notification and do other authorized
  work in the same session; do not sleep-poll the log.
- **Do not add `--ephemeral`** for anything you may follow up, extend, or ask about later.
- **Let the parent commit**, per the linked-worktree rule above. Brief the worker to leave
  edits in the working tree and report paths; `git status --short` in the parent is how you
  see the real work.
- **Give the worker exact symbols, not descriptions.** Name the `const`, enum, struct field,
  and file you want replaced, and the helper it must reuse. A brief that says "replace the
  hardcoded panel list" makes the worker re-derive the codebase and guess; one that names
  `PANELS` and `seal()`/`unseal()` makes it surgical.
- **Explicitly protect shared infrastructure from a clean rewrite.** When the thing being
  replaced is also used by a different surface (an admin plane, a fleet tool, the service's
  own path), say so and give the fallback: *if removing it would break that surface, keep it
  working and add the new path beside it; prefer leaving existing behaviour intact for
  non-tenant callers over a clean rewrite that breaks them.* A worker optimizing for
  tidiness will otherwise delete a dependency it cannot see the consumers of. Ask it to
  state the choice and the reason in its report.
- **Demand a positive control in any guard it writes** (an allowlist, a validator, an SSRF
  rule). Without one, "all tests pass" is compatible with a guard that refuses everything.
- **The final message must carry explicit `UNVERIFIED / RISKS`.** You are going to accept or
  reject this candidate, so the honest gap list is the most useful paragraph it produces.

## Model-ID and provider rules

- **Brief the OPERATING SCENARIO, not just the bug.** A read-only reviewer reasons only
  about the situation you hand it, so an under-scoped brief silently produces an
  under-scoped answer that reads completely authoritative. Before dispatching, state how
the system is actually used — how many users at once, whether they interact
simultaneously, whether one person's action overlaps another's, and which config values
  describe that reality. Then ask explicitly what the model's answer would change if that
scenario were different. A single-user bug report sent to a reviewer of a
  multi-user public service will get single-user fixes, and the reviewer cannot tell you
  that you described the wrong system.
- Preserve the exact model ID served by the owner-authorized provider; copy the exact ID from the live route and pass it explicitly.
- For an explicitly selected `g0i_codex` route, use the configured bare model ID such as `gpt-5.6-terra`; do not prepend `openai/` unless that provider's live probe proves the prefixed form.
- Provider aliases are client-local. Never infer that a Hermes alias exists in Codex; inspect the Codex banner and live help.
- A marker probe proves only minimal route reachability. It does not prove that a substantive review has enough context, quota, or durable-output capability.

## Safe execution and acceptance

- Keep candidate work bounded to the pinned root and allowed paths.
- Use `--sandbox read-only` for independent verification; never replace it with a bypass flag as a generic fix.
- Do not include credential values in prompts, commands, logs, output, or skill files.
- Use unique verdict and transcript paths per attempt. Validate the exact output file as JSON and check candidate identity, mutations, effects, and unavailable evidence parent-side.
- Reconcile the candidate/artifact hash before and after review. Candidate drift invalidates the verdict and requires a successor pin and fresh review.
- **Re-read the pinned code for every claim you intend to repeat.** A reviewer's
  file:line citations make its output look verified, and a confident wrong mechanism is
  the most expensive thing it can hand back. Measured failure modes: a claim that one
  actor's activity triggers a shared flush that cuts another's pause (the code filtered
  on each actor's own state); an overstated gap in a code path that already handled the
  case; and a stale constant quoted from a checkout that was not the pin. Check each
  load-bearing mechanism in the pinned source yourself, and report per-claim
  CONFIRMED/CORRECTED — including the corrections, which are often more useful to the
owner than the verdict itself.
- Codex produces candidates or verifier recommendations only. Hermes records acceptance; owner authority separately controls deployment, publication, messaging, credentials, billing, migration, restart, and production effects.

## Failure handling

- Empty/missing output, malformed JSON, timeout, reconnect loop, or candidate mismatch is `BLOCKED`, never acceptance.
- **A usage limit is a quota block, not a lane failure and not a weak model.** In `--json` mode it appears as an `error` event whose message says the usage limit was hit and usually names a resume time, followed by `turn.failed`; the wrapper may still return a success status with an empty output file body. Read the error text for the timestamp, record the lane as quota-blocked, and either wait past it or move the wave to a different provider id — do not retry the same route immediately, and do not rewrite the brief in response to it. Confirm the route id is even served (`omp models find <family>` lists the ids with their context and thinking levels) before concluding the account is out of quota. If the owner explicitly required this exact model for review, a different verifier route is a contract substitution: preserve the candidate, report the substitution, and obtain approval rather than silently accepting a weaker or different lane.
- **An empty final-output file is not a verdict, even when the wrapper exits zero.** Treat quota errors, `turn.failed`, missing output, or output containing only transport prose as `BLOCKED`; do not infer acceptance from process status.
- A provider error after a successful marker is not automatically a balance diagnosis. First compare client version, default-vs-explicit provider selection, model ID, output flags, schema enforcement, sandbox, and prompt size against the last known-good route.
- If `--output-schema` fails while prompt-only JSON succeeds, remove schema enforcement, retain the exact model/default route/read-only boundary, and validate JSON parent-side.
- If the default route fails, preserve the frozen candidate and run one separately recorded explicit-provider fallback only when the task contract permits it. Never silently change provider or model.

## Verification

Every Codex run must report the observed client version, provider, model, API mode when available, sandbox, workspace, candidate/pin, output path, parent gates, verifier result, unavailable evidence, mutations, and effects. A successful CLI process or model banner alone is never acceptance.
