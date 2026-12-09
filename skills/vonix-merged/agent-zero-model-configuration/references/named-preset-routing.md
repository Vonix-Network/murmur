# Named preset collection and route mapping

Use this reference when adding role-oriented presets to Agent Zero without disturbing the active default.

## Safe collection shape

- Keep a complete `Default` preset first. It must retain valid chat, utility, and embedding identities.
- Add named role presets as siblings; do not rename or delete `Default`.
- Keep `_model_config/config.json` selection unchanged unless the owner explicitly asks to change the active preset.
- A named preset may override only `chat` when the intended behavior is to change the main model while inheriting the Default utility and embedding models. Verify and report that inheritance explicitly.
- For a cross-provider chat override, define the provider, exact model ID, API base, and transport kwargs together. This prevents the base preset's route or provider-specific kwargs from being mistaken for the new route.

## Subscription versus API routes

A subscription label is not itself an Agent Zero model provider. First determine whether the requested route is:

1. a native Agent Zero OAuth/account provider, which can be represented in a preset; or
2. an external CLI subscription such as a Grok Build command, which belongs to an orchestrator/worker route and cannot be represented as an ordinary model preset.

For a native xAI Grok account in the current Agent Zero build, the provider is `xai_grok_oauth`; its live provider metadata supplies the local proxy base and Responses transport. Use the provider's live default model unless the owner specifies another model, and verify account status without reading tokens. A refresh warning is not the same as a successful model request.

## Route mapping example

These are examples of the distinction, not permanent selectors; re-check live route configuration before writing:

```yaml
# native account-backed route
provider: xai_grok_oauth
name: grok-4.3
api_base: http://127.0.0.1/oauth/xai-grok/v1
kwargs:
  a0_api_mode: responses
  a0_responses_fallback: false

# Routera chat-completions route
provider: other
name: xai/grok-4.6
api_base: https://<approved-router>/v1
kwargs:
  a0_api_mode: chat

# Routera Responses route
provider: other
name: openai/gpt-5.6-terra
api_base: https://<approved-router>/v1
kwargs:
  a0_api_mode: responses
  a0_responses_fallback: false
```

`provider: other` is an Agent Zero compatibility provider that is remapped to LiteLLM's OpenAI provider. The display name is not evidence of the actual model ID or transport mode; resolve both from live provider configuration and verify the effective runtime mapping.

## Verification recipe

1. Freeze the current live file hash and create a credential-free candidate.
2. Parse the candidate with Agent Zero's preset validator.
3. Assert `Default` remains first, the names are unique, and the active selection pointer is unchanged unless explicitly requested.
4. Resolve every named preset against the Default base and report effective provider, model, API base, and transport mode.
5. Confirm utility/embedding inheritance or overrides intentionally; never place a generative/chat model in the embedding slot.
6. Write a rollback copy, re-check the live hash, and apply atomically.
7. Start a fresh read-only resolver process. Prefer no service restart when the preset loader is file-backed and rereads the collection; restart only when live behavior proves caching or the owner separately requests it.
8. Do not claim provider connectivity from static resolution. Run a real provider probe only when separately authorized and credential-ready.

No API keys, OAuth tokens, cookies, or secret-bearing settings belong in the candidate, pin, reference, or final report.
