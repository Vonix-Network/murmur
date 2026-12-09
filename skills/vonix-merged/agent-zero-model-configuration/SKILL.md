---
name: agent-zero-model-configuration
description: Use for Agent Zero model preset verification and repair.
license: MIT
author: Hermes Agent
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/agent-zero-model-configuration sha256:b4c9a996af7bc176; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Agent Zero model configuration

Use this skill when Agent Zero model presets are missing, unexpectedly changed, falling back, or need an exact provider/model/endpoint/cache confirmation. It covers global preset files, scoped selection, OpenAI-compatible Responses routing, and evidence-bound recovery. It does not authorize credential changes, provider calls, restarts, publication, or external exposure.

## When to Use

- A user asks to confirm or repair Agent Zero's Default or another model preset.
- A model name, provider, API base, Responses/chat mode, fallback policy, cache retention, or context limit may have drifted.
- Agent Zero is running in Docker and the UI, selection pointer, saved preset collection, or bundled fallback may disagree.
- A credential-free local configuration candidate must be validated before a bounded write.

## Authority and safety

- Treat the live Agent Zero persistence boundary and current Agent Zero source as authoritative. Prior chat output, backups, UI labels, and worker reports are recovery candidates, not proof of the current state.
- Never read, print, copy, persist, or transmit API keys, OAuth tokens, passwords, cookies, or secret-bearing environment values. Preset YAML must remain credential-free.
- A bounded local preset repair is reversible configuration work. If the requested change also enables a provider, changes OAuth, affects production, or requires a credential/effect, stop and route the separate authority and verification path.
- Preserve unrelated presets and scoped selections unless the owner explicitly requests a collection replacement. Prefer a candidate file and a hash before writing the live file.

## Configuration model

1. In the unified preset model, the global collection is normally `usr/plugins/_model_config/presets.yaml` inside Agent Zero's user directory. The per-scope `_model_config/config.json` normally stores only a selection such as `{"model_preset": "Default"}`.
2. In Docker, first reconcile the actual mount with `docker inspect`; a common layout is host `/var/lib/agent-zero` mounted to `/a0/usr`. Do not assume a host path, container name, image tag, or port without live discovery.
3. If the saved collection is missing or invalid, Agent Zero can use the plugin-local fallback collection. Therefore `model_preset: Default` proves only the name, not the effective provider or model. Resolve the collection and the effective chat/utility configuration separately.
4. Model-slot fields are independent: `provider`, `name`, `api_base`, `kwargs`, context limits, and `prompt_cache_retention`. Keep provider-specific kwargs scoped to the slot and do not let them leak across providers.
5. Treat embedding provider/name compatibility as a first-class gate. In the current Agent Zero implementation, `huggingface` uses the local SentenceTransformer wrapper only when the name begins with `sentence-transformers/`; other Hugging Face-looking names fall through to the LiteLLM embedding wrapper and may unexpectedly call a remote `/embeddings` route. Do not place chat-only or generative model IDs in the embedding slot.

## Embedding-specific preflight

Before changing an embedding slot, verify all of the following:

- the selected model is an embedding model, not a chat/generative model;
- `provider: huggingface` is paired with a `sentence-transformers/<model>` name when local execution is intended;
- a remote embedding route is used only when the target actually implements `POST <api_base>/embeddings`;
- the model-config source or validator confirms which wrapper will be constructed, rather than inferring local/remote behavior from the provider label alone;
- the exact failure path is reproduced with a credential-free or local `embed_query("example")` probe when possible.

A `404 route_not_found` during `embed_query` usually indicates a route/capability or base-URL mismatch, not a chat prompt failure. If the failing call originates during `_memory` initialization, expect the same error on every monologue start until the embedding slot is corrected, because Agent Zero probes the embedding dimension while creating/loading the FAISS index.

## Procedure

### 1. Discover the live boundary

- Identify the running Agent Zero process/container and its image/mounts.
- Read the selected preset reference and the current global preset collection, if present.
- Inspect the Agent Zero model-config source or current validator when an exact field or fallback behavior is uncertain.
- Record missing, malformed, or fallback state as an observation; do not silently treat fallback values as the owner's intended configuration.

### 2. Freeze a candidate

- Translate the owner's requirement into exact gates: preset name, slot, provider, model identifier, API base, transport mode, fallback policy, cache retention, context limit, and preserved preset names.
- Build a credential-free candidate from the last good local source or an owner-provided specification. Keep exact identifiers and URLs literal; do not normalize a model name that the owner supplied.
- Validate YAML plus Agent Zero's own preset parser before changing the live file. Check that `Default` exists first, has valid chat/utility/embedding identities, and remains first.
- Hash the frozen candidate and record the candidate path, live target, allowed effect, forbidden effects, and required fields in a small pin record.

### 3. Write only the bounded config

