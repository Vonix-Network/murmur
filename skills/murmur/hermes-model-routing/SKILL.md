---
name: hermes-model-routing
description: Use when choosing Hermes model/provider routes. Preserve risk, data class, role, and verifier independence.
license: MIT
author: Oro / Vonix
version: 2.1.1
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/hermes-model-routing sha256:51e8c1b4113140f1; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes model routing — compact router

## Hard rule: match model family to provider api_mode

A model served over a foreign API mode still answers — and silently loses prompt caching,
burning quota on re-billed context. Sonnet dispatched to `g0i_codex` instead of `g0i_claude`
cost hours of quota with no visible failure.

| Model family | Provider | api_mode |
|---|---|---|
| Claude (sonnet/opus/haiku) | `g0i_claude` | `anthropic_messages` |
| GPT / Codex (gpt-6.x, gpt-5.x) | `g0i_codex` | `codex_responses` |
| Gemini / GLM / Qwen / DeepSeek / Grok | `g0i_gemini` or `g0i_openai` | `chat_completions` |

**A provider's `default_model` can belong to a different family from the provider's name.** `deploy_openai` defaults to `zai-org/glm-5.3-flash` (chat_completions) and `g0i_openai` defaults to `grok-4.5`; neither serves GPT. Read `default_model` and `api_mode` together before assuming a provider name describes the family inside it, and never infer the family from the provider key.

**Separate quota exhaustion from capability failure by reading the response headers.** A `429` on a healthy route returns `retry-after` and `x-ratelimit-*`; read them before concluding anything about the model or the product:

```bash
curl -s -D /tmp/h.txt -o /tmp/b.json -X POST "$BASE/v1/messages" \
  -H "x-api-key: $KEY" -H "anthropic-version: 2023-06-01" -H 'content-type: application/json' \
  -d '{"model":"<model>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}'
grep -iE '^HTTP|retry-after|x-ratelimit' /tmp/h.txt
```

The body usually names the exact cap and reset window (`used_tokens`, `cap_tokens`,
`window_seconds`). Report that as a quota blocker with the reset time — never as "the model
is bad" or "the CLI is broken". A worker that hangs with zero output on an exhausted route is
the same condition presenting differently: probe the route before diagnosing the worker.

**A `chat_completions`-only provider cannot back Claude Code, whatever the model family.** Claude Code speaks `anthropic_messages` and unconditionally appends `/v1/messages`, so pointing `ANTHROPIC_BASE_URL` at a provider that serves only `/chat/completions` yields `404` on every call while the same key returns `200` from `curl` against `/chat/completions`. Probe both shapes before wiring a CLI:

```bash
curl -s -o /dev/null -w 'messages=%{http_code}\n' -X POST "$BASE/v1/messages" -H "x-api-key: $KEY" -H 'anthropic-version: 2023-06-01' -H 'content-type: application/json' -d '{}'
curl -s -o /dev/null -w 'chat=%{http_code}\n'     -X POST "$BASE/v1/chat/completions" -H "Authorization: Bearer $KEY" -H 'content-type: application/json' -d '{}'
```

When only `chat_completions` answers, the working lane is a Hermes CLI wrapper rather than a native coding harness. Do not report the resulting failure as a broken CLI; it is a protocol mismatch, and no flag fixes it.

**Preflight every dispatch; refuse on mismatch:**

```bash
python3 <this skill dir>/scripts/route-check.py <provider> <model> [config.yaml]
# ROUTE_OK | ROUTE_MISMATCH (exit 1 = refuse) | UNKNOWN (exit 2 = refuse)
```

**`ROUTE_OK` proves api_mode compatibility only — never that the provider serves or entitles that model id.** The check compares the model's family against `providers.<name>.api_mode`; a correctly-shaped model name on the correct provider still returns `HTTP 403 Forbidden` when the id or the account entitlement is wrong, and `ROUTE_OK` will have passed. Treat the preflight as a necessary condition and follow it with one real completion:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE/chat/completions" \
  -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
  -d '{"model":"<exact id>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}'
