# Nyx model route and gate integrity

Use when asked which model Nyx should run, when changing `agent.model` / `fallback_models` / `provider.allowed_model_ids`, or when a quality score looks suspicious. The benchmarking *method* (gate order, reject signatures, isolated bench wiring) lives in `model-fit-preflight` → `references/nyx-hermes-model-benchmarking.md`; this file is the Nyx-specific surface.

## Two validators read the same config, and they disagree

The Rust binary gated by `ExecStartPre` (`nyx-rs check`) and the Python eval/review lane (`nyx/config.py`) validate `provider.allowed_model_ids` differently: the Python loader enforces a maximum entry count, the Rust check does not.

Consequence, measured: `nyx-rs check` reports **READY, 11/11, exit 0** while `nyx-eval.service` dies at config load with `ConfigError: provider.allowed_model_ids has N entries (max 3)`. The service runs healthy; the quality gate is silently dead.

- **Never quote a quality score without checking the gate that produced it.** Read the eval history file's last rows and the runner log's mtime. An **empty `score` with a non-zero `exit`** is a config-load failure, not a run — the green rows above it are older and still read as current health.
- **Do not shrink the allowlist to satisfy the stricter validator as a reflex.** The cap is a deliberate safety boundary ("widening it is a deliberate visible act"). Report the disagreement, name which lane is broken, and present the options to the owner.
- When both lanes must agree, the fix belongs in the validator or in the entry that is actually invalid — not in whichever number makes the error go away.

## The fallback chain is verified from the startup log, not from the YAML

Each `fallback_models` entry is `model|api_mode|base_url|key_env`, and **fields 2–4 are optional**. An entry that ships only a bare model id inherits the PRIMARY provider's `base_url` and key, so a foreign model id is sent to the primary vendor and fails on every call.

Verify like this:

1. Read the chain line the service logs at startup — `worker ready model=<primary> chain=["m@base", "m@base", ...]`. That is the resolved chain, one entry per link. A three-entry config can log as two working links plus one that can never serve.
2. For each link whose base differs from the primary, probe that link's own base with its own key env var. Do not probe the primary base and call it coverage.
3. A bare-id link pointing at a vendor that does not serve it returns `400 Model must be one of: <vendor's own family>`. That is a wiring defect, not a dead fallback provider, and it is invisible until the primary fails.
4. Re-point it (`model|chat_completions|https://<real base>/v1|<KEY_ENV>`) or remove it — and say which, since a removed link reduces resilience.

## The incumbent's reliability comes from the turn log

`/var/log/nyx/turns.jsonl` (JSON per line) is the evidence base for "should we switch model":

- `reason` values: `ok`, `provider:<status>`, `abstained:<why>` — the `provider:500` share is the real error rate.
- `deflected`, `refused_deadline`, `rounds`, `tool_count`, `elapsed_s`, `cached_tokens`, `prompt_tokens`, `completion_tokens`.
- Report median `elapsed_s` over a recent window, not the mean; one 10s outlier moves the mean.

Cost per turn is measured tokens from a bench sweep × the provider's live `/models` pricing (input, cached-input, output are three separate rates). Never estimate a price for an unpriced id — report it as a cost blocker.

## Wire-shape pitfalls on this config

- `enable_thinking` is sent **top-level**; some `chat_completions` routes ignore it and only honour `chat_template_kwargs: {"enable_thinking": false}`. Reasoning then returns and is billed as output. Compare `usage.completion_tokens_details.reasoning_tokens` to `completion_tokens` before believing thinking is off.
- `anthropic_messages` routes have thinking ON by default and bill it inside `max_tokens`; `anthropic_thinking: disabled` is the correct value for a short-answer support bot.
- A model can answer `200` on its exact endpoint while being absent from `/models`, and a provider serving both API shapes may list it on only one. Probe both shapes; report "probed 200, unlisted" rather than "unavailable".

## Does an incompatible route need "a separate mode"?

No — that is almost always the wrong axis. Nyx has three distinct layers, and only one is per-connection:

| Layer | Config | Scope | Governs |
|---|---|---|---|
| `session.mode` (`rolling`/`stateless`) | `session:` | whole bot | conversation memory |
| `agent.api_mode` (`chat_completions`/`anthropic_messages`) | `agent:` | primary | wire protocol |
| thinking / temperature / `max_tokens` / system-message position | `ProviderClient` fields | **one chain link** | a vendor speaking the same protocol with different request conventions |

