# Model-provider cutover: the traps that take the bot down

Changing `agent.model` / `provider` / `base_url` looks like a config edit. Three
separate things broke during a real G0I -> Token Harbor cutover, and **two of them
left the service unable to start while it kept answering** — the running process
predated the change, so the failure was invisible until a restart.

**Always finish a cutover with an actual restart and a live turn.** Reading
`systemctl is-active` is not a gate: it reports `active` for a worker that would
die on next start.

## 1. A colon in a YAML list item is a MAPPING, not a string

Model ids commonly carry a colon — `model:free`, `model:latest`. In a YAML LIST,
that item parses as a map:

```yaml
allowed_model_ids:
  - deepseek-v4.1-flash:free     ->  [{'deepseek-v4.1-flash': 'free'}]
```

The model is then not in its own allowlist and readiness fails closed.

**Quoting does NOT fix it.** Measured against a hand-rolled parser that splits on
`:` unconditionally:

```
- deepseek-v4.1-flash:free     -> [{'deepseek-v4.1-flash': 'free'}]
- "deepseek-v4.1-flash:free"   -> [{'"deepseek-v4.1-flash': 'free'}]
```

Fix it where values are COERCED, not where they are written: in the `_as_list`
helper, rejoin a single-key dict as `f"{k}:{v}"`. Then every colon id works and
no config author has to remember a quoting rule. Drop a multi-key mapping instead
of guessing — that case is genuinely ambiguous and readiness should fail loudly.

The scalar case (`model: foo:bar` as a mapping VALUE) is fine; only list items
are ambiguous. That asymmetry is why the model field read correctly while the
allowlist did not.

## 2. A new key must be added to the gateway's env ALLOWLIST

A supervisor that spawns the worker only forwards an explicit list of env var
names. Switching providers means a NEW key name, and a missing entry is silent at
spawn time and fatal at config load:

```
ConfigError: config not ready: env TOKEN_HARBOR_API_KEY is not set
```

So a provider cutover is a THREE-file change, and forgetting the third leaves the
service down:

1. the config route (provider name, base_url, model, allowed_model_ids)
2. the approved-route constants in code, if present
3. **the supervisor's forwarded-env list** — grep the spawn/worker code for the OLD
   key name and replace it.

```bash
grep -n '"OLD_KEY_NAME"' bin/*.mjs bin/*.py
```

## The route's own parameter VOCABULARY, not just its address

Changing `base_url` + `model` is not enough. Each provider family imposes its own
accepted values, its own credential scope, and its own message-ordering rules, and
**any of them rejects the request with a 4xx that STOPS the fallback chain** (see
"A model FALLBACK chain", below). The result is total: every turn fails, the bot
answers its deflect line, and the config looks correct.

Enumerate and probe all four before switching:

1. **Enum-valued knobs take different vocabularies.** `reasoning_effort: high` was
   valid on the old route and rejected by the new one:
   `{"msg":"Unexpected reasoning effort high. Supported types are xhigh, medium, and low (default)."}`.
   A free-text-looking scalar is often a closed set — probe the real value against
   the real endpoint, and keep the old route's accepted spelling noted so a
   back-and-forth switch does not silently break.
2. **The credential POOL must be scoped to the new host.** `api_key_env` (singular)
   being correct is not enough: an ordered `api_key_envs` list still containing the
   previous provider's keys makes the pool try them against the new host, take
   `401 invalid_api_key`, RETIRE both, and fail the turn before any model call
   (`reason=provider:401`, 0 rounds, milliseconds). Grep the pool for key names
   that belong to the OLD provider and remove them — a stale entry is not inert, it
   is consumed.
3. **Message ORDER is route-specific.** Some hosts require every `system` message
   to be leading: `400 System message must be at the beginning.` A pipeline that
   places grounding evidence immediately before the user turn is correct for most
   routes and fatal on these. Most engines already carry a flag for exactly this
   (`system_messages_to_user` here) — look for it before writing one, and turn it
   on for the route that needs it.
4. **A capability the old model had may be a hard 400 on the new one.** Text-only
   models refuse images outright (`{"msg":"Image inputs are not supported for this
   model"}`). Because `is_retryable()` is false for 4xx, the chain STOPS rather
   than falling through to a link that could handle it. So a merged chain means
   the PRIMARY must be the most capable link, or the request must be routed to a
   capable link deliberately. Probe each capability you rely on (tool calls,
   vision, structured output) per link before making it primary.

**Probe sequence that catches all four in one pass** — against the live host, with
real credentials, before touching the service:

```bash
# 1 real tool call, 2 plain answer, 3 the thinking-off shape, 4 an image
# (tools + image in one script; expect a tool_call name and multimodal_tokens)
```

Deploying first and reading the journal is the expensive version of this check, and
on a public bot it is a player-visible outage. Readiness passing proves the config
PARSED; only a live turn proves the route ACCEPTS it.

## 3. Readiness blockers are evaluated together — fix them ALL before restarting

`load(require_ready=True)` reports every blocker at once. Fixing only the first
one just reveals the next, and each attempt is a restart of a public service.
Print the full blocker list and clear all of it in one pass.

## Verify a cutover with all four