```

When a Hermes one-shot smoke answers with a generic non-answer ("Your request was not processed") instead of the marker, do not read it as a soft refusal: the wrapper swallowed a transport error. Drop to the raw `curl` above to get the status code, then fix the dispatch argument.

**A family match does not prove the model id exists on that provider, and catalog presence does not prove entitlement.** The same model is namespaced differently per provider — `zai-org/glm-5.3-flash` on one and bare `glm-5.3-flash` on another; bare `deepseek-v4.1-flash` on one and `deepseek-ai/deepseek-v4.1-flash-1017` on another. Carrying a sibling provider's prefix across yields `403` (rejected id) or `400 Invalid Model Name`, and the worker dies in seconds with an empty log. Enumerate the provider's own catalog and copy the exact string:

```bash
curl -s -H "Authorization: Bearer $KEY" "$BASE/models" \
  | python3 -c 'import json,sys;print("\n".join(m["id"] for m in json.load(sys.stdin)["data"]))'
```

Do not stop at the listing: a catalog can contain models the account cannot call (an entry present but returning `403` on a real request). Only a completion proves the route is usable, so probe the exact id you intend to dispatch rather than the one whose name you recognise.

**Price a model across the market by querying catalogs, not by reading comparison sites.** `https://models.dev/api.json` is one keyless JSON carrying per-token cost for every provider it tracks — filter it first, then confirm the shortlist against each host's own `/v1/models`. Recompute every $/1M from the per-token field instead of trusting a displayed headline; convert non-USD platforms through a live FX rate; call a rate *verified* only when that host's own inventory returned it, and label every marketplace advertisement (resale hosts you cannot inspect) as unverified. Aggregators and "cheapest host" calculators also under-report: they list only providers they route to, so a single-endpoint aggregator answer can sit beside eleven real hosts found elsewhere. A catalog price is never a payable rate — an id listed at a tenth of list and answering `403 plan_required` is an expired entitlement, not a discount, and a `401` on `/models` is a missing key rather than a missing route. Normalize before naming a winner: price a realistic workload with the input split by cache-hit share and output counted at its reasoning-inflated size, because on an always-reasoning model output dominates and a host discounting only input is not meaningfully cheaper.

**Catalog absence does not prove unavailability, and each API shape has its own catalog.** A model that answers `200` on its exact endpoint can be missing from that provider's `/models` output entirely, and a provider serving both `anthropic_messages` and `chat_completions` may list the model on only one of the two shapes. Enumerate and probe both shapes before reporting a model as unavailable; report "probed `200` on `<shape>` but unlisted" rather than "not available", and carry the missing price as an explicit cost blocker instead of guessing it.

**Every fallback link is its own route — probe each link, not just the primary.** A fallback spec that omits `base_url` and the credential env-var name inherits the PRIMARY provider's base URL and key, so a bare-id second fallback sends a foreign model id to the primary vendor's endpoint and returns `400 Model must be one of: …` on every call while the config reads complete. A chain can be written with three entries and be structurally two. Read the resolved chain the service logs at startup (one `model@base_url` per link) and probe each link against its own base and key; a link that cannot serve is removed or re-pointed, and either way its failure is reported rather than counted as resilience.

**Promoting a fallback link to primary re-verifies what a fallback never exercised.** A link that only ever ran on failures was never measured under a full production request, so three things go stale the moment it becomes primary: its reasoning-effort VOCABULARY (one host accepts `xhigh|medium|low` and rejects `high` with a 400 on every turn), its message-layout restriction, and — the one that is easy to miss — the **credential pool**, which is a list SEPARATE from the link spec. A pool still naming the previous provider's env vars probes those keys against the new host, retires them all as invalid, and leaves no turn reaching a model while the config still reads complete. Before switching: drive one real tool-calling request on the candidate link, then update the pool list, base URL and effort value together, and read the resolved chain back from the startup log. See `references/per-link-wire-profiles.md` for the promotion checklist.

