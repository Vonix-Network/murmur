# Substantive route-capacity recovery

Use this reference when a requested architecture reviewer or verifier has a successful fixed-marker probe but a larger packet-bound request fails.

## Verified pattern

1. Run a tiny fixed-marker probe with the exact launcher, model, provider path, sandbox, working directory, and output capture.
2. Read the transcript header and durable output. Record actual model/provider, sandbox, exit code, and marker.
3. Run the packet-bound request with a durable output file and structured schema.
4. If the larger request returns an explicit quota/balance response such as `403 INSUFFICIENT_BALANCE`, preserve the transcript as a provider blocker. Do not claim the reviewer ran.
5. Issue one compact retry only to distinguish an account/request-size limitation from a transient route failure. Do not repeat the same large prompt unchanged.
6. If the compact retry succeeds, validate its JSON and `mutations_made=false`, then label it `ABBREVIATED`. Keep the original full review `BLOCKED`; a compact advisory is input, not full review or acceptance evidence.
7. Continue implementation only under a successor pin that records the abbreviated advisory, the exact blocker artifact, the fallback/verification plan, and the owner action required to restore full review capacity.

## Evidence fields

```text
route_probe_passed: true|false
substantive_review_passed: true|false
abbreviated_advisory: true|false
full_review_blocked: true|false
provider_blocker: exact sanitized status/code
probe_artifact: path
substantive_artifact: path or NONE
retry_artifact: path or NONE
owner_action: restore entitlement/capacity or authorize a same-contract fallback
```

## Safety boundary

A successful compact response does not prove that the model inspected the repository, validated the candidate pin, or independently verified implementation. Never let a partial or abbreviated advisory become acceptance, deployment authority, or a substitute for the required independent verifier.