`ProviderClient` already carries `enable_thinking`, `reasoning_effort`, `anthropic_thinking`, `temperature` and `max_output_tokens` **per client** — they are merely *seeded* from the single `AgentCfg` block, so every link inherits the primary's conventions. A vendor that rejects the primary's layout is a per-link seeding defect, not grounds for a second bot, service, or Discord identity.

Decision rule: if the candidate answers the same API mode with the same tools and needs only different *conventions*, make it a wire profile on the link. Fork a deployment only when the role genuinely differs — different tools, persona, trust gate, or audience.

### Prefer a named profile over a longer pipe spec

`fallback_models` uses a positional `model|api_mode|base_url|key_env` DSL whose fourth field was documented and unread for months, sending a primary credential to a different vendor. Do not extend it with fields 5–6 for thinking shape and system position: a named `wire_profiles:` block referenced by name is validated at load, readable, and cannot reproduce that silent positional bug.

### Stopgap when per-link thinking plumbing is not yet worth it

Probe whether the primary tolerates the *candidate's* shape. Sending both `enable_thinking: false` (top-level) **and** `chat_template_kwargs: {"enable_thinking": false}` was accepted with `tool_calls` intact on every route tested — a mixed-vendor chain then needs no per-link thinking plumbing. Verify tolerance on **every** link before relying on it; a `400` on any one link makes the per-link profile mandatory.

### Measured: routes that speak `chat_completions` but not Nyx's conventions

- **A mid-conversation `system` message can be a hard `400`** (`System message must be at the beginning.`), while another vendor accepts the identical payload. Nyx deliberately places grounding evidence as a `system` role immediately before the user turn. The escape hatch `trust_gate_public.system_messages_to_user: true` is **global**, and directive adjacency measurably improves tool use — so enabling it to accommodate a fallback taxes the primary. This is the case for per-link system position, not a global switch.
- **A thinking-disable field can be accepted and ignored.** One route honours it only nested in `chat_template_kwargs`: top-level form gave `reasoning_tokens` 30 of 68 completion tokens, nested gave 0 of 35 — roughly half the output billed as reasoning the player never sees. Always compare `completion_tokens_details.reasoning_tokens` to `completion_tokens` to prove the flag took.
- **Cache visibility is size- and call-dependent.** A ~8k-char prefix reported `cached: 0` on every call; a ~40k-char prefix reported `created_cache_tokens` on the first calls and `cached` only from the third. Size the prompt for the cache and never plan per-call savings from a single probe.
- **Place a candidate by its own vendor documentation before ranking it.** A provider that documents itself for classification, extraction, judging and query rewriting is an *auxiliary-lane* model however fast it is — that is a lane assignment (history compression, follow-up rewrite, judging), not an answer-path upgrade.

## A config key that exists is not a config key that acts

The Rust port declares, defaults, validates and admin-exposes the `session.compress_*` keys while **nothing in the crate reads them**; the Python baseline's background summariser was not carried over. Grep for call sites outside the config module before telling an operator a knob does anything:

```bash
grep -rn "<field>" --include=*.rs crates/ | grep -v "nyx-core/src/config.rs"
```

Zero hits means the setting is inert however complete it looks in the config, the defaults, and the admin surface. Prefer wiring an existing declared lane over adding a new one: a parked background lane is often exactly where a cheap auxiliary model belongs.

## Capability differs per link, and the chain will not discover it for you

A model chain is a failover mechanism, not a capability-negotiation mechanism. Every link gets
the identical request, and a link that cannot serve it fails *permanently* rather than falling
through.

Measured on this deployment's chain:

| Link | Text | Image input |
|---|---|---|
| `mercury-3` (primary) | yes | **no** — `400 Image inputs are not supported for this model` |
| `celeris-1-magnus` | yes | **yes** — answered correctly, billed `multimodal_tokens: {"image": 64}` |

**The escalation rule makes this silent.** `is_retryable()` is false for every 4xx, so a
capability refusal — a 400 — is treated as "this request is wrong" and **stops the chain
instead of advancing to the link that can serve it**. Any feature that only some links support
(image input, a longer context, a tool-schema feature) therefore cannot rely on failover and
must route to a capable link explicitly.

- **Probe capability before promising the feature.** Send the real payload shape (a valid image,
  not a hand-rolled header) to each link and read the response. `Image inputs are not supported`
  is unambiguous; a would-be image turn that returns a 400 in production looks like a bug, not a
  routing decision.
- **Generate test media with a real encoder.** A hand-written PNG header produced
  `broken PNG file (chunk b'\x00IEN')` — a malformed-byte failure that mimics a model refusing
  images. Build the fixture with `zlib`/`struct` and assert the magic bytes, so a red result
  means the model, not the fixture.