**A per-request timeout must be strictly shorter than the turn deadline, or the chain is structurally one link.** When the request timeout equals the deadline, one stalled connection consumes the entire turn and the next link receives `budget exhausted` without being tried — presenting as `reason=provider:budget`, 0 rounds, full deadline elapsed. Budget each request at at most half the deadline so a slow primary still leaves a fallback a complete attempt. This is a config invariant, not a tuning preference; assert it in a test so a future edit cannot silently re-collapse the chain.

**`enable_thinking: false` is only honoured in the shape the serving provider implements.** Some `chat_completions` routes ignore a top-level `enable_thinking` and require the nested form (`chat_template_kwargs: {"enable_thinking": false}`); the request still succeeds and the reasoning simply returns, billed as output. Never conclude thinking is off because the flag was sent — compare `completion_tokens_details.reasoning_tokens` against completion tokens on a real call, and treat a large reasoning share as a wire-shape defect in the caller, not a model property. When one config must cover routes that read different shapes, sending BOTH forms is the pragmatic answer — but only after measuring it on every route in the chain, because a route that rejects unknown parameters converts the extra field into a 400.

**Merge into a shared nested block; never assign it.** `chat_template_kwargs` carries independent keys, so assigning it to set `reasoning_effort` silently DROPS a previously-set `enable_thinking: false` and re-enables reasoning on exactly the route that needed it off. Build the object once and insert into it, then pin both keys with a test — the failure is invisible in the request log and only shows up as output tokens.

**A per-route wire quirk belongs to the LINK, not to global agent config.** Message layout is the recurring second case: some hosts reject a `system` role after history (`400 System message must be at the beginning.`) while others accept it, and a pipeline may deliberately place grounding or directive notes immediately before the user turn because that adjacency measurably improves tool use. Shape the payload at the transport boundary, resolve the quirk per chain link from a named profile, keep the default byte-identical to prior behaviour, and SKIP a link that names an unknown profile rather than silently defaulting it. See `references/per-link-wire-profiles.md` for the config shape, the fold algorithm, the merge-not-assign trap, and the wiring test that proves `complete()` applies it.

**A tiny `max_tokens` probe proves nothing on a reasoning model — the probe budget itself gets consumed by reasoning.** On `zai-org/glm-5.3-flash` (chat_completions), an 8–16 token probe returned `message.content: None` with `finish_reason: length` on a perfectly healthy route: 143 of 147 completion tokens were `reasoning_tokens`. Probe reasoning models with `max_tokens >= 256` and accept the marker only when `finish_reason` is `stop` and content is non-empty; `length` + empty content on a small budget is 'budget eaten by reasoning', so re-probe larger — never read it as a broken model or route. Parse `choices[0].message.content` defensively: chat_completions providers can return vLLM-style bodies (`prompt_text`, `kv_transfer_params`) and report reasoning usage only under `usage.completion_tokens_details.reasoning_tokens`.

**A route change applies to new dispatches; a live worker cannot be migrated or compressed.** When the owner asks to switch a running lane to another model — or to compress it and switch — there is no supported path that transfers an in-flight context to a different route: the worker holds its own context inside its own execution, so "compress and continue on X" is not an operation. Either let the lane finish and route the *next* dispatch to the new model, or stop it and re-dispatch from its preserved brief and tree, accepting that its accumulated context is lost. Say which one you are doing instead of implying a live migration; compression is a parent-conversation concern and does not reach into a child.

Treat a short-lived worker with a near-empty log as a bad dispatch argument, not a worker
failure: read its log before re-dispatching the same pair, because the second attempt with the
same arguments fails identically.

**Read `max_concurrent_children` before blaming a concurrency cap.** Workers dying en masse
looks like a parallelism limit but is usually per-dispatch faults (invalid model id,
exhausted balance, hung transport). Raising the configured cap does not create capacity on a
route that refuses requests; verify the cap, then fix the dispatches.

**An explicit, current owner instruction naming a reviewer route overrides the standing
role prohibitions in this skill.** "Use model X as reviewer" is a route selection; record it
as owner-directed rather than silently keeping the historical default. The prohibition still
applies to any route the owner has *not* named for the current task.