```bash
# 1. readiness passes in the same way the service loads it
python3 -c "from nyx.config import load; load('/opt/nyx/etc/nyx.yaml', require_ready=True, require_discord_token=False)"
# 2. restart, and read the model BACK from the log (not from the config file)
systemctl restart nyx.service; sleep 8
journalctl -u nyx.service -n 20 --no-pager | grep -iE 'worker ready|READY as|error'
# 3. the worker reports the NEW model string
# 4. one live turn through the real pipeline actually answers
```

Step 2 matters most: the log line naming the model is the only proof the cutover
took effect, because a supervisor can keep serving from a process started before
the edit.

## Provider balance fails per-model, not per-account

A paid gateway can return `402` for paid models while `:free` models keep working,
so "the bot answers" and "the account can use the model you want" are different
facts. Probe the SPECIFIC model id you intend to run, not the endpoint:

```
402 {"error":{"message":"Your balance is at $0. Top up ..."}}
```

A long `/models` listing proves nothing about entitlement.

## Reasoning models: `reasoning_content` shares the `max_tokens` budget

When a route supports reasoning, the thinking text comes back in a SEPARATE
`reasoning_content` field and is billed inside the same `max_tokens` ceiling. A
budget that is fine for a plain answer can be entirely consumed by thinking,
returning `content: ''` with a high `completion_tokens`:

```
max_tokens=120, reasoning on  ->  completion_tokens=1536, content=''
```

An empty content reaches the player as the deflect line, i.e. the bot looks
broken. Measure the margin at the DEPLOYED cap before enabling reasoning, and make
any reasoning knob fail closed when the budget cannot cover both.

## The Anthropic `/v1/messages` endpoint (`api_mode: anthropic_messages`)

A DIFFERENT wire protocol from the OpenAI-compatible path. Four shape differences,
each of which fails in its own way:

| Thing | `chat_completions` | `/v1/messages` |
|---|---|---|
| auth | `Authorization: Bearer` | `x-api-key` + `anthropic-version` |
| system prompt | a `role: system` message | a TOP-LEVEL `system` param |
| tools | `{type: function, function: {...}}` | `{name, description, input_schema}` |
| tool call / result | `tool_calls` array / `role: tool` | `tool_use` / `tool_result` CONTENT BLOCKS |

The wrong auth header returns a 401 that reads like a bad key, not a bad protocol,
so check the shape first when a key you know is valid gets rejected.

**Extended thinking is ON BY DEFAULT here and shares `max_tokens`.** This is the
one that bites silently:

```
max_tokens=60   -> stop=max_tokens, text=''   ZERO answer
max_tokens=150  -> stop=max_tokens, text=''   ZERO answer
max_tokens=400  -> stop=end_turn,  text=198c  ok
```

A reply can be an empty string with HTTP 200. Always send
`{"thinking": {"type": "disabled"}}` unless you specifically measured the budget
for thinking. Measured on one question: 70 output tokens disabled vs 241 with the
default.

**`input_tokens` is NOT the prompt size on a cache hit.** Anthropic splits it
across three fields:

```json
{"input_tokens": 2, "cache_creation_input_tokens": 114,
 "cache_read_input_tokens": 596, "output_tokens": 47}
```

Total input is the SUM of all three. Reading `input_tokens` alone under-reported a
real prompt by ~350x and made a 13-tool-call turn look like **1,678 tokens** when
it was **41,713**. That silently corrupts cost accounting and any budget guard
that decides how much room the answer gets.

## A model FALLBACK chain across protocols

The chain is a list of MODELS on one provider (`fallback_models`), tried when a
link fails with a RETRYABLE error after its own retries: `status == 0`, `429`, or
5xx. A hard 4xx must RAISE instead of advancing, or a configuration error gets
masked by a silent downgrade to a worse model.

Two traps when building one:

1. **The frozen config parser silently drops list-of-maps entries.** In
   `nyx/guard/hermes_cli/config.py::_parse_simple_yaml`, a block list-of-maps
   keeps only the FIRST entry — two `- model:` items parse to a one-element list,
   so a 3-link chain silently becomes 2. It is a safety-path module, so the
   workaround is to encode the chain as SCALARS (`"model|api_mode"`) rather than
   editing it. Verify the parsed COUNT, not just that the key exists.
2. **Every link must still be inside `allowed_model_ids`,** whose cap is
   `MAX_ALLOWED_MODELS + 1`-sized work: a 3-link chain needs 3 allowlist entries.
   Validate each fallback against the allowlist at build time so a link cannot
   smuggle in an unapproved model.

A fallback whose API key is absent should be SKIPPED with a warning, not fatal —
the primary is still usable.

## Deployed-config invariants must assert a PROPERTY, not a blessed value

A guard that required `agent.api_mode == "chat_completions"` was correct while
that was the only HTTP protocol implemented, then blocked a legitimate switch to
`anthropic_messages`. Pin the requirement ("a direct HTTP protocol this client
implements, never `codex_sdk`") and derive the accepted set from code, so adding a
supported protocol does not require editing an invariant. This is the same mistake
as pinning a vendor model NAME — a value where the requirement was a property.