- Back up or preserve the current live collection before replacement. If it is already missing, retain the source backups and record that fact rather than inventing a backup.
- Write only the authorized preset file. Do not modify API-key stores, OAuth config, settings secrets, project/profile selections, or unrelated presets.
- Do not restart Agent Zero or call the provider merely to prove configuration. A restart is a separate effect; first determine whether the running code rereads the collection on resolution.

### 4. Independently verify the effective result

Run a fresh read-only execution against the exact live candidate:

- compare the live file hash with the frozen candidate hash;
- parse it with Agent Zero's preset validator;
- resolve `get_chat_model_config()` and, when relevant, `get_utility_model_config()`;
- verify the effective slot fields, not only the YAML text;
- for Responses routing, confirm `kwargs.a0_api_mode: responses` resolves to Responses mode and that `a0_responses_fallback` has the intended explicit boolean value;
- confirm `prompt_cache_retention` is present on the effective slot and that the selected preset is the intended one;
- confirm no credential-bearing field was introduced.

A service being up, a UI selector saying `Default`, or a successful file write is insufficient. Do not claim provider connectivity unless a separate authorized, credential-ready connectivity probe actually ran.

## Responses route pattern

For an OpenAI-compatible native Responses endpoint, the model slot generally needs:

```yaml
provider: other
name: <exact-model-id>
api_base: https://<approved-host>/v1
kwargs:
  a0_api_mode: responses
  a0_responses_fallback: false
prompt_cache_retention: 1h
```

The `a0_api_mode` value selects the transport policy; the API base identifies the host. These are separate gates. Use an explicit fallback policy when the owner requires Responses-only behavior. Cache retention is a slot setting, not an API-key setting.

## Named role presets and subscription routes

When the owner asks for several selectable roles, preserve the complete `Default` preset first and add named siblings rather than renaming or deleting `Default`. Leave the active selection pointer unchanged unless the owner explicitly requests an active-preset change. A named preset may override only `chat` when its intended behavior is to change the main model while inheriting Default's utility and embedding models; verify and report that inheritance.

For every cross-provider chat override, define the provider, exact model ID, API base, and transport kwargs together. Agent Zero merges named presets with the Default base, so omitted provider-specific kwargs or route fields can otherwise make the effective configuration look correct while retaining stale transport state. Resolve each named preset in a fresh read-only process and report effective provider, model, API base, and transport mode.

Treat labels such as `subscription`, `worker`, `reviewer`, and `power` as roles, not provider identities. A native Agent Zero OAuth/account connector can be represented by its dedicated provider (for example `xai_grok_oauth`); an external subscription CLI such as Grok Build is an orchestrator/worker route, not an ordinary model-preset provider. Verify the live provider metadata and connected status without reading tokens, and never infer a model ID from a display label.

For file-backed preset collections, prefer a fresh read-only resolver and no restart; restart only when live behavior proves the collection is cached or the owner separately requests a service effect. Static preset resolution is not provider connectivity proof. See `references/named-preset-routing.md` for the route-mapping and verification recipe.

## Pitfalls

- A missing `presets.yaml` can silently activate bundled defaults that point to a different provider/model. Always inspect the fallback and effective runtime resolution.
- `_model_config/config.json` is a selection pointer, not the full model definition.
- A base URL ending in `/v1` does not by itself prove Responses requests; inspect the transport mode field and fresh policy result.
- Do not use `localhost` or `127.0.0.1` for a host model service from inside Docker unless the service is intentionally inside that same container.
- Do not put an API key in preset YAML or use a prior chat transcript as a reason to print one. Set keys only through the approved Agent Zero settings/API-key path.
- When recovering model IDs from broader Hermes configuration or backups, never raw-print the file. Use a parser that emits only allowlisted route metadata (`provider`, API base, mode, default model, and model names) and strips `api_key`, OAuth, cookie, password, and token fields before output.
- If a UI/API read is redirected to login, do not guess credentials or declare the config broken. Use an owner-approved local read-only path and the current Agent Zero validator, or stop if that path is unavailable.
- Do not overwrite a newly appeared live file after discovery without a fresh state check; issue a successor candidate if state drift occurs.

## Reference

See `references/model-preset-recovery.md` for the concrete Docker-volume, fallback, candidate-pin, and Responses verification recipe captured from a successful recovery. See `references/embedding-route-recovery.md` for the provider/name compatibility rule, `/embeddings` route diagnosis, and verified local-probe repair pattern.

## Verification checklist

- [ ] Actual container/process and user-volume boundary inspected.
- [ ] Selected preset pointer and global collection both reconciled.
- [ ] Candidate validated by YAML and Agent Zero parser.
- [ ] Candidate hash pinned before write.
- [ ] Live hash equals candidate hash after write.
- [ ] Effective chat/utility config matches the request.
- [ ] Responses transport and fallback policy independently verified.
- [ ] Cache retention independently verified.
- [ ] No credentials read or written.
- [ ] No restart/provider call/external effect claimed without separate evidence.