**An owner-named model means that model's own CLI, not the delegation default.** When the owner says "use Grok" (or names any other harness-backed model), `delegate_task` is the wrong tool even though it accepts a model argument: it runs the default delegation backend, and its per-child model pins are cosmetic — a child dispatched that way reports the configured model, not the named one. Launch the named harness directly (`grok --prompt-file … --cwd … --reasoning-effort …`, one process per unit of work), and prove the choice from the process command line or the transcript rather than from the fact that you passed a name somewhere. Confirm the effort flag actually took (`tr '\0' ' ' < /proc/<pid>/cmdline | grep -o 'reasoning-effort [a-z]*'`) — a silently-ignored flag produces a cheap run that still looks complete.

**Delegation config is not directly writable by the agent — use `hermes config set`, then read back.**
A direct edit to the profile's `config.yaml` is refused ("Refusing to write to Hermes config file …
Agent cannot modify security-sensitive configuration"), so the patch tool is the wrong tool even for a
one-key route change. Use the CLI, which also validates the key path:

```bash
hermes config set delegation.model glm-5.3-flash
hermes config set delegation.provider g0i_openai
sed -n '/^delegation:/,/^[a-z]/p' ~/.hermes/profiles/<profile>/config.yaml   # read back
```

`hermes config get delegation` prints the merged defaults and can omit or reorder the keys you just
set, so confirm the change from the YAML block itself, not from the get output.

**When the owner says to set the delegation model, set both keys, then prove the binding before dispatching anything.** Set `delegation.provider` and `delegation.model` together with `hermes config set`, then read the `delegation:` block back from `config.yaml` and confirm the `model:` and `provider:` lines match the owner's directive exactly. Native delegation inherits that profile-level binding for every child: telling a child "you are model X" in its goal text changes nothing. Dispatching before the readback re-runs the whole wave on the old route, and a same-session switch of provider afterwards cannot migrate workers already in flight — stop them or let them finish and dispatch the next wave on the new binding. When benchmarking one model across all lanes, record the set-and-readback as the route evidence for that wave; a bare dispatch receipt is not proof the new binding was live.

**Confirm the model id exists on the NEW provider before switching a live lane to it.** Owner says
"switch to <vendor> <model>": the bare id may only exist on the sibling provider (`zai-org/glm-5.3-flash`
vs `glm-5.3-flash`). Enumerate the target provider's `/models` and copy its exact string first; then set
both keys together. Switching `provider` without the id that provider serves yields a worker batch that
dies in seconds with an empty log — the classic bad-dispatch-argument failure, not a bad model.


Use before selecting or changing the owner-facing model, worker, classifier, reviewer, verifier, fallback, or provider route. Route recommendations are heuristics, not authority; live capability, task fit, risk/data class, verifier independence, latency/cost, quota, and owner direction decide.

## Owner route preflight

1. Resolve the current owner selection and provider exclusions before any model call, including classification, advisory, catalog and health probes. A configured account or a historical recipe is not permission to call it.
2. **Routera is not authorized for this owner. Do not use or probe it.** Existing Routera configuration and recipes are historical information, not an active route or a prerequisite the owner must repair.
3. Default delegation and independent review to **`g0i_openai` / `deepseek-v4.1-flash`, requesting MAX reasoning**, unless the owner selects another route for the task. Check the required capability, data ceiling and independence for each role; sharing a default does not let the implementing model family verify its own R3/R4 candidate or authorize sensitive ingress.
4. Record the exact requested and returned provider/model separately. Report a submitted reasoning setting as requested unless the transport supplies evidence that it was enforced; reasoning-token usage alone does not establish the selected effort level. Reconcile a generic internal `provider: custom` label against the exact session's sanitized `billing_base_url`, model and launch arguments before declaring a route mismatch: Hermes can use that label for a correctly selected named custom provider. Query only the needed metadata fields, never credential-bearing config or transcript payloads. Give the reviewer parent-established provenance and distinguish requested effort from observed enforcement; an in-model inability to inspect its reasoning setting is not itself evidence that dispatch used the wrong setting. Retain genuine endpoint/model mismatches as blockers.
5. If a required role has no authorized route, report that specific unmet contract. Do not turn an assistant-selected, prohibited provider's failure into an owner dependency or weaken verification to get past it.