- **A probe you write can carry the SAME defect you are hunting, and then it measures nothing.**
  A hand-rolled status-ping probe encoded a protocol field the same wrong way production did,
  so it returned zero bytes and produced a confident "wire cost is 82-219 ms" figure that was
  really connect-then-close on a rejected packet. The number was plausible, repeated, and
  entirely fictional — and it was used to justify a design.
  Two rules follow. **Validate the probe against a reference implementation before trusting a
  NEGATIVE result** — if the working lane (here, the Node pinger) says a server is up and your
  probe says it closed the connection, suspect the probe first. And **a latency or absence
  measurement is only evidence once the same probe has produced a KNOWN-GOOD positive** on one
  target; a probe that has only ever failed has proven nothing about the system.
- **When porting a feature, enumerate the reference implementation's fallback branches.** The
  Node lane tried direct protocol, then two external status APIs, then a Bedrock path. The port
  implemented step one and reported the rest as "offline" — so a server that only the relays
  could see read as down, and the owner's report was "it was fine before". That phrasing is the
  signature: the old code was carrying the feature in a branch the rewrite never had. Read the
  reference implementation top to bottom and count its branches before declaring a port done.
- **Assume an unknown model is NOT capable.** Guessing capable yields a failed turn; guessing
  not-capable yields a clear "I cannot see images" answer the player can act on.
- **Image turns change the message shape.** Content must become an array of parts
  (`{"type":"text"}` + `{"type":"image_url","image_url":{"url":"data:<mime>;base64,..."}}`).
  Sending a bare string alongside an attachment silently drops the image, so keep the string form
  for text-only turns (byte-identical to before the feature) and switch to the array only when an
  image is present.
- **Validate uploads by magic bytes, and bound them.** A declared `content_type` is a claim; sniff
  the first bytes for the real type. Enforce a byte cap and a per-turn image count — a support
  bot is not an image host, and multimodal token cost scales with the image.

## Switching the primary route: the faults that only appear after deploy

Changing `agent.model` is a five-way cutover, not one field. Each item below was measured to
break a live deployment independently, and **none is caught by the test suite** — they are
routing facts in the host config, not code:

| What must change | Why it breaks silently |
|---|---|
| `agent.model`, `base_url`, `api_key_env` | the obvious three |
| `provider.api_key_envs` (the pool) | still lists the OLD vendor's keys; they 401 against the new host, both get retired as "invalid", and **no turn reaches a model at all** |
| `agent.reasoning_effort` | the value vocabulary is per-vendor. One host accepts `high`, another only `xhigh\|medium\|low` and returns `400 Unexpected reasoning effort …` on every turn |
| `trust_gate_public.system_messages_to_user` | a host that demands leading system messages returns `400 System message must be at the beginning` |

**Check the key pool against the new host explicitly.** The failure is total and fast
(`0.06 s`, `reason=provider:401`), and the log blames the model link rather than the pool, so
it reads as a bad credential instead of a stale list. Grep the config for the old vendor's key
env names and remove them before restarting.

**Validate `reasoning_effort` against the candidate's own error vocabulary**, not the
incumbent's. The cheapest probe is one real request in the production shape; the error names
the accepted values.

**Order that avoids a broken window:** patch all four config facts, then restart once, then
drive one real turn. A restart between each fix produces three separate outages the owner sees
and you cannot distinguish.

### Distinguish a transport blip from a systematic fault with the turn log

`reason=provider:budget` with `rounds=0` is a **connection** failure, not a slow model: the
request never completed, so no round was ever recorded. Do not raise timeouts or re-tune the
route from a single occurrence — quantify it first:

```bash
python3 -c "import json,collections;c=collections.Counter();\
[c.update([(json.loads(l).get('reason') or '?').split(':')[0]]) for l in open('/var/log/nyx/turns.jsonl') if l.strip()];\
print(sum(c.values()), c.most_common())"
```

One transport failure in ~1,600 turns is a blip to report as such; a double-digit share is a
fault to investigate. Then prove the route can carry the load with the **real payload shape**
(full system prompt plus every tool schema, not a bare string) before blaming size or latency.

## Advisory shape for "which model should Nyx use?"

Lead with keep-or-replace, then a ranked list where each candidate carries its own disqualifier. Include: the incumbent's measured reliability, per-turn cost for each, the engine/version mismatch between the bench harness and production if one exists, and the cheapest next step. Perform no config or service change from a recommendation — that is a separate authorized effect.
