---
name: agent-zero-routing-verification
description: Use for Agent Zero model-route verification.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/agent-zero-routing-verification sha256:69628350ad8a407c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Agent Zero routing verification

Use this class-level skill for Agent Zero model/provider changes, especially custom OpenAI-compatible or Routera routes where protocol selection, provider prefixes, context windows, credentials, service activation, and the A0 CLI user path must all agree. It complements, rather than replaces, the general Agent Zero operations and production-change procedures.

## Core contract

- A0 CLI is the host connector and user-path interface. It is useful for a bounded end-to-end check, but it is not the internal provider configuration API and does not prove the persisted model route by itself.
- A provider/model route is an exact tuple: configuration provider ID, runtime provider ID, catalog model ID, effective runtime model ID, base URL, wire protocol, fallback policy, context limit, and credential-presence state.
- A config label or successful process is not route proof. Read back the effective model wrapper/client tuple and make one substantive live request through the same runtime path.
- Keep API-key values out of candidates, prompts, transcripts, logs, reports, and chat. Inspect only key-name presence, ownership, mode, and successful authenticated behavior.
- Hermes acceptance and owner-authorized service/config effects are separate records.

## Procedure

1. Classify the change as at least R3 when it changes a live provider route, protected credential, service configuration, or production-facing Agent Zero instance. Pin candidate, allowed paths, forbidden paths, backup, rollback, verifier, and owner effect authority.
2. Inspect the live Agent Zero service, image digest, persistent volume, preset file, dotenv path, provider metadata, and runtime source before editing. Preserve unrelated presets and routes.
3. Verify how the installed Agent Zero client constructs the runtime model identifier. Generic compatibility providers often add their runtime provider prefix to the stored model name; never assume a catalog-looking value is already the final runtime value.
4. Back up the exact preset and protected environment files. Apply the smallest atomic edit, restore restrictive ownership/mode, and read back the digest and parsed target slots.
5. For Responses-only routes, set the mode and fallback policy at the targeted preset slot when the generic provider supplies chat defaults. Require an exact `/v1/responses` request and a negative check for `/v1/chat/completions`.
6. Restart or reload only under separate owner effect authority. Verify readiness, fresh service state, image identity, and local/public boundary; process-active state alone is insufficient.
7. Run a bounded A0 CLI user-path probe. Record the final response and any recoverable warning as a residual rather than hiding it.
8. Freeze the exact candidate and obtain independent read-only review. If effective identity drift is found after review, issue a successor pin and rerun affected gates; do not silently repair the reviewed candidate in place.
9. Record Hermes acceptance separately from the applied effect, then write a concise handoff with evidence paths, blockers, residuals, and owner actions.

## Required evidence

- Parsed target preset matrix with provider, effective runtime model, base URL, wire mode, fallback policy, and context length.
- Secret-safe dotenv presence/mode/ownership check.
- One live request captured only as method, URL, and status; exact Responses endpoint required.
- Negative evidence that Chat Completions was not used when forbidden.
- Service readiness plus public Access/reverse-proxy containment where applicable.
- Candidate digest, independent verifier identity/verdict, backup digest, effect record, and rollback path.

## Known pitfalls

- `provider: other` may map to the OpenAI/LiteLLM runtime and the chat wrapper may construct `<runtime_provider>/<stored_name>`. Storing `openai/gpt-5.6-terra` can therefore become `openai/openai/gpt-5.6-terra`; use and verify the provider-relative form when that constructor is present.
- A generic provider may default to chat mode. A Responses requirement is not satisfied by the provider name or base URL; set and read back the explicit Responses mode and disable fallback when Chat Completions is forbidden.
- The A0 CLI connector can complete a user request while an internal model-route mismatch remains. Treat CLI success as one user-path gate, not provider-route acceptance.
- A direct local HTTP 200, an Access redirect, or a running container proves only that boundary; it does not prove model selection or endpoint usage.
- A reviewer verdict applies only to the exact candidate digest and route tuple. Any correction to the candidate requires a successor and fresh review.

## Reference

See `references/routera-responses-preset-routing.md` for the exact Routera/Responses preset shape, provider-relative naming rule, managed-container introspection boundary, A0 CLI probe, and secret-safe evidence recipe.