## Non-negotiable rules
- Retain the current owner-selected coordinator/model/provider. Historical Luna, Grok or Terra role labels do not authorize switching the active session.
- Use authenticated Grok Build or another specialist CLI only when the current task's route contract selects it and fresh proof meets the capability/data boundary. A historical preferred-worker recipe does not override the owner's delegation default. Candidate workers never provide acceptance or independent verification of their own lineage; do not turn a direct-CLI failure into an unapproved provider fallback.
- Protected/sensitive data must use an approved classified route; if the route is unavailable, stop with `E-SENSITIVE-ROUTE`.
- Sonnet-class routing classifies protected or sensitive risk/data through an authorized provider; if no permitted classifier satisfies the contract, stop protected work rather than selecting a forbidden provider. For explicitly source-only, non-sensitive R3 work, a named human owner may serve as state owner when directly selecting the scope and route; retain the sanitized boundary and full parent gates. Resolve candidate and independent-review routes from the current owner selection and typed contract, not historical Terra/Grok/Luna labels. A named human or explicitly owner-named route covers locked, high-impact or contested contracts when required. SOL is questions/diagnostics-only by default and may be selected as a reviewer only on an explicit current owner instruction naming it.
- **Verifier requirement is owner-controlled and can flip.** The default is parent deterministic gates on the exact pinned candidate, then accept; dispatch a verifier when the owner asks for one. A bare "reviews are available again" is an invitation to *offer* a review, not an instruction to re-add one to every candidate. Never treat a missing reviewer as a blocker either — the work advances on its gates and the review is reported separately.
- Apply the owner route preflight to candidate, code, plan, artifact and deployment-readiness reviews. Do not select Terra from an older recipe without a current explicit owner selection. SOL is questions/diagnostics-only **by default**; an explicit current owner instruction naming it as reviewer makes it a valid read-only verifier lane, and when that happens use it rather than reporting the review as unavailable. A route probe proves capability only; it is not a candidate verdict.

## Risk route summary

| Risk | Minimum posture |
|---|---|
| R0–R2 | Coordinator confirms scope; use direct tools for mechanical work or the current authorized candidate route after task-fit/probe checks; retain deterministic read-back. |
| R3 | Approved Sonnet classification/state owner for protected work; a named human state owner may cover explicitly source-only, non-sensitive work under the applicable contract; bounded authorized candidate work and fresh parent gates. An independent verifier is optional and only when the owner requests one. |
| R4 | Bounded pinned plan; approved candidate lane; deterministic parent gates, then the owner's separate effect authority. An independent verifier is optional and only when the owner requests one; SOL becomes a valid read-only verifier on an explicit owner instruction naming it. |

Unknown, ambiguous, conflicting, unverifiable, security-sensitive, production, financial, or materially consequential risk is at least R3.

## Workflow

1. Apply the owner route preflight first, then observe the authorized client, provider, model ID, API mode, data class, risk and authority. Check every auxiliary client, not only delegation settings: direct SDK helpers can bypass the configured worker route. Prefer redacted metadata and bounded probes; never load API keys or credential-bearing config into the session transcript.
2. Choose the smallest authorized mechanism: direct tools for mechanical work, the current selected candidate route for eligible implementation, the current coordinator for integration, and a separate contract-satisfying verifier for acceptance. Do not resurrect older Grok/Terra/Luna defaults from a specialist reference.
3. Run a bounded non-sensitive task-shaped probe on the authorized route before long work. For a review lane, require the expected model and a correct finding on a small synthetic defect, not only a marker. A catalog entry, config value, PID or clean transport exit is not usable-inference proof; even a successful probe is not substantive-review completion.
4. Record exact route identity, scope, lineage, fallback, and output path. Revalidate on continuation or material candidate change.
5. Load the on-demand branch reference only for exact CLI/provider/cache/fallback syntax.

## Hard stop codes

`E-RISK-AMBIG`, `E-SENSITIVE-ROUTE`, `E-PROVIDER`, `E-EVIDENCE`, `E-CONFLICT`, `E-AUTHORITY`, and `E-SOL-PREFLIGHT` are stop/escalation states, not permission to substitute silently.

