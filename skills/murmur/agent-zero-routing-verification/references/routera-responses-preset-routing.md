# Routera Responses preset routing

Use this reference when configuring a custom Routera/OpenAI-compatible route in Agent Zero and the required protocol is `/v1/responses`.

## Runtime identity rule

Agent Zero's generic `other` chat provider maps to the LiteLLM/OpenAI runtime provider and the live chat wrapper constructs the runtime model as `<provider>/<name>`. Therefore:

- Store `provider: other` with a provider-relative name such as `gpt-5.6-terra`.
- The effective runtime model is then `openai/gpt-5.6-terra`.
- Do **not** store `openai/gpt-5.6-terra` under `other`; that yields the incorrect `openai/openai/gpt-5.6-terra`.
- Verify the effective wrapper model name, not only the YAML name.

## Responses-only preset shape

The generic `other` provider may supply a chat-mode default. Override it in each targeted preset slot rather than mutating the generic provider globally:

```yaml
provider: other
name: gpt-5.6-terra
api_base: https://api.routera.one/v1
ctx_length: 272000
kwargs:
  a0_api_mode: responses
  a0_responses_fallback: false
```

`a0_responses_fallback: false` is required when Chat Completions is forbidden. Keep the Routera API key in the protected Agent Zero dotenv path as `API_KEY_OTHER`; never place its value in a candidate, prompt, transcript, or report.

## Correct access boundary

- Use the host `a0` CLI for a bounded user-path check, for example `a0 headless --host http://127.0.0.1:5080 --no-docker-discovery --new-chat --output jsonl --print 'Reply with the single word OK.'`.
- The A0 CLI is a connector/user interface, not a substitute for the internal provider configuration API or runtime source.
- For internal runtime inspection, execute inside the container with the application root and managed interpreter: `cd /a0 && /opt/venv-a0/bin/python ...`. Do not infer runtime configuration from the host Python environment.

## Evidence gates

1. Back up `presets.yaml` before editing and perform an atomic replacement; preserve ownership and read back the digest.
2. Read back every targeted slot's provider, effective runtime model, base URL, mode, fallback policy, and `ctx_length`.
3. Run one minimal live request through Agent Zero's transport while recording only method, URL, and status. Require exact `/v1/responses` and assert `/v1/chat/completions` was not called.
4. Verify the protected dotenv key is present by name only, with restrictive mode/ownership; never print the value.
5. Run the A0 CLI user-path check and record final response plus any repairable warning as a residual.
6. Keep Hermes acceptance and owner effect authority in separate records.

If a runtime identity mismatch is discovered after a candidate is reviewed, issue a successor pin and obtain fresh independent review; do not silently repair the reviewed candidate in place.
