# Substantive route-probe gates

Use this reference before launching a long external review, verifier, or worker on a provider whose catalog, authentication, and inference surfaces are separate.

## Purpose

A provider can be visible in configuration and in a model catalog while the requested inference lane is unavailable, under-entitled, or unusable for the task. Route preflight must therefore prove the exact client/provider/endpoint/API-mode/model combination with a bounded non-sensitive call before spending the long-review budget.

## Evidence classes

Record these as separate gates; never collapse them into “the model is up”:

1. **Configuration:** the live route names the expected provider alias, endpoint family, API mode, and exact model. This is a claim to test, not route proof.
2. **Authentication surface:** `auth status` or a local login check proves only that particular client surface’s local auth state. It does not prove a custom Routera/Claude route.
3. **Catalog visibility:** a successful `/models` response and a matching model entry prove catalog visibility only. They do not prove account entitlement for the target API surface or usable inference.
4. **Usable inference:** a bounded request through the exact intended API surface returns a complete result with the expected model/route metadata and usable output. This is the minimum route-proof gate for substantive work.
5. **Verifier evidence:** the long candidate-pinned review completes, writes its required structured result, and passes independent parent read-back. Route proof is not candidate acceptance.

A timeout, connection hang, HTTP 403/429/5xx, missing headers/body, absent model-usage identity, `aborted_streaming`, partial output, prose-only output when structured output is required, or CLI envelope without a complete result is **no route proof and no verdict**. It may be recorded as an availability blocker, never as acceptance or implementation rejection.

## Bounded preflight sequence

1. Apply the owner provider exclusions before probing; a probe is itself a provider call. Freeze or revalidate the exact candidate pin without mutating it or overwriting earlier acceptance evidence.
2. Use a bounded non-sensitive prompt with no tools. For a reviewer, include a small synthetic correctness/security defect and require a marker, correct finding, concrete counterexample and safe replacement. Set an external timeout shorter than the substantive-review budget. This checks usable task-shaped inference without disclosing candidate data.
3. Record only safe route metadata: client, provider alias, endpoint family, API mode, exact model, result path, status/exit class, and non-secret usage keys. Never print or persist credential values.
4. Require a complete result before launching the long review. For Claude Code, inspect the JSON envelope for a successful result, exact model usage identity, and usable output. A PID, spinner, catalog row, auth status, or zero exit code is insufficient.
5. If the probe fails, stop the long review and classify the route as unavailable or unverified. Use an alternate only when it preserves the requested capability floor, data-class ceiling, verifier independence, and owner-authorized fallback contract.
6. After any successful substantive review, independently recheck candidate identity and read back the durable verdict. A route probe does not relax pin, gate, or effect-authority requirements.

## G0I DeepSeek review probe

For the owner's default review route, the demonstrated OpenAI-compatible request shape is the configured `g0i_openai` base plus `/chat/completions`, model `deepseek-v4.1-flash`, `reasoning_effort: "max"`, and a bounded `max_tokens` value. Resolve authentication only inside the approved client; never put a key in prompts, command arguments or reports.

Use a synthetic predicate such as `supplied_profile.endswith(expected_profile)` with a required exact-equality invariant. Require a complete structured response identifying a suffix bypass and recommending equality. Record HTTP status, exact returned model, finish reason and non-secret usage counters. A successful request with reasoning tokens proves usable inference, not enforcement of MAX effort, capacity for a long review, independent candidate acceptance or effect authority.

Run the actual pinned review separately with its read-only contract and versioned verdict path. Do not report a probe as that review.

## Historical Routera Claude / Anthropic Messages branch — inactive

The owner prohibits Routera. Do not execute this branch or treat its availability as a deployment prerequisite. The following fields are historical protocol information only:

```text
client:         Claude Code or the explicitly approved direct Messages client
provider:       routera_claude
endpoint:       Routera base + /v1/messages
API mode:       anthropic_messages
model:          anthropic/claude-opus-5
```

When using the direct Messages fallback, use the protected mode-0600 environment file and the configured `ANTHROPIC_BASE_URL`/credential variable names without exposing their values. Use the Anthropic version header, an explicit enabled thinking budget, and sufficient `max_tokens` headroom so a small probe can return both reasoning usage and a text block. Require HTTP success plus a complete text result; a catalog response, an HTTP connection, or an empty thinking-only response is not enough.

For Claude Code under root, use a granular allowlist such as `Read` for a text-only probe; do not use permission-bypass flags. For a substantive read-only review, keep the candidate root read-only, allow only the minimum inspection/test tools required by the packet, write outputs under a disposable directory, and use an external watchdog instead of an artificial one-turn ceiling. Preserve the exact session ID and partial envelope on interruption; inspect before retrying.

## Alternate-verifier boundary

An authorized alternate verifier is a new named lane, not a result from the unavailable route. Pin its client/provider/API mode/model, permitted data boundary and independent read-only contract; preserve the original failed invocation as provenance. Require a fresh route probe and a complete exact-candidate verdict before acceptance. Never relabel another model's output, infer a candidate defect from provider failure, or activate an alternate outside the current contract. SOL remains questions/diagnostics-only; historical exact-SOL review recipes do not reopen it.

## Reusable negative cases

- `/models` lists the requested model, but `/messages` hangs: catalog visibility PASS; usable inference BLOCKED; no review verdict.
- Claude Code reports local login success, but the configured custom endpoint never returns a result: local auth PASS; intended route unverified/BLOCKED.
- A CLI process exits cleanly with no structured output: transport completion only; no verdict.
- A long verifier starts before the probe proves the lane: stop the verifier, preserve the candidate, and fix route preflight rather than consuming the review budget blindly.