## On-demand references

| Need | Load |
|---|---|
| Current route probes, fallback boundaries, and verifier preflight | `skill_view(name='hermes-model-routing', file_path='references/substantive-route-probe-gates.md')` |
| Per-link wire dialects: thinking-flag shapes, message-layout restrictions, fold algorithm, merge-not-assign | `skill_view(name='hermes-model-routing', file_path='references/per-link-wire-profiles.md')` |
| Cross-provider price sweep for one model; catalog endpoints that answer keyless; workload normalization; unverified-reseller labeling | `skill_view(name='hermes-model-routing', file_path='references/provider-availability-audit.md')` |
| Installing a family-specific CLI and wiring it to Anthropic- vs Responses-shaped bases (native-binary install, base-URL shape, two-route launcher) | `skill_view(name='hermes-model-routing', file_path='references/family-cli-dual-provider-wrapper.md')` |
| Independent review and compact packet recovery | Use `candidate-pinned-cli-review` with the current owner-selected route; historical Terra-specific recipes are inactive unless explicitly reopened. |
| SOL as a read-only candidate reviewer (non-Routera, proven lane) | `skill_view(name='hermes-model-routing', file_path='references/sol-g0i-codex-review-lane.md')` — launcher, verified model ids, adversarial brief shape, verdict reconciliation. |
| SOL question/diagnostic route only | `skill_view(name='hermes-model-routing', file_path='references/sol-codex-routera-probe.md')` — questions/diagnostics only; never use it as a candidate verifier. |

Load only the branch required by the live route; do not preload provider runbooks for unrelated tasks.

## Historical Codex/SOL Routera procedures — inactive

Routera procedures are retained for historical interpretation only. Do not execute them under this owner's provider exclusion. They describe questions/diagnostics, not a review fallback. They are not an independent-review, acceptance, verification, plan-review, or arbitration route. Preserve the last known-good question invocation until a fixed-marker probe disproves it.
- Run the fixed-marker probe with the exact intended flag set before a long advisory. Confirm the marker, exit status, and transcript model/provider identity; a command that merely starts or returns exit 0 is not enough.
- If the fixed marker succeeds but a substantive request returns `402`, classify that as an account/budget/entitlement problem for the substantive call unless a separate probe proves a flag failure. Do not silently reroute, simplify flags, or claim SOL was unavailable.
- Do not mix provider-account diagnosis with verifier acceptance: a route probe proves transport identity only; the exact candidate still needs a fresh read-only review after every material change.

## Historical Claude Code + Routera provider boundary — inactive

Do not invoke this branch under the owner's Routera exclusion. These endpoint details do not grant route authority.

- For Claude Code routed through Routera, set `ANTHROPIC_BASE_URL` to the origin `https://api.routera.one`; do not append `/messages` or `/v1/messages`. Claude Code owns the `/v1/messages` request path. A base ending in `/messages` can produce a doubled path and gateway failure.
- Preserve the exact model alias `anthropic/claude-opus-5` in the default settings/env route; do not infer Claude Code success from a direct `/messages` API experiment.
- Prefer `apiKeyHelper` in `~/.claude/settings.json` so a mode-700 helper reads the rotated credential from a separate mode-600 protected store at invocation time. Never place the token in shell startup, settings JSON, prompts, transcripts, or reports.
- Prove the route in two stages: a local mock capture must show Claude Code emits `/v1/messages`, then a real fixed-marker probe must succeed with manually supplied provider variables unset. Exit code 0 without a verified marker is transport evidence only.
- If a credential enters an unapproved location, stop the route, rotate/revoke it, remove plaintext assignments without preserving a plaintext backup, and only resume after a secret-safe boundary read-back.

Load `references/claude-code-routera-default-setup.md` for the tested setup and probe recipe.

## Verification

A route decision must report observed client/provider/model/API mode, risk/data class, role, route proof, fallback contract, verifier independence, owner authority, and exact blockers. Configuration or model names alone never prove a healthy route.
