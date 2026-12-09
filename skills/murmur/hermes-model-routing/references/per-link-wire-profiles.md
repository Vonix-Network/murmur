# Per-link wire profiles for a model fallback chain

Depth for the case where one service must speak to several providers with a
single message list. The chain abstraction is the right shape; the mistake is
letting every link inherit ONE wire dialect.

## The two failure classes

Both produce HTTP 200 (or a 400 that reads like a config error) and neither shows
up in a request log as a defect.

### 1. A semantic flag with several wire shapes

Reasoning-disable is the recurring example. Measured across three live routes on
one identical prompt:

| Wire shape sent | Result |
|---|---|
| nothing | reasoning on, returned separately |
| top-level `enable_thinking: false` | honoured by some, IGNORED by others |
| `chat_template_kwargs: {"enable_thinking": false}` | honoured by the nested-only route |

On the nested-only route, the top-level form returned `200` with
`reasoning_tokens: 30` of `68` completion tokens — roughly half the output
budget billed for text the caller never sees. With the nested form the same
request answered in 3–4 completion tokens.

Diagnostic rule: read `usage.completion_tokens_details.reasoning_tokens` (or the
provider's equivalent) and compare it against completion tokens. A large
reasoning share on a prompt you asked to be answered without thinking is a
CALLER defect, not a model property. The status code proves nothing.

A third class rejects the parameter outright, so an unconditionally-sent flag is
a 400 risk. Sending both shapes is safe only when measured so on every route in
the chain — verify per route before depending on it.

### 2. A message-layout restriction

Some OpenAI-compatible hosts reject a `system` role anywhere but index 0:

```json
{"error": {"message": "System message must be at the beginning.", "code": 400}}
```

while other routes answer the identical payload normally. This matters because a
support pipeline may place grounding evidence and a per-turn research directive
IMMEDIATELY before the user turn on purpose — that adjacency is what makes a weak
model obey the directive, and moving the note into the persona measurably loses
tool-use rate.

The fix is to change the note's ROLE, not its position. Hoist every non-leading
`system` message onto the `user` turn that follows it, preserving order:

```text
[system persona] [user q1] [assistant a1] [system DIRECTIVE] [system EVIDENCE] [user q2]
                                   ↓
[system persona] [user q1] [assistant a1] [user DIRECTIVE\n\nEVIDENCE\n\nq2]
```

Two properties that must be preserved: the directive stays adjacent to the
question it was written for, and a TRAILING note with no user turn after it is
attached to the last user message rather than dropped — losing grounding
silently is worse than a 400 because the model then answers ungrounded with no
operator signal.

## Where the shaping belongs

The transport boundary. The `ProviderClient` (or equivalent) already knows its own
model, base URL, and protocol; the pipeline does not and must not. Handing one
`messages` list to `complete()` and letting each client shape it keeps every
transport quirk out of the business logic, and makes the fix testable without
standing up a chain.

```rust
let folded;
let messages_ref = if self.wire_profile.folds_system_into_user() {
    folded = fold_system_for_leading_only(messages);
    &folded
} else {
    messages   // unchanged for every route that accepts mid-system notes
};
```

## Config shape

A named profile map, referenced by an optional field on the link spec:

```yaml
wire_profiles:
  celeris:
    thinking_shape: chat_template_kwargs   # top_level | chat_template_kwargs | none
    system_position: leading_only          # any | leading_only
  openai:
    thinking_shape: top_level
    system_position: any

agent:
  model: primary-model
  fallback_models:
    - other-model|chat_completions|https://host/celeris/v1|OTHER_KEY|celeris
    - third-model|chat_completions|https://api.example/v1|THIRD_KEY|openai
```

Why a named map rather than more pipe fields: a positional field that is
documented but unread is a bug class that already happened once (the credential
env-var name was documented as field 4 and never parsed, so every cross-vendor
fallback sent the primary's key). Named keys are validated at load and readable
in a journal line.

Default when no profile is named: the exact behaviour every route already ran
(top-level thinking flag, no layout restriction), so adopting the mechanism is a
no-op until a route opts in.

## Unknown profile = skip the link

Resolve the name; if it is missing, log the spec and the known names and SKIP the
link. Silently defaulting is the dangerous option: a route that needs
`leading_only` fails on EVERY call under the default, so a typo presents as a
flaky provider rather than a config error.

## Promoting a link to primary

A fallback executes rarely, so it accumulates exactly the quirks nobody has
measured. Promotion turns those from latent into load-bearing on every turn.
Re-verify the three that this session's promotion broke:

| What goes stale | Symptom | Check |
|---|---|---|
| Reasoning-effort vocabulary | `400 Unexpected reasoning effort <value>` on EVERY turn | one completion with the production effort value |
| Credential pool (a list SEPARATE from the link spec) | pool probes the old provider's env vars against the new host, retires them all, turn dies before any model call | the pool names only the new host's env vars |
| Message-layout restriction | `400 System message must be at the beginning.` | one completion with a mid-history system note |

The pool is the one that reads like an auth outage rather than a config error: the
log shows `API key retired key=<VAR> status=401` for keys that are perfectly valid
— against a different vendor. Update the pool, the base URL and the effort value
in the same change, then confirm from the startup line that the resolved chain
shows the new primary.

**Keep the demoted model in the chain only for requests it can serve.** With a
multimodal primary, an image turn never reaches a text-only fallback, which is
fine; but a fallback that would 400 on an image is dead weight the moment the
primary is unavailable for image traffic. State in the chain comment which links
are text-only, so the next operator does not assume every link is equivalent.

## Tests that actually pin it

- Profile absent → payload byte-identical to the pre-change build (no nested block
  appears from nowhere).
- Nested profile → both shapes present; `reasoning_tokens` drops on a real call.
- `reasoning_effort` set together with a disabled flag → BOTH keys survive the
  merge.
- Fold: mid-system note moves onto the following user turn, order preserved,
  leading persona untouched, trailing note not dropped, no-op when absent.
- Unknown profile name → link count does not grow.
- **Wiring proof:** drive a real HTTP round trip against a capturing server and
  assert on the bytes that actually arrived. The unit tests above all pass while
  `complete()` ignores the profile entirely; only this one catches that.

For each, revert the fix and confirm the assertion goes RED. A partial revert that
stays green means the assertion is not pinned to the behaviour.

## Economics note

Prompt cache on a fallback route may be real but not per-call deterministic: a
prefix below the provider's minimum returns `cached: 0` forever, and above it the
first call may report `created_cache_tokens` while the hit lands on a LATER call
(the second or third). Do not build a cost model on "the second identical call
will hit"; measure the steady-state hit rate over a real workload instead.
