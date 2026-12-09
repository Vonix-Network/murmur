# Model preset recovery reference

This reference records a reusable recovery pattern for Agent Zero's unified model-presets layout. It is intentionally credential-free; replace example paths and values only after live discovery.

## Observed Docker layout

A running Docker instance used a host persistence mount equivalent to:

```text
host:      /var/lib/agent-zero
container: /a0/usr
```

The live global preset file was therefore:

```text
/var/lib/agent-zero/plugins/_model_config/presets.yaml
```

The scope pointer was:

```text
/var/lib/agent-zero/plugins/_model_config/config.json
```

The pointer contained only the selected preset name (`Default`); it did not contain the provider or model definition.

## Fallback behavior

When the saved collection was absent, Agent Zero resolved the bundled plugin fallback at `/a0/plugins/_model_config/mode_presets_fallback.yaml`. That fallback selected a different provider/model than the owner's intended Default. This is why a present `model_preset: Default` pointer cannot be accepted by itself.

Check all three layers:

1. saved collection;
2. selected scope/chat pointer;
3. fresh effective runtime resolution.

## Candidate and write recipe

1. Inspect the container image, mount, selected pointer, saved collection, and bundled fallback.
2. Build a credential-free candidate, preserving unrelated named presets unless replacement is explicitly requested.
3. Validate with YAML and Agent Zero's own `parse_preset_collection` before writing.
4. Hash the frozen candidate and record the live target plus forbidden effects.
5. Re-check that the live target has not appeared or changed since discovery.
6. Write only `presets.yaml`; leave API-key stores, OAuth files, settings secrets, and scope selectors untouched.
7. Compare the live hash with the candidate hash after the write.

## Responses slot example

For an OpenAI-compatible native Responses route, the relevant chat slot can look like:

```yaml
provider: other
name: <exact-model-id>
api_base: https://<approved-host>/v1
kwargs:
  a0_api_mode: responses
  a0_responses_fallback: false
prompt_cache_retention: 1h
ctx_length: 272000
```

The API base and transport mode are separate checks. `a0_api_mode: responses` selects Responses transport in Agent Zero's transport policy; `a0_responses_fallback: false` prevents silent fallback to chat completions. `prompt_cache_retention` belongs to the model slot and must be checked on the effective runtime configuration.

## Fresh verification probes

Use a separate read-only execution against the exact live candidate. The useful checks are:

```python
from plugins._model_config.helpers.model_config import (
    parse_preset_collection,
    get_presets,
    get_chat_model_config,
)
from helpers.litellm_transport import TransportPolicy

# Parse the exact live file first.
presets = parse_preset_collection(live_text)
default = presets[0]
chat = default["chat"]

# Resolve the effective configuration, not just the YAML text.
effective = get_chat_model_config()

# Confirm transport semantics from the slot's literal kwargs.
policy = TransportPolicy.from_request(
    chat["name"],
    {"api_base": chat["api_base"], **chat["kwargs"]},
)
assert policy.using_responses
assert policy.allow_fallback is False
```

Also assert the exact owner-requested provider, model identifier, API base, cache retention, context limit, Default position, and absence of credential-bearing fields. Do not run a provider request just to prove static configuration, and do not report connectivity without a separately authorized credential-ready probe.

## Auth and secret boundary

A UI/API read may redirect to login. Do not guess credentials or print auth material. If the owner has authorized local administration, use the mounted file plus the current Agent Zero validator as the read-only configuration source; otherwise stop. API keys belong in Agent Zero's approved API-key/settings store, never in preset YAML or a candidate packet.
